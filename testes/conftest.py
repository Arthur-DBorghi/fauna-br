"""Peças que os testes do agente e da API dividem: um livro pequeno, um GBIF e um Ollama de mentira."""

import threading

import chromadb
import httpx
import pytest

from fauna.gbif import ClienteGBIF
from fauna.indexar import CAMPOS
from ollama_de_mentira import ligar, vetor

IV, V = "Livro Vermelho 2018, Vol. IV", "Livro Vermelho 2018, Vol. V"


def ficha(especie, comum, categoria, pagina, texto, fonte=IV):
    return {
        "especie": especie, "nome_comum": comum, "categoria": categoria, "ordem": "", "familia": "", "autores": "",
        "pagina_inicio": str(pagina), "pagina_fim": str(pagina), "tipo": "ficha",
        "fonte": "lv2018-v4" if fonte == IV else "lv2018-v5", "fonte_curta": fonte,
        "grupo": "répteis" if fonte == IV else "anfíbios",
        "texto": f"[p. {pagina}]\n{especie}\nNome comum: {comum}\n{categoria}\n{texto}",
    }  # fmt: skip


# Textos inventados para o teste, curtos, no formato das fichas
FICHAS = [
    ficha("Bothrops insularis", "jararaca-ilhôa", "Criticamente em Perigo (CR)", 211,
          "A jararaca-ilhoa é endêmica da Ilha da Queimada Grande e sofre com a captura ilegal."),
    ficha("Bothrops alcatraz", "jararaca-de-alcatrazes", "Criticamente em Perigo (CR)", 208,
          "A jararaca-de-alcatrazes é endêmica da Ilha dos Alcatrazes no litoral paulista."),
    ficha("Bothrops otavioi", "Nome comum desconhecido", "Criticamente em Perigo (CR)", 214,
          "Serpente conhecida somente da Ilha de Vitória no litoral norte de São Paulo."),
    ficha("Hypsiboas cymbalum", "perereca", "Criticamente em Perigo (CR-PEX)", 69,
          "A perereca não é registrada desde a descrição, em Campo Grande.", V),
    ficha("Ololygon alcatraz", "perereca, perereca-de-alcatrazes", "Criticamente em Perigo (CR)", 74,
          "A perereca-de-alcatrazes vive nos bromeliais da Ilha dos Alcatrazes.", V),
]  # fmt: skip


@pytest.fixture
def colecao(tmp_path):
    c = chromadb.PersistentClient(path=str(tmp_path / "chroma")).create_collection("fauna_br", metadata={"hnsw:space": "cosine"})
    c.add(
        ids=[f"t-{i}" for i in range(len(FICHAS))],
        documents=[f["texto"] for f in FICHAS],
        embeddings=[vetor(f["texto"]) for f in FICHAS],
        metadatas=[{k: f[k] for k in CAMPOS} for f in FICHAS],
    )
    return c


# Contagens que a API do GBIF deu para Bothrops insularis em 25/12/2026 (os anos, só alguns)
CONTAGENS = {
    "stateProvince": {"São Paulo": 60, "Sao Paulo": 17, "Sao paulo": 2, "Bahia": 1, "Sao Paulo, Litoral Sul": 1, "Sp": 1},
    "year": {"1920": 13, "2004": 9, "2024": 1},
    "basisOfRecord": {"PRESERVED_SPECIMEN": 52, "HUMAN_OBSERVATION": 51, "MATERIAL_CITATION": 1, "MATERIAL_SAMPLE": 1},
    "datasetKey": {"aaa": 27, "bbb": 24, "ccc": 14, "ddd": 8},
}
NOMES = {
    "Bothrops insularis": {"usageKey": 5220757, "canonicalName": "Bothrops insularis", "rank": "SPECIES", "matchType": "EXACT", "confidence": 100},
    "Bothrops otavioi": {"usageKey": 1, "canonicalName": "Bothrops otavioi", "rank": "SPECIES", "matchType": "EXACT", "confidence": 100},
    "Hypsiboas cymbalum": {
        "usageKey": 2428876, "acceptedUsageKey": 10837805, "canonicalName": "Hypsiboas cymbalum", "species": "Boana cymbalum",
        "status": "SYNONYM", "rank": "SPECIES", "matchType": "EXACT", "confidence": 100,
    },
}  # fmt: skip
GENERO = {"usageKey": 9064312, "canonicalName": "Bothrops", "rank": "GENUS", "matchType": "HIGHERRANK", "confidence": 95}


class GBIFDeMentira:
    """Responde como a API: um facet por chamada, e o gênero quando não conhece a espécie."""

    def __init__(self):
        self.pedidos: list[httpx.Request] = []
        self.falhas = 0  # quantas das próximas chamadas devolvem 503
        self.vazias: set[int] = set()  # chaves sem nenhum registro no Brasil

    def __call__(self, pedido: httpx.Request) -> httpx.Response:
        self.pedidos.append(pedido)
        if self.falhas:
            self.falhas -= 1
            return httpx.Response(503)
        p, caminho = pedido.url.params, pedido.url.path
        if caminho.endswith("species/match"):
            return httpx.Response(200, json=NOMES.get(p["name"], GENERO))
        if "/dataset/" in caminho:
            return httpx.Response(200, json={"title": f"Coleção {caminho[-3:]}"})
        if int(p["taxonKey"]) in self.vazias:
            return httpx.Response(200, json={"count": 0, "facets": [{"field": p["facet"], "counts": []}]})
        contagens = [{"name": k, "count": n} for k, n in CONTAGENS[p["facet"]].items()]
        return httpx.Response(200, json={"count": 105, "facets": [{"field": p["facet"], "counts": contagens}]})


@pytest.fixture
def gbif_falso():
    return GBIFDeMentira()


@pytest.fixture
def cliente_gbif(gbif_falso):
    return ClienteGBIF(http=httpx.Client(transport=httpx.MockTransport(gbif_falso)), espera=0)


@pytest.fixture
def ollama_falso(monkeypatch):
    """Liga o Ollama de mentira e aponta para ele tanto a biblioteca ollama quanto o ChatOllama."""
    import ollama

    servidor = ligar()
    threading.Thread(target=servidor.serve_forever, args=(0.02,), daemon=True).start()
    url = f"http://127.0.0.1:{servidor.server_port}"
    monkeypatch.setenv("OLLAMA_HOST", url)
    cliente = ollama.Client(host=url)
    for nome in ("chat", "embed", "list"):
        monkeypatch.setattr(ollama, nome, getattr(cliente, nome))
    yield url
    servidor.shutdown()
