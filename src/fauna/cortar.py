"""Passo 2 do RAG: cortar o texto em pedaços (chunks).

Ideia: cada ficha de espécie do Livro Vermelho vira um pedaço (ou alguns, se for longa).
Assim a busca devolve "a ficha da jararaca-ilhoa" inteira, e não meia página misturando
o fim de uma espécie com o começo de outra.

Como achamos onde começa uma ficha: toda ficha tem a linha "Categoria de risco de extinção...".
O nome científico vem logo acima dela. Se o marcador quase não aparecer (o PDF pode ser
diferente do esperado), o script cai no modo simples: pedaços de tamanho fixo.

Uso:
    uv run python -m fauna.cortar
    uv run python -m fauna.cortar --modo tamanho        (força o modo simples)
    uv run python -m fauna.cortar --marcador "Justificativa"
"""

import argparse
import json
import re

from fauna.config import FONTE, PAGINAS_JSON, PEDACOS_JSON

MARCADOR_PADRAO = r"Categoria de risco de extin"
# Nome científico: gênero com maiúscula + epíteto(s) em minúscula. Ex.: "Mesoclemmys hogei"
NOME_CIENTIFICO = re.compile(r"^([A-Z][a-z]+ [a-z]{3,}(?: [a-z]{3,})?)\b")
# Com autor e ano logo depois, é quase certeza: "Bothrops insularis (Amaral, 1921)"
COM_AUTOR = re.compile(r"^[A-Z][a-z]+ [a-z]{3,}(?: [a-z]{3,})?\s+\(?[A-ZÀ-Ý].*\d{4}\)?\s*$")


def achar_especie(linhas: list[tuple[int, str]], marca: int) -> tuple[int, str]:
    """Sobe até 8 linhas a partir do marcador procurando o nome científico.
    Prefere a linha com autor e ano; ignora linhas com ":" (ex.: "Nome comum: ...")."""
    candidatos = []
    for j in range(marca - 1, max(marca - 9, -1), -1):
        linha = linhas[j][1]
        if ":" in linha:
            continue
        achou = NOME_CIENTIFICO.match(linha)
        if achou:
            candidatos.append((j, achou.group(1), bool(COM_AUTOR.match(linha))))
    for j, nome, com_autor in candidatos:
        if com_autor:
            return j, nome
    if candidatos:
        return candidatos[0][0], candidatos[0][1]
    return marca, ""
TAMANHO_MAX = 3500  # caracteres por pedaço (~900 tokens); fichas maiores são divididas
SOBREPOSICAO = 300  # no modo tamanho, repete o fim do pedaço anterior para não perder contexto


def linhas_com_pagina(paginas: list[dict]) -> list[tuple[int, str]]:
    linhas = []
    for pg in paginas:
        for linha in pg["texto"].splitlines():
            linha = linha.strip()
            if linha:
                linhas.append((pg["pagina"], linha))
    return linhas


def dividir(texto: str, tamanho: int, sobreposicao: int) -> list[str]:
    """Corta texto longo em partes, tentando quebrar em fim de parágrafo/frase."""
    partes, inicio = [], 0
    while inicio < len(texto):
        fim = min(inicio + tamanho, len(texto))
        if fim < len(texto):
            quebra = max(texto.rfind("\n", inicio + tamanho // 2, fim), texto.rfind(". ", inicio + tamanho // 2, fim))
            if quebra > inicio:
                fim = quebra + 1
        partes.append(texto[inicio:fim].strip())
        if fim >= len(texto):
            break
        inicio = max(fim - sobreposicao, inicio + 1)
    return [p for p in partes if p]


def pedaco(texto: str, pag_ini: int, pag_fim: int, especie: str, tipo: str) -> dict:
    return {
        "texto": texto,
        "especie": especie,
        "pagina_inicio": pag_ini,
        "pagina_fim": pag_fim,
        "tipo": tipo,  # "ficha" ou "texto"
        "fonte": FONTE,
    }


def bloco_em_pedacos(bloco: list[tuple[int, str]], especie: str, tipo: str) -> list[dict]:
    """Transforma um bloco de linhas em 1+ pedaços, guardando a página de cada parte."""
    if not bloco:
        return []
    # Guarda em que posição do texto cada página começa, para saber a página de cada parte
    texto, inicios = "", []
    for pagina, linha in bloco:
        inicios.append((len(texto), pagina))
        texto += linha + "\n"

    def pagina_em(pos: int) -> int:
        atual = inicios[0][1]
        for ini, pg in inicios:
            if ini > pos:
                break
            atual = pg
        return atual

    if len(texto) <= TAMANHO_MAX:
        return [pedaco(texto.strip(), bloco[0][0], bloco[-1][0], especie, tipo)]

    resultado, pos = [], 0
    for i, parte in enumerate(dividir(texto, TAMANHO_MAX, SOBREPOSICAO if tipo == "texto" else 0)):
        pos = texto.find(parte[:50], max(pos - SOBREPOSICAO, 0))
        ini, fim = pagina_em(max(pos, 0)), pagina_em(max(pos, 0) + len(parte) - 1)
        # Na ficha dividida, repete o nome da espécie no começo de cada parte (ajuda a busca)
        if tipo == "ficha" and i > 0:
            parte = f"{especie} (continuação)\n{parte}"
        resultado.append(pedaco(parte, ini, fim, especie, tipo))
    return resultado


def cortar_por_ficha(linhas: list[tuple[int, str]], marcador: str) -> list[dict] | None:
    regex = re.compile(marcador, re.IGNORECASE)
    marcas = [i for i, (_, l) in enumerate(linhas) if regex.search(l)]
    if len(marcas) < 5:
        return None

    # Para cada marcador, o começo da ficha é a linha do nome científico logo acima
    inicios = [achar_especie(linhas, m) for m in marcas]

    pedacos = bloco_em_pedacos(linhas[: inicios[0][0]], "", "texto")  # introdução do volume
    for k, (inicio, especie) in enumerate(inicios):
        fim = inicios[k + 1][0] if k + 1 < len(inicios) else len(linhas)
        pedacos += bloco_em_pedacos(linhas[inicio:fim], especie, "ficha")
    return pedacos


def main() -> None:
    p = argparse.ArgumentParser(description="Corta paginas.json em pedaços -> pedacos.json")
    p.add_argument("--modo", choices=["ficha", "tamanho"], default="ficha")
    p.add_argument("--marcador", default=MARCADOR_PADRAO, help="regex da linha que marca cada ficha")
    args = p.parse_args()

    paginas = json.loads(PAGINAS_JSON.read_text(encoding="utf-8"))
    linhas = linhas_com_pagina(paginas)

    pedacos = cortar_por_ficha(linhas, args.marcador) if args.modo == "ficha" else None
    if pedacos is None:
        if args.modo == "ficha":
            print(f"Marcador '{args.marcador}' apareceu menos de 5 vezes; usando pedaços por tamanho.")
        pedacos = bloco_em_pedacos(linhas, "", "texto")

    for i, pd in enumerate(pedacos):
        pd["id"] = f"lv2018-v4-{i:04d}"
    PEDACOS_JSON.write_text(json.dumps(pedacos, ensure_ascii=False, indent=1), encoding="utf-8")

    fichas = [pd for pd in pedacos if pd["tipo"] == "ficha"]
    especies = sorted({pd["especie"] for pd in fichas if pd["especie"]})
    sem_nome = sum(1 for pd in fichas if not pd["especie"])
    tamanhos = sorted(len(pd["texto"]) for pd in pedacos)
    print(f"{len(pedacos)} pedaços ({len(fichas)} de fichas, {len(especies)} espécies) -> {PEDACOS_JSON}")
    print(f"tamanho: mín {tamanhos[0]}, mediana {tamanhos[len(tamanhos) // 2]}, máx {tamanhos[-1]} caracteres")
    if sem_nome:
        print(f"atenção: {sem_nome} pedaços de ficha sem nome científico identificado")
    print("primeiras espécies:", ", ".join(especies[:8]))


if __name__ == "__main__":
    main()
