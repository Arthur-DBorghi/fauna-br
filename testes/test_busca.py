"""Testes da busca por palavras (BM25) e da junção das listas (RRF)."""

from fauna.busca import IndiceBM25, juntar_rrf, palavras

# Três pedaços parecidos com os reais: duas fichas de Alcatrazes e uma de outra ilha
JARARACA = """[p. 208]
Bothrops alcatraz
Nome comum: jararaca-de-alcatrazes
Criticamente em Perigo (CR)
Bothrops alcatraz é endêmica da Ilha dos Alcatrazes. A Ilha dos Alcatrazes fica no litoral norte
de São Paulo. Incêndios na Ilha dos Alcatrazes ameaçam a espécie."""

PERERECA = """[p. 74]
Ololygon alcatraz
Nome comum: Perereca-de-alcatrazes
Criticamente em Perigo (CR)
Ololygon alcatraz ocorre somente nos bromeliais da Ilha dos Alcatrazes."""

ILHOA = """[p. 211]
Bothrops insularis
Nome comum: jararaca-ilhoa
Criticamente em Perigo (CR)
Bothrops insularis é endêmica da Ilha da Queimada Grande."""


def indice():
    textos = [JARARACA, PERERECA, ILHOA]
    return IndiceBM25(["jararaca", "perereca", "ilhoa"], textos, [{} for _ in textos])


def test_palavras_tira_acento_marca_e_vazias():
    assert palavras("[p. 74]\nA Perereca está na Ilha") == ["perereca", "ilha"]


def test_nome_com_hifen_vira_partes_e_nome_inteiro():
    assert palavras("perereca-de-alcatrazes") == ["perereca", "alcatrazes", "pererecadealcatrazes"]


def test_palavra_rara_decide():
    # "alcatrazes" aparece mais na ficha da jararaca, mas "perereca" só existe na outra:
    # é o caso da pergunta 30, em que a busca por significado trazia a jararaca
    idx = indice()
    assert idx.ids[idx.buscar("A perereca-de-alcatrazes está ameaçada?", 3)[0]] == "perereca"


def test_sem_palavra_em_comum_nao_volta():
    idx = indice()
    assert idx.buscar("tartaruga marinha", 3) == []


def test_rrf_premia_quem_esta_bem_nas_duas_listas():
    vetor = ["jararaca", "ilhoa", "perereca"]
    palavra = ["perereca", "jararaca", "ilhoa"]
    ordem = [i for i, _ in juntar_rrf([vetor, palavra])]
    # jararaca: 1º e 2º; perereca: 3º e 1º; ilhoa: 2º e 3º
    assert ordem == ["jararaca", "perereca", "ilhoa"]


def test_rrf_quem_aparece_numa_lista_so_ainda_entra():
    ordem = [i for i, _ in juntar_rrf([["a", "b"], ["c"]])]
    assert set(ordem) == {"a", "b", "c"}
    assert ordem[-1] == "b"  # 2º numa lista só fica atrás dos dois 1º lugares
