"""Testes da tabela `especies` do painel (painel/dados/especies.csv).

O CSV fica no Git, então estes testes rodam sem os PDFs. Os totais esperados NÃO saem do
nosso código: vêm da Tabela I de cada volume (Vol. IV, p. 18; Vol. V, p. 16), que é a
contagem publicada pelo ICMBio. Se a extração perder ou trocar uma espécie, não bate.
"""

import csv
from collections import Counter

import pytest

import extrair
from fauna.config import FONTES, pedacos_json

# Répteis: a Tabela I soma CR 11, EN 51, VU 23 = 85, mas inclui 5 serpentes ainda não
# descritas (1 CR, 1 EN, 3 VU), que ficaram fora da lista oficial e não têm ficha. 85 - 5 = 80.
TABELA_DO_LIVRO = {
    ("répteis", "CR"): 10,
    ("répteis", "EN"): 50,
    ("répteis", "VU"): 20,
    ("anfíbios", "CR"): 18,
    ("anfíbios", "EN"): 12,
    ("anfíbios", "VU"): 11,
}


@pytest.fixture(scope="module")
def especies():
    with extrair.SAIDA.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_uma_linha_por_especie(especies):
    assert len(especies) == 121
    assert Counter(e["grupo"] for e in especies) == {"répteis": 80, "anfíbios": 41}
    assert len({e["id"] for e in especies}) == 121  # chave primária não se repete


def test_so_o_nome_comum_pode_faltar(especies):
    obrigatorias = [c for c in extrair.COLUNAS if c != "nome_comum"]
    assert [(e["id"], c) for e in especies for c in obrigatorias if not e[c].strip()] == []


def test_categorias_batem_com_a_tabela_do_livro(especies):
    assert Counter((e["grupo"], e["categoria"]) for e in especies) == TABELA_DO_LIVRO


def test_uma_unica_possivelmente_extinta(especies):
    assert [e["nome_cientifico"] for e in especies if e["possivelmente_extinta"] == "1"] == ["Hypsiboas cymbalum"]


def test_ficha_conhecida(especies):
    ilhoa = next(e for e in especies if e["id"] == "bothrops-insularis")
    assert (ilhoa["familia"], ilhoa["categoria"], ilhoa["criterio"]) == ("Viperidae", "CR", "B1ab(v)+2ab(v)")
    assert (ilhoa["fonte"], ilhoa["pagina"]) == ("Livro Vermelho 2018, Vol. IV", "211")


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("Criticamente em Perigo (CR) B1ab(v)+2ab(v)", ("CR", 0, "B1ab(v)+2ab(v)")),
        ("Em Perigo (EN) A2c; B2ab(ii,iii)", ("EN", 0, "A2c; B2ab(ii,iii)")),
        ("Vulnerável VU) B1ab(iii)", ("VU", 0, "B1ab(iii)")),  # falta o "(" no livro
        ("Criticamente em Perigo, Possivelmente Extinta (CR-PEX) A2a; B1ac(iv)", ("CR", 1, "A2a; B1ac(iv)")),
    ],
)
def test_separar_categoria(texto, esperado):
    assert extrair.separar_categoria(texto) == esperado


def test_categoria_desconhecida_da_erro():
    with pytest.raises(ValueError):
        extrair.separar_categoria("Menos Preocupante (LC)")


def test_ficha_em_varios_pedacos_vira_uma_linha():
    base = {
        "tipo": "ficha", "fonte": "lv2018-v4", "fonte_curta": "Livro Vermelho 2018, Vol. IV", "grupo": "répteis",
        "especie": "Caretta caretta", "nome_comum": "desconhecido", "ordem": "Testudines", "familia": "Cheloniidae",
        "categoria": "Em Perigo (EN) A2abcd",
    }  # fmt: skip
    pedacos = [{**base, "pagina_inicio": "100"}, {**base, "pagina_inicio": "99"}, {**base, "tipo": "texto", "especie": ""}]
    linhas = extrair.juntar_pedacos(pedacos)
    assert len(linhas) == 1
    assert linhas[0]["pagina"] == 99  # menor como número; como texto, "100" viria antes de "99"
    assert linhas[0]["nome_comum"] == ""


@pytest.mark.skipif(not all(pedacos_json(f).exists() for f in FONTES), reason="sem dados/processados (rode carregar e cortar)")
def test_csv_esta_em_dia_com_o_codigo(especies):
    novas = extrair.juntar_pedacos(extrair.ler_pedacos())
    assert [{c: str(v) for c, v in linha.items()} for linha in novas] == especies
