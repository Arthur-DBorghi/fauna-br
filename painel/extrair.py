"""Etapa 1 do painel: transformar os pedaços do RAG na tabela `especies`.

    dados/processados/<fonte>/pedacos.json  ->  painel/dados/especies.csv

O grão da tabela é UMA LINHA POR ESPÉCIE. O pedacos.json tem outro grão (um pedaço de
texto por linha), e uma ficha longa vira 2, 3 ou mais pedaços. Contar pedaços daria 171
"espécies"; o certo é 121. Por isso o primeiro passo é agrupar.

Este script só LÊ o que o RAG já produziu. Não muda nada em src/fauna.

Uso (depois de carregar e cortar, ver o README):
    uv run python painel/extrair.py
"""

import csv
import json
import re
from pathlib import Path

from fauna.config import FONTES, pedacos_json

SAIDA = Path(__file__).parent / "dados" / "especies.csv"

COLUNAS = [
    "id",  # chave primária: "bothrops-insularis"
    "nome_cientifico",
    "nome_comum",  # vazio quando o livro diz "desconhecido"
    "grupo",  # répteis | anfíbios
    "ordem",
    "familia",
    "categoria",  # CR | EN | VU
    "possivelmente_extinta",  # 1 = marcada (CR-PEX) no livro
    "criterio",  # código da IUCN que justifica a categoria: "B1ab(v)+2ab(v)"
    "fonte",  # "Livro Vermelho 2018, Vol. IV"
    "pagina",  # onde a ficha começa (número impresso no livro)
]

# "Criticamente em Perigo (CR) B1ab(v)+2ab(v)" -> CR, "", "B1ab(v)+2ab(v)"
# O "(" é opcional porque a ficha da Amerotyphlops paucisquamus (Vol. IV, p. 157) foi
# impressa sem ele: "Vulnerável VU) B1ab(iii)".
CATEGORIA = re.compile(r"\b(CR|EN|VU)(-PEX)?\)\s*(\S.*)$")


def separar_categoria(texto: str) -> tuple[str, int, str]:
    """Devolve (sigla, possivelmente_extinta, critério).

    Texto fora do padrão dá erro em vez de virar um palpite ou uma célula vazia: num
    painel, um valor errado em silêncio é pior do que um script que para.
    """
    achou = CATEGORIA.search(texto)
    if not achou:
        raise ValueError(f"Categoria fora do padrão: {texto!r}")
    sigla, pex, criterio = achou.groups()
    return sigla, int(bool(pex)), criterio.strip()


def juntar_pedacos(pedacos: list[dict]) -> list[dict]:
    """Muda o grão: de um pedaço por linha para uma espécie por linha."""
    fichas: dict[tuple[str, str], list[dict]] = {}
    for p in pedacos:
        if p["tipo"] == "ficha":  # "texto" é a introdução do volume, não uma espécie
            fichas.setdefault((p["fonte"], p["especie"]), []).append(p)

    linhas = []
    for (_, especie), partes in fichas.items():
        p = partes[0]  # os campos do cabeçalho se repetem iguais em todos os pedaços da ficha
        sigla, pex, criterio = separar_categoria(p["categoria"])
        nome_comum = p["nome_comum"].strip()
        linhas.append(
            {
                "id": especie.lower().replace(" ", "-"),
                "nome_cientifico": especie,
                "nome_comum": "" if nome_comum.lower() == "desconhecido" else nome_comum,
                "grupo": p["grupo"],
                "ordem": p["ordem"],
                "familia": p["familia"],
                "categoria": sigla,
                "possivelmente_extinta": pex,
                "criterio": criterio,
                "fonte": p["fonte_curta"],
                "pagina": min(int(x["pagina_inicio"]) for x in partes),
            }
        )
    return linhas


def ler_pedacos() -> list[dict]:
    pedacos = []
    for fonte_id in FONTES:
        pedacos += json.loads(pedacos_json(fonte_id).read_text(encoding="utf-8"))
    return pedacos


def gravar(linhas: list[dict]) -> None:
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig: com essa marca no início, Excel e Power BI reconhecem os acentos sozinhos
    with SAIDA.open("w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


def main() -> None:
    pedacos = ler_pedacos()
    linhas = juntar_pedacos(pedacos)
    gravar(linhas)
    fichas = sum(p["tipo"] == "ficha" for p in pedacos)
    print(f"{fichas} pedaços de ficha -> {len(linhas)} espécies -> {SAIDA}")


if __name__ == "__main__":
    main()
