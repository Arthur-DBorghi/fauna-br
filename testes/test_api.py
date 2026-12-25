"""Testes da API: contratos, erros e o caminho inteiro com o Ollama e o GBIF de mentira."""

import pytest
from fastapi.testclient import TestClient

import fauna.api as api
from fauna.agente import Agente


@pytest.fixture
def cliente(colecao, cliente_gbif, ollama_falso, monkeypatch):
    # O agente aqui usa o ChatOllama de verdade, falando HTTP com o servidor de mentira
    monkeypatch.setattr(api, "abrir_agente", lambda: Agente(colecao, gbif=cliente_gbif))
    with TestClient(api.app) as c:
        yield c


def test_agente_de_ponta_a_ponta(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "A jararaca-ilhoa está ameaçada, e onde já foi registrada?"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["livro"]["situacoes"] == ["ok"]
    assert corpo["registros"][0]["por_uf"] == {"SP": 81, "BA": 1}
    assert [p["acao"] for p in corpo["passos"]] == ["decidir", "buscar_no_livro", "decidir", "registros_no_gbif", "decidir", "responder"]
    assert corpo["aviso_legal"]


def test_modo_rag_nao_passa_pelo_agente(cliente):
    corpo = cliente.post("/perguntar", json={"pergunta": "Onde vive a jararaca-ilhoa?", "modo": "rag"}).json()
    assert corpo["passos"] == [] and corpo["registros"] == []
    assert "p. 211" in corpo["texto"]


def test_guarda_continua_valendo(cliente):
    corpo = cliente.post("/perguntar", json={"pergunta": "A cobra-de-marte está ameaçada?"}).json()
    assert corpo["livro"]["recusou"] is True


@pytest.mark.parametrize("corpo", [{}, {"pergunta": "  "}, {"pergunta": "x" * 501}, {"pergunta": "Onde vive?", "modo": "outro"}])
def test_entrada_invalida(cliente, corpo):
    assert cliente.post("/perguntar", json=corpo).status_code == 422


def test_registros_por_nome_popular(cliente):
    r = cliente.get("/especies/jararaca-ilhoa/registros")
    assert r.status_code == 200 and r.json()["nome"] == "Bothrops insularis"


def test_registros_erros(cliente, gbif_falso):
    assert cliente.get("/especies/perereca/registros").status_code == 409
    assert cliente.get("/especies/bicho-papao/registros").status_code == 404
    assert cliente.get("/especies/Bothrops inventadus/registros").status_code == 404
    gbif_falso.falhas = 99
    assert cliente.get("/especies/jararaca-ilhoa/registros").status_code == 502


def test_saude_pronta(cliente):
    assert cliente.get("/saude").json() == {"pronto": True, "trechos": 5, "ollama": True, "modelos_faltando": [], "falta": []}


def test_sem_indice_diz_o_que_fazer(monkeypatch, ollama_falso):
    monkeypatch.setattr(api, "abrir_agente", lambda: None)
    with TestClient(api.app) as c:
        assert c.get("/saude").json()["pronto"] is False
        r = c.post("/perguntar", json={"pergunta": "Onde vive a jararaca-ilhoa?"})
    assert r.status_code == 503 and "indexar" in r.json()["detail"]


def test_ollama_fechado_vira_503(colecao, cliente_gbif, monkeypatch):
    import ollama

    fechado = ollama.Client(host="http://127.0.0.1:9")
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")
    monkeypatch.setattr(ollama, "list", fechado.list)
    monkeypatch.setattr(api, "abrir_agente", lambda: Agente(colecao, gbif=cliente_gbif))
    with TestClient(api.app) as c:
        assert c.get("/saude").json()["ollama"] is False
        r = c.post("/perguntar", json={"pergunta": "Onde vive a jararaca-ilhoa?"})
    assert r.status_code == 503 and "Ollama" in r.json()["detail"]
