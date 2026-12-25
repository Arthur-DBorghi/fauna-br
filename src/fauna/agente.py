"""O agente: decide entre o Livro Vermelho e o GBIF, executa e monta a resposta.

    início → decidir ─┬─ pediu ferramenta ──→ ferramentas ─┐
               ▲      │                                    │
               └──────┼────────────────────────────────────┘
                      └─ não pediu mais nada → responder → fim

É um grafo do LangGraph: cada caixa é uma função que recebe o estado e devolve o que mudou nele.
A seta que volta é o que faz disto um agente, e não um "se": depois de ver o resultado, o modelo
decide de novo. Assim ele descobre a espécie no livro e só então pergunta ao GBIF por ela.

O que é do modelo e o que é do código:
- o modelo escolhe a ferramenta e escreve o texto sobre o livro;
- o código valida o argumento (ferramentas.py), confere as citações (verificar.py) e escreve a
  parte do GBIF (gbif.em_texto), porque número não pode passar por quem pode errar ao copiar.

Duas garantias:
- A 1ª busca no livro usa a pergunta original, não a versão reescrita pelo modelo. Pergunta que
  só precisa do livro sai com a mesma busca, o mesmo prompt e o mesmo verificador do
  perguntar.py, que é o que foi medido na avaliação.
- Se o modelo não chamar ferramenta nenhuma, o código busca no livro. O agente nunca responde
  de memória.

Uso:
    uv run python -m fauna.agente "Onde a jararaca-ilhoa já foi registrada?"
    uv run python -m fauna.agente --passos "Qual serpente só existe na Ilha de Vitória, e onde já foi registrada?"
    uv run python -m fauna.agente                        (modo conversa; Enter vazio sai)
"""

import argparse
import operator
import time
from dataclasses import asdict, dataclass, field
from typing import Annotated, Any, TypedDict

import chromadb
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from fauna.config import CHROMA, COLECAO, MODELO_LLM
from fauna.ferramentas import FERRAMENTAS, Catalogo, NomeRecusado, resolver_especie
from fauna.gbif import ClienteGBIF, EspecieNaoEncontrada, GBIFIndisponivel, Registros, em_texto
from fauna.perguntar import SEMENTE, buscar, com_fonte, gerar_completo, origem
from fauna.verificar import corrigir, verificar

MAX_VOLTAS = 3  # quantas vezes o modelo pode pedir ferramentas antes de ter que responder
MAX_TRECHOS = 5  # trechos no prompt quando houve mais de uma busca (5 fichas cabem nos 8192 tokens)
EXTRAS_POR_BUSCA = 2  # trechos novos que cada busca extra pode acrescentar
CONTEXTO = 8192  # igual ao do perguntar.py: se mudasse, o Ollama recarregaria o modelo a cada passo
MAX_ESPECIES = 5  # espécies consultadas no GBIF por pergunta (cada uma são umas 8 chamadas)
RESUMO_TRECHO = 1200  # caracteres de cada trecho que o modelo vê para DECIDIR (para responder, vê tudo)

INSTRUCOES_DECISAO = """Você escolhe ferramentas para responder perguntas sobre répteis e anfíbios ameaçados do Brasil.
Você não responde a pergunta: só decide o que consultar. Outra etapa escreve a resposta.
Regras:
- Categoria, ameaças, distribuição, hábitat, população, comparação, lista: buscar_no_livro.
- Registros, avistamentos, observações, coletas, "onde já foi vista", GBIF: registros_no_gbif.
- Se a pergunta pede as duas coisas, chame as duas.
- Se a pergunta quer registros mas só DESCREVE o animal, sem dizer o nome, chame primeiro
  buscar_no_livro. Com o nome científico que vier nos trechos, chame registros_no_gbif.
- Nunca use um nome científico que não esteja na pergunta nem nos resultados das ferramentas.
- Não repita uma consulta. Quando já tiver o que precisa, responda apenas: pronto."""

# Vai junto da pergunta quando o GBIF também foi consultado, para o texto do livro não tentar falar dele
NOTA_SO_O_LIVRO = "(responda só a parte que está nos trechos; os registros do GBIF são mostrados à parte)"


REPETIDA = "Consulta repetida: o resultado já está acima."


@dataclass
class Passo:
    """Uma linha do diário do agente: o que foi feito, com o quê, no que deu e quanto demorou."""

    acao: str
    entrada: str
    resultado: str
    segundos: float


class Estado(TypedDict, total=False):
    """O que passa de um nó para o outro. Os campos com Annotated ACUMULAM (o novo soma ao antigo);
    os outros são substituídos."""

    pergunta: str
    mensagens: Annotated[list[AnyMessage], add_messages]
    voltas: int
    buscas: int
    feitas: list[tuple[str, str]]  # consultas já executadas, para não repetir
    achados: list[dict]  # trechos do livro
    registros: Annotated[list[Registros], operator.add]
    avisos: Annotated[list[str], operator.add]  # o que a pessoa precisa saber que não deu certo
    passos: Annotated[list[Passo], operator.add]
    livro: dict | None


@dataclass
class Resposta:
    pergunta: str
    livro: dict | None  # {"texto", "situacoes", "recusou"}; None se o livro não foi usado
    registros: list[Registros] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    fontes: list[dict] = field(default_factory=list)
    passos: list[Passo] = field(default_factory=list)

    def texto(self) -> str:
        partes = [self.livro["texto"]] if self.livro else []
        partes += [em_texto(r) for r in self.registros]
        partes += self.avisos
        return "\n\n".join(partes)

    def dados(self) -> dict[str, Any]:
        return asdict(self) | {"texto": self.texto()}


def responder_pelo_livro(pergunta: str, achados: list[dict], modelo: str = MODELO_LLM, temperatura: float = 0.0) -> dict:
    """A parte do livro: a mesma geração do perguntar.py, com a guarda, e depois o verificador."""
    saida = gerar_completo(pergunta, achados, modelo, contexto=CONTEXTO, temperatura=temperatura)
    frases = verificar(saida["resposta"], com_fonte(achados))
    return {
        "texto": corrigir(saida["resposta"], frases),
        "original": saida["resposta"],
        "situacoes": [f.situacao for f in frases if f.situacao != "ignorada"],
        "recusou": saida["guarda"],
    }


def fontes_do_livro(achados: list[dict]) -> list[dict]:
    return [{"especie": a["meta"]["especie"] or "texto geral", "origem": origem(a["meta"])} for a in achados]


def resumo_para_decidir(achados: list[dict]) -> str:
    """O que o modelo vê depois de buscar: o começo de cada trecho, que traz nome, categoria e
    justificativa. A ficha inteira só entra na hora de responder."""
    return "\n\n---\n\n".join(f"[{a['meta']['especie'] or 'texto geral'}]\n{a['texto'][:RESUMO_TRECHO]}" for a in achados)


def resumo_do_gbif(r: Registros) -> str:
    """O que o modelo vê do GBIF. Só números e siglas: título de conjunto de dados é texto escrito
    por terceiros, e texto de terceiros não entra no prompt."""
    return f"{r.nome}: {r.total} registros no Brasil. Estados: {', '.join(r.por_uf) or 'nenhum reconhecido'}. O resultado completo já será mostrado."


class Agente:
    """Guarda o que as ferramentas usam (coleção, catálogo, cliente do GBIF) e o grafo montado."""

    def __init__(self, colecao, gbif: ClienteGBIF | None = None, modelo: str = MODELO_LLM, decisor=None):
        self.colecao = colecao
        self.catalogo = Catalogo(colecao.get(include=["metadatas"])["metadatas"])
        self.gbif = gbif or ClienteGBIF()
        self.modelo = modelo
        # bind_tools manda junto o esquema das ferramentas; reasoning=False é o "sem modo pensar"
        self.decisor = decisor or ChatOllama(
            model=modelo, temperature=0, seed=SEMENTE, num_ctx=CONTEXTO, reasoning=False
        ).bind_tools(FERRAMENTAS)
        self.grafo = self._montar()

    def _montar(self):
        g = StateGraph(Estado)
        g.add_node("decidir", self.decidir)
        g.add_node("ferramentas", self.ferramentas)
        g.add_node("responder", self.responder)
        g.add_edge(START, "decidir")
        g.add_conditional_edges("decidir", self.para_onde, ["ferramentas", "responder"])
        g.add_edge("ferramentas", "decidir")
        g.add_edge("responder", END)
        return g.compile()

    # --- Nós -----------------------------------------------------------------------------

    def decidir(self, estado: Estado) -> dict:
        inicio = time.perf_counter()
        msg = self.decisor.invoke([SystemMessage(INSTRUCOES_DECISAO), *estado["mensagens"]])
        pedidos = ", ".join(c["name"] for c in msg.tool_calls) or "nada mais"
        passo = Passo("decidir", f"volta {estado['voltas'] + 1}", f"pediu {pedidos}", time.perf_counter() - inicio)
        return {"mensagens": [msg], "voltas": estado["voltas"] + 1, "passos": [passo]}

    def para_onde(self, estado: Estado) -> str:
        """A seta condicional: ferramenta pedida e ainda há voltas? Executa. Senão, responde."""
        ultima = estado["mensagens"][-1]
        pediu = isinstance(ultima, AIMessage) and bool(ultima.tool_calls)
        return "ferramentas" if pediu and estado["voltas"] <= MAX_VOLTAS else "responder"

    def ferramentas(self, estado: Estado) -> dict:
        """Executa os pedidos na ordem. Um erro vira mensagem para o modelo, não exceção:
        ele pode corrigir na próxima volta."""
        achados, buscas, feitas = list(estado["achados"]), estado["buscas"], list(estado["feitas"])
        novo: dict[str, list] = {"registros": [], "avisos": [], "passos": []}
        saidas: dict[str, ToolMessage] = {}
        pedidos = estado["mensagens"][-1].tool_calls

        # O livro primeiro: se o modelo pediu as duas juntas, o GBIF já encontra a espécie nos trechos
        for pedido in sorted(pedidos, key=lambda p: p["name"] != "buscar_no_livro"):
            inicio = time.perf_counter()
            nome, args = pedido["name"], pedido["args"]
            valor = str(args.get("consulta") or args.get("especie") or "").strip()
            chave = (nome, valor.lower())
            valeu = True  # um pedido recusado pode ser refeito depois que a busca trouxer a espécie
            if chave in feitas:
                saida, resultado = REPETIDA, "repetida"
            elif nome == "buscar_no_livro":
                buscas += 1
                # A 1ª busca usa a pergunta da pessoa, palavra por palavra (ver o começo do arquivo)
                valor = valor if buscas > 1 and valor else estado["pergunta"]
                achados = self._juntar(achados, buscar(self.colecao, valor))
                saida = resumo_para_decidir(achados)
                resultado = "; ".join(f["especie"] for f in fontes_do_livro(achados))
            elif nome == "registros_no_gbif":
                saida, resultado, valeu = self._gbif(valor, estado, achados, novo)
            else:
                saida, resultado = f'A ferramenta "{nome}" não existe.', "ferramenta desconhecida"
            if valeu:
                feitas.append(chave)
            saidas[pedido["id"]] = ToolMessage(saida, tool_call_id=pedido["id"], name=nome)
            novo["passos"].append(Passo(nome, valor, resultado, time.perf_counter() - inicio))
        return novo | {"mensagens": [saidas[p["id"]] for p in pedidos], "achados": achados, "buscas": buscas, "feitas": feitas}

    @staticmethod
    def _juntar(antes: list[dict], agora: list[dict]) -> list[dict]:
        if not antes:
            return agora
        vistos = {a["id"] for a in antes}
        extras = [a for a in agora if a["id"] not in vistos][:EXTRAS_POR_BUSCA]
        return (antes + extras)[:MAX_TRECHOS]

    def _gbif(self, valor: str, estado: Estado, achados: list[dict], novo: dict) -> tuple[str, str, bool]:
        """Devolve (o que o modelo lê, o que vai no diário, se conta como consulta feita)."""
        prontos = estado["registros"] + novo["registros"]
        try:
            especie = resolver_especie(valor, self.catalogo, estado["pergunta"], achados)
            if any(r.nome == especie for r in prontos):
                return REPETIDA, "repetida", True
            if len(prontos) >= MAX_ESPECIES:
                novo["avisos"].append(f"Consultei só {MAX_ESPECIES} espécies no GBIF. Para as outras, pergunte de novo.")
                return "Limite de espécies atingido. Não consulte mais.", "limite de espécies", True
            reg = self.gbif.registros(especie)
        except NomeRecusado as erro:
            return f"Não consultei. {erro}", f"recusado: {erro}", False
        except EspecieNaoEncontrada:
            novo["avisos"].append(f"O GBIF não reconhece “{especie}” como espécie, então não há registros para mostrar.")
            return "O GBIF não conhece essa espécie.", "espécie desconhecida no GBIF", True
        except GBIFIndisponivel as erro:
            novo["avisos"].append("Não consegui consultar o GBIF agora. Tente de novo em alguns minutos.")
            return "O GBIF não respondeu. Não tente de novo.", f"GBIF indisponível ({erro})", True
        novo["registros"].append(reg)
        return resumo_do_gbif(reg), f"{reg.total} registros", True

    def responder(self, estado: Estado) -> dict:
        achados, passos = estado["achados"], []
        so_gbif = bool(estado["registros"] or estado["avisos"])
        if not achados:
            if so_gbif:
                return {"livro": None}
            # Nenhuma ferramenta deu resultado: a rede de segurança é o RAG de sempre
            inicio = time.perf_counter()
            achados = buscar(self.colecao, estado["pergunta"])
            passos.append(Passo("busca_garantida", estado["pergunta"], "o modelo não trouxe nada; busquei no livro", time.perf_counter() - inicio))
        inicio = time.perf_counter()
        pergunta = f"{estado['pergunta']}\n{NOTA_SO_O_LIVRO}" if so_gbif else estado["pergunta"]
        livro = responder_pelo_livro(pergunta, achados, self.modelo)
        situacoes = ", ".join(livro["situacoes"]) or "nada para verificar"
        passos.append(Passo("responder", f"{len(achados)} trechos", f"citações: {situacoes}", time.perf_counter() - inicio))
        return {"livro": livro, "achados": achados, "passos": passos}

    # --- Entrada -------------------------------------------------------------------------

    def perguntar(self, pergunta: str) -> Resposta:
        final = self.grafo.invoke(
            {
                "pergunta": pergunta,
                "mensagens": [HumanMessage(pergunta)],
                "voltas": 0,
                "buscas": 0,
                "feitas": [],
                "achados": [],
                "registros": [],
                "avisos": [],
                "passos": [],
                "livro": None,
            }
        )
        livro = final["livro"]
        return Resposta(
            pergunta=pergunta,
            livro=livro,
            registros=final["registros"],
            avisos=list(dict.fromkeys(final["avisos"])),
            fontes=fontes_do_livro(final["achados"]) if livro else [],
            passos=final["passos"],
        )


def mostrar(resposta: Resposta, passos: bool) -> None:
    if passos:
        print("\n== Passos do agente ==")
        for p in resposta.passos:
            print(f"- {p.acao} [{p.entrada}] → {p.resultado} ({p.segundos:.1f}s)")
    print(f"\n{resposta.texto()}\n")
    if resposta.fontes:
        print("Trechos usados: " + "; ".join(f"{f['especie']} ({f['origem']})" for f in resposta.fontes) + "\n")


def main() -> None:
    p = argparse.ArgumentParser(description="Pergunte ao agente: ele escolhe entre o Livro Vermelho e o GBIF")
    p.add_argument("pergunta", nargs="?")
    p.add_argument("--passos", action="store_true", help="mostra o que o agente decidiu e quanto demorou")
    p.add_argument("--modelo", default=MODELO_LLM, help=f"modelo do Ollama (padrão: {MODELO_LLM})")
    args = p.parse_args()

    agente = Agente(chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO), modelo=args.modelo)
    if args.pergunta:
        mostrar(agente.perguntar(args.pergunta), args.passos)
        return
    while pergunta := input("Pergunta (Enter para sair): ").strip():
        mostrar(agente.perguntar(pergunta), args.passos)


if __name__ == "__main__":
    main()
