"""As duas ferramentas do agente e as regras de quando cada uma pode rodar.

O modelo só ESCOLHE a ferramenta e o argumento. Quem executa é este código, e ele não confia
no argumento: um modelo de 8B troca espécie com facilidade, e aí a consulta sairia certinha,
com link e tudo, sobre o bicho errado.

A regra do GBIF (tem_origem): a espécie precisa estar na PERGUNTA ou nos TRECHOS que a busca já
trouxe. Se o modelo tirou o nome da própria memória, a ferramenta recusa e manda buscar no livro
primeiro. É isso que faz "qual serpente só vive na Ilha de Vitória, e onde já foi registrada?"
virar dois passos: o livro diz qual é, e só então o GBIF diz onde.
"""

import re
from dataclasses import dataclass

from langchain_core.tools import tool

from fauna.guardas import so_letras, variantes

BINOMIO = re.compile(r"[A-Z][a-z]+ [a-z]{3,}(?: [a-z]{3,})?")


# O nome, a docstring e os tipos das duas funções abaixo SÃO o que o modelo lê para escolher
# (o @tool transforma isso num esquema JSON). O corpo não roda: quem executa é o agente.py, que
# precisa guardar os trechos e os registros, e não só devolver um texto.


@tool
def buscar_no_livro(consulta: str) -> str:
    """Busca nas fichas do Livro Vermelho 2018 (ICMBio) sobre répteis e anfíbios ameaçados do Brasil.
    Use para categoria de ameaça, critérios, motivos, ameaças, distribuição, hábitat, população,
    conservação, comparações, listas e para descobrir QUAL é a espécie quando a pergunta só a descreve.

    Args:
        consulta: o que procurar, em português, com o nome do animal se houver.
    """
    raise NotImplementedError


@tool
def registros_no_gbif(especie: str) -> str:
    """Consulta no GBIF os registros de ocorrência de UMA espécie no Brasil: quantos são, em que
    estados, em que anos e quem publicou. Use quando a pergunta fala em registros, avistamentos,
    observações, coletas, "onde já foi vista" ou no GBIF.

    Args:
        especie: nome científico, ou o nome popular que está na pergunta.
    """
    raise NotImplementedError


FERRAMENTAS = [buscar_no_livro, registros_no_gbif]


@dataclass(frozen=True)
class Especie:
    nome: str  # Bothrops insularis
    populares: tuple[str, ...]  # ("jararaca-ilhôa",)
    categoria: str
    grupo: str


class NomeRecusado(Exception):
    """O nome não pode ser consultado. A mensagem volta para o modelo, que pode tentar de novo."""


class Catalogo:
    """As espécies do livro, lidas dos metadados que já estão no Chroma (nome científico e populares)."""

    def __init__(self, metadados: list[dict]):
        self.especies: dict[str, Especie] = {}
        for m in metadados:
            nome = m.get("especie")
            if nome and nome not in self.especies:
                comum = m.get("nome_comum") or ""
                populares = () if "desconhecido" in comum else tuple(p.strip() for p in comum.split(",") if p.strip())
                self.especies[nome] = Especie(nome, populares, m.get("categoria", ""), m.get("grupo", ""))

    def achar(self, texto: str) -> list[Especie]:
        """Pelo nome científico ou popular, sem ligar para acento, hífen ou plural. Um nome popular
        pode ser de mais de uma espécie: por isso devolve lista."""
        pedidos = variantes(texto.strip())
        cientifico = [e for e in self.especies.values() if so_letras(e.nome) in pedidos]
        return cientifico or [e for e in self.especies.values() if any(so_letras(p) in pedidos for p in e.populares)]


def _mencionado(nome: str, texto: str) -> bool:
    procurado = so_letras(nome)
    return bool(procurado) and procurado in so_letras(texto)


def tem_origem(especie: Especie, pergunta: str, achados: list[dict]) -> bool:
    """A espécie veio da pergunta ou dos trechos, e não da memória do modelo?"""
    if any(a["meta"].get("especie") == especie.nome for a in achados):
        return True
    return any(_mencionado(n, pergunta) for n in (especie.nome, *especie.populares))


def resolver_especie(pedido: str, catalogo: Catalogo, pergunta: str, achados: list[dict]) -> str:
    """Do que o modelo pediu ao nome científico que pode ser consultado. Levanta NomeRecusado."""
    pedido = pedido.strip()
    candidatas = catalogo.achar(pedido)
    if len(candidatas) > 1:
        nos_trechos = [e for e in candidatas if any(a["meta"].get("especie") == e.nome for a in achados)]
        if len(nos_trechos) != 1:
            nomes = ", ".join(e.nome for e in candidatas)
            raise NomeRecusado(f'"{pedido}" é nome popular de mais de uma espécie: {nomes}. Use o nome científico de uma delas.')
        candidatas = nos_trechos
    if candidatas:
        if not tem_origem(candidatas[0], pergunta, achados):
            raise NomeRecusado(f"{candidatas[0].nome} não está na pergunta nem nos trechos. Use buscar_no_livro para confirmar a espécie.")
        return candidatas[0].nome
    # Fora do livro (não ameaçada, ou nome novo): só se a própria pessoa escreveu o nome científico
    if BINOMIO.fullmatch(pedido) and _mencionado(pedido, pergunta):
        return pedido
    raise NomeRecusado(f'Não sei qual é a espécie "{pedido}". Use buscar_no_livro para descobrir o nome científico.')
