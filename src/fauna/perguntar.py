"""Passos 4 e 5 do RAG: buscar os pedaços mais parecidos e pedir ao LLM uma resposta citada.

Uso:
    uv run python -m fauna.perguntar "A jararaca-ilhoa está ameaçada? Por quê?"
    uv run python -m fauna.perguntar --trechos "..."     (mostra a busca, a verificação e a resposta original)
    uv run python -m fauna.perguntar                     (modo conversa; Enter vazio sai)
    uv run python -m fauna.perguntar --pensar --modelo qwen3:14b "..."
    uv run python -m fauna.perguntar --busca vetor "..."  (só significado; padrão: híbrida, ver busca.py)
"""

import argparse

import chromadb
import ollama

from fauna.busca import CANDIDATOS, MODOS, indice_da_colecao, juntar_rrf
from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.guardas import RECUSA, nome_fora_dos_trechos
from fauna.verificar import corrigir, relatorio, verificar

K = 3  # quantos pedaços entram no prompt

INSTRUCOES = """Você é um assistente sobre a fauna brasileira ameaçada.
Responda em português, usando SOMENTE os trechos fornecidos abaixo.
Regras:
- Dentro dos trechos, uma linha "[p. N]" marca o começo da página N. Cada frase está na página
  da última marca "[p. N]" que aparece ANTES dela.
- Depois de cada afirmação, cite a fonte e a página exata onde a informação aparece, seguindo
  as marcas. A fonte é a que aparece no cabeçalho do trecho (os volumes têm páginas com o mesmo
  número). Exemplos: (Livro Vermelho 2018, Vol. IV, p. 211) para um trecho do Vol. IV;
  (Livro Vermelho 2018, Vol. V, p. 74) para um trecho do Vol. V. Nunca cite um intervalo de páginas.
- Se os trechos não trazem a resposta, diga "Não encontrei isso no Livro Vermelho." e não invente.
- Não dê orientação jurídica nem veterinária.
- Seja direto: no máximo dois parágrafos."""


def paginas(meta: dict) -> str:
    ini, fim = meta["pagina_inicio"], meta["pagina_fim"]
    return str(ini) if ini == fim else f"{ini}-{fim}"


def origem(meta: dict) -> str:
    """De onde veio o trecho: "Livro Vermelho 2018, Vol. V, p. 74-76"."""
    return f"{meta.get('fonte_curta', '')}, p. {paginas(meta)}"


def com_fonte(achados: list[dict]) -> list[tuple[str, str]]:
    """O que o verificador recebe: (texto, fonte curta) de cada trecho."""
    return [(a["texto"], a["meta"]["fonte_curta"]) for a in achados]


def buscar(colecao, pergunta: str, k: int = K, modo: str = "hibrida") -> list[dict]:
    """Devolve os k pedaços mais relevantes.

    modo "vetor": só significado (embeddings no Chroma), como era antes.
    modo "palavra": só palavras (BM25).
    modo "hibrida": as duas listas de CANDIDATOS juntadas por RRF (ver busca.py).
    Cada achado guarda em que posição veio em cada busca, para entender a escolha.
    """
    por_id: dict[str, dict] = {}
    listas = []
    if modo in ("vetor", "hibrida"):
        vetor = ollama.embed(model=MODELO_EMBEDDING, input=[pergunta])["embeddings"][0]
        n = k if modo == "vetor" else CANDIDATOS
        r = colecao.query(query_embeddings=[vetor], n_results=n)
        for pos, (i, t, m, d) in enumerate(zip(r["ids"][0], r["documents"][0], r["metadatas"][0], r["distances"][0]), start=1):
            por_id[i] = {"id": i, "texto": t, "meta": m, "distancia": d, "pos_vetor": pos, "pos_palavra": None}
        listas.append(r["ids"][0])
    if modo in ("palavra", "hibrida"):
        indice = indice_da_colecao(colecao)
        posicoes = indice.buscar(pergunta, CANDIDATOS)
        for pos, j in enumerate(posicoes, start=1):
            i = indice.ids[j]
            achado = por_id.setdefault(
                i, {"id": i, "texto": indice.textos[j], "meta": indice.metas[j], "distancia": None, "pos_vetor": None}
            )
            achado["pos_palavra"] = pos
        listas.append([indice.ids[j] for j in posicoes])
    ordem = juntar_rrf(listas) if len(listas) > 1 else [(i, 0.0) for i in listas[0]]
    return [por_id[i] for i, _ in ordem[:k]]


def como_achou(a: dict) -> str:
    """"vetor 2º, palavra 1º": em que posição o pedaço veio em cada busca (— = não veio)."""
    pv, pp = a.get("pos_vetor"), a.get("pos_palavra")
    partes = []
    if pv is not None or pp is not None:
        partes.append(f"vetor {f'{pv}º' if pv else '—'}, palavra {f'{pp}º' if pp else '—'}")
    if a.get("distancia") is not None:
        partes.append(f"dist. {a['distancia']:.3f}")
    return ", ".join(partes)


def montar_prompt(pergunta: str, achados: list[dict]) -> str:
    blocos = []
    for n, a in enumerate(achados, start=1):
        especie = a["meta"]["especie"] or "texto geral"
        # O cabeçalho diz a fonte, mas NÃO o intervalo de páginas: com "Vol. V, p. 79-81" no
        # cabeçalho, o modelo copiava o intervalo como citação. As páginas vêm das marcas [p. N].
        blocos.append(f"[Trecho {n} | {especie} | {a['meta']['fonte_curta']}]\n{a['texto']}")
    return "TRECHOS:\n\n" + "\n\n---\n\n".join(blocos) + f"\n\nPERGUNTA: {pergunta}"


def campo(obj, nome: str):
    """Lê um campo da resposta do Ollama (objeto ou dicionário, conforme a versão da biblioteca)."""
    valor = getattr(obj, nome, None)
    if valor is None and isinstance(obj, dict):
        valor = obj.get(nome)
    return valor


TEMPERATURA = 0.2  # um pouco de variação deixa o texto mais natural no uso normal
SEMENTE = 42  # semente do sorteio interno do modelo: com temperatura 0, deixa a resposta repetível


def gerar_completo(
    pergunta: str,
    achados: list[dict],
    modelo: str = MODELO_LLM,
    pensar: bool = False,
    contexto: int = 8192,
    temperatura: float = TEMPERATURA,
) -> dict:
    """Gera a resposta e devolve também o "pensamento" (se pensar=True) e quantos tokens saíram.

    pensar=True liga o modo de raciocínio do Qwen3: o modelo escreve um rascunho antes da
    resposta. O Ollama devolve o rascunho separado (message.thinking), então a resposta
    continua limpa para o verificador. O rascunho também ocupa o contexto (num_ctx).
    Antes de chamar o modelo, passa pela guarda de identidade (ver guardas.py).
    """
    ausente = nome_fora_dos_trechos(pergunta, [a["texto"] for a in achados])
    if ausente:
        resposta = f"{RECUSA[:-1]}: os trechos encontrados não falam de “{ausente}”."
        return {"resposta": resposta, "pensamento": "", "tokens": 0, "guarda": True}
    r = ollama.chat(
        model=modelo,
        messages=[
            {"role": "system", "content": INSTRUCOES},
            {"role": "user", "content": montar_prompt(pergunta, achados)},
        ],
        think=pensar,
        options={"temperature": temperatura, "seed": SEMENTE, "num_ctx": contexto},
    )
    msg = r["message"]
    return {
        "resposta": msg["content"].strip(),
        "pensamento": (campo(msg, "thinking") or "").strip(),
        "tokens": campo(r, "eval_count") or 0,
        "guarda": False,
    }


def gerar(pergunta: str, achados: list[dict], modelo: str = MODELO_LLM, pensar: bool = False, contexto: int = 8192, temperatura: float = TEMPERATURA) -> str:
    """Só o texto da resposta (é o que o verificador precisa)."""
    return gerar_completo(pergunta, achados, modelo, pensar, contexto, temperatura)["resposta"]


def responder(colecao, pergunta: str, mostrar_trechos: bool, modelo: str = MODELO_LLM, pensar: bool = False, modo: str = "hibrida") -> None:
    achados = buscar(colecao, pergunta, modo=modo)

    if mostrar_trechos:
        print(f"\n== O que a busca encontrou (busca {modo}; posição em cada lista, distância menor = mais parecido) ==")
        for a in achados:
            print(f"- {a['id']} | {a['meta']['especie'] or 'texto geral'} | {origem(a['meta'])} | {como_achou(a)}")
            print("  " + a["texto"][:200].replace("\n", " ") + "...")
        print()

    saida = gerar_completo(pergunta, achados, modelo, pensar, 16384 if pensar else 8192)
    resposta = saida["resposta"]
    if mostrar_trechos and saida["pensamento"]:
        print("== Pensamento do modelo ==\n" + saida["pensamento"] + "\n")
    frases = verificar(resposta, com_fonte(achados))
    corrigida = corrigir(resposta, frases)
    print(corrigida)
    if mostrar_trechos:
        print("\n== Verificação das citações ==")
        print(relatorio(frases) or "(nada para verificar)")
        if any(f.situacao not in ("ok", "ignorada") for f in frases):
            print("\n== Resposta original do modelo ==\n" + resposta)
    fontes = "; ".join(f"{a['meta']['especie'] or 'texto geral'} ({origem(a['meta'])})" for a in achados)
    print(f"\n\nTrechos usados: {fontes}\n")


def main() -> None:
    p = argparse.ArgumentParser(description="Pergunte sobre os répteis e anfíbios do Livro Vermelho")
    p.add_argument("pergunta", nargs="?")
    p.add_argument("--trechos", action="store_true", help="mostra a busca, a verificação e (se houver) o pensamento")
    p.add_argument("--modelo", default=MODELO_LLM, help=f"modelo do Ollama (padrão: {MODELO_LLM})")
    p.add_argument("--pensar", action="store_true", help="liga o modo de raciocínio (think=True)")
    p.add_argument("--busca", choices=MODOS, default="hibrida", help="hibrida (padrão), vetor ou palavra")
    args = p.parse_args()

    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    if args.pergunta:
        responder(colecao, args.pergunta, args.trechos, args.modelo, args.pensar, args.busca)
        return
    while pergunta := input("Pergunta (Enter para sair): ").strip():
        responder(colecao, pergunta, args.trechos, args.modelo, args.pensar, args.busca)


if __name__ == "__main__":
    main()
