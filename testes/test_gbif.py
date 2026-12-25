"""Testes do cliente do GBIF: contagem, nomes, estados e falhas de rede."""

import os

import pytest

from fauna.gbif import ClienteGBIF, EspecieNaoEncontrada, GBIFIndisponivel, em_texto, normalizar_uf


@pytest.mark.parametrize(
    ("texto", "uf"),
    [
        ("São Paulo", "SP"), ("Sao paulo", "SP"), ("Sp", "SP"), ("Sao Paulo, Litoral Sul", "SP"), ("Estado de São Paulo", "SP"),
        ("Rio Grande do Sul", "RS"), ("Mato Grosso", "MT"), ("Mato Grosso do Sul", "MS"),
        ("Bahia / Minas Gerais", None), ("Atlantic Ocean", None), ("", None),
    ],
)  # fmt: skip
def test_estado_escrito_de_varios_jeitos(texto, uf):
    assert normalizar_uf(texto) == uf


def test_junta_as_grafias_e_conta_o_que_sobrou(cliente_gbif):
    r = cliente_gbif.registros("Bothrops insularis")
    assert r.por_uf == {"SP": 81, "BA": 1}
    assert r.sem_uf == 105 - 82
    assert (r.primeiro_ano, r.ultimo_ano) == (1920, 2024)
    assert r.por_tipo["exemplar de coleção"] == 52
    assert (len(r.conjuntos), r.total_conjuntos) == (3, 4)


def test_um_facet_por_chamada(cliente_gbif, gbif_falso):
    # a API só atende o primeiro facet: dois na mesma chamada perderiam dados sem erro nenhum
    cliente_gbif.registros("Bothrops insularis")
    buscas = [p for p in gbif_falso.pedidos if "occurrence" in p.url.path]
    assert len(buscas) == 4
    assert all(len(p.url.params.get_list("facet")) == 1 for p in buscas)


def test_nome_antigo_usa_a_chave_do_nome_atual(cliente_gbif, gbif_falso):
    r = cliente_gbif.registros("Hypsiboas cymbalum")
    assert r.nome_gbif == "Boana cymbalum"
    assert "10837805" in r.link
    assert "Hypsiboas cymbalum (no GBIF, Boana cymbalum)" in em_texto(r)


def test_especie_desconhecida_nao_vira_o_genero(cliente_gbif, gbif_falso):
    with pytest.raises(EspecieNaoEncontrada):
        cliente_gbif.registros("Bothrops inventadus")
    assert len(gbif_falso.pedidos) == 1  # nem chegou a contar os registros do gênero


def test_repete_quando_a_falha_e_passageira(cliente_gbif, gbif_falso):
    gbif_falso.falhas = 2
    assert cliente_gbif.registros("Bothrops insularis").total == 105


def test_desiste_depois_de_tres_tentativas(cliente_gbif, gbif_falso):
    gbif_falso.falhas = 99
    with pytest.raises(GBIFIndisponivel):
        cliente_gbif.registros("Bothrops insularis")
    assert len(gbif_falso.pedidos) == 3


def test_segunda_consulta_sai_do_cache(cliente_gbif, gbif_falso):
    cliente_gbif.registros("Bothrops insularis")
    antes = len(gbif_falso.pedidos)
    cliente_gbif.registros("bothrops insularis")
    assert len(gbif_falso.pedidos) == antes


def test_zero_registros_nao_vira_ausencia_da_especie(cliente_gbif, gbif_falso):
    gbif_falso.vazias.add(10837805)
    texto = em_texto(cliente_gbif.registros("Hypsiboas cymbalum"))
    assert "nenhum registro no Brasil" in texto and "não quer dizer" in texto


def test_resposta_nao_traz_coordenadas(cliente_gbif):
    texto = em_texto(cliente_gbif.registros("Bothrops insularis")).lower()
    assert "latitude" not in texto and "coordenada" not in texto


@pytest.mark.skipif(not os.getenv("FAUNA_AO_VIVO"), reason="usa a internet; ligue com FAUNA_AO_VIVO=1")
def test_ao_vivo():
    gbif = ClienteGBIF()
    r = gbif.registros("Bothrops insularis")
    assert r.total >= 100 and next(iter(r.por_uf)) == "SP" and r.ultimo_ano >= 2024 and r.conjuntos
    assert gbif.registros("Hypsiboas cymbalum").nome_gbif == "Boana cymbalum"
    with pytest.raises(EspecieNaoEncontrada):
        gbif.registros("Bothrops inventadus")
