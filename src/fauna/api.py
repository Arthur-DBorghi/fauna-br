"""A API REST: o mesmo agente, atendendo por HTTP.

    GET  /saude                         a API está de pé? o índice existe? o Ollama responde?
    POST /perguntar                     {"pergunta": "...", "modo": "agente" ou "rag"}
    GET  /especies/{nome}/registros     só o GBIF, sem modelo nenhum

Uso:
    uv run uvicorn fauna.api:app
    e abra http://127.0.0.1:8000/docs (página de teste que o FastAPI gera sozinho)

Os endpoints são "def" e não "async def" de propósito: a geração trava a thread por segundos, e
o FastAPI roda função comum numa thread separada, sem parar o resto. Com "async def", uma
pergunta seguraria até o /saude.
"""

import logging
import time
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Literal

import chromadb
import httpx
import ollama
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from fauna.agente import Agente, Resposta, fontes_do_livro, responder_pelo_livro
from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.ferramentas import BINOMIO
from fauna.gbif import EspecieNaoEncontrada, GBIFIndisponivel
from fauna.perguntar import buscar

log = logging.getLogger("uvicorn.error").getChild("fauna")  # sai no mesmo log do servidor
AVISO = "Informação de consulta, com fonte. Não é orientação jurídica nem veterinária."


def abrir_agente() -> Agente | None:
    """None se ainda não há índice: a API sobe assim mesmo, e o /saude diz o que falta."""
    cliente = chromadb.PersistentClient(path=str(CHROMA))
    if COLECAO not in [c.name for c in cliente.list_collections()]:
        return None
    colecao = cliente.get_collection(COLECAO)
    return Agente(colecao) if colecao.count() else None


@asynccontextmanager
async def ciclo(app: FastAPI):
    """Roda uma vez, quando a API liga: abrir o banco a cada pedido seria lento à toa."""
    app.state.agente = abrir_agente()
    yield


app = FastAPI(
    title="Fauna BR",
    version="0.1.0",
    description="Répteis e anfíbios ameaçados do Brasil: Livro Vermelho 2018 com página citada e registros do GBIF.",
    lifespan=ciclo,
)


# --- Formatos de entrada e saída (o FastAPI valida e documenta a partir daqui) ---------------


class Pergunta(BaseModel):
    pergunta: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)] = Field(
        examples=["Onde a jararaca-ilhoa já foi registrada?"]
    )
    modo: Literal["agente", "rag"] = Field("agente", description="agente: escolhe as ferramentas; rag: só o livro")


class Fonte(BaseModel):
    especie: str
    origem: str


class Livro(BaseModel):
    texto: str = Field(description="Resposta com as citações já conferidas e corrigidas")
    original: str = Field(description="O que o modelo escreveu, antes da correção")
    situacoes: list[str] = Field(description="O veredito do verificador para cada frase")
    recusou: bool = Field(description="True se a guarda recusou antes de chamar o modelo")


class Conjunto(BaseModel):
    titulo: str
    registros: int
    link: str


class RegistrosGBIF(BaseModel):
    nome: str
    nome_gbif: str
    aproximado: bool
    total: int
    link: str
    consultado_em: str
    por_uf: dict[str, int]
    sem_uf: int
    primeiro_ano: int | None
    ultimo_ano: int | None
    por_tipo: dict[str, int]
    conjuntos: list[Conjunto]
    total_conjuntos: int


class PassoFeito(BaseModel):
    acao: str
    entrada: str
    resultado: str
    segundos: float


class RespostaAPI(BaseModel):
    pergunta: str
    texto: str
    livro: Livro | None
    registros: list[RegistrosGBIF]
    avisos: list[str]
    fontes: list[Fonte]
    passos: list[PassoFeito]
    segundos: float
    aviso_legal: str = AVISO


class Saude(BaseModel):
    pronto: bool
    trechos: int
    ollama: bool
    modelos_faltando: list[str]
    falta: list[str]


# --- Erros: cada falha conhecida vira um código HTTP e uma frase que diz o que fazer ---------


@app.exception_handler(ConnectionError)
@app.exception_handler(httpx.TransportError)
def ollama_fora(request: Request, erro: Exception):
    log.warning("Ollama fora do ar: %s", erro)
    return JSONResponse(status_code=503, content={"detail": "O Ollama não respondeu. Confira se ele está aberto."})


@app.exception_handler(ollama.ResponseError)
def ollama_recusou(request: Request, erro: ollama.ResponseError):
    log.warning("Ollama devolveu erro: %s", erro)
    falta = f"Rode: ollama pull {MODELO_LLM} e ollama pull {MODELO_EMBEDDING}" if erro.status_code == 404 else "Veja o log do Ollama."
    return JSONResponse(status_code=503, content={"detail": f"O Ollama devolveu um erro. {falta}"})


@app.exception_handler(GBIFIndisponivel)
def gbif_fora(request: Request, erro: GBIFIndisponivel):
    # 502: nós estamos bem, quem falhou foi o serviço de que dependemos
    return JSONResponse(status_code=502, content={"detail": "O GBIF não respondeu. Tente de novo em alguns minutos."})


def agente_pronto(request: Request) -> Agente:
    """Dependência dos endpoints: entrega o agente ou responde 503. Nos testes, é trocada por outra."""
    if request.app.state.agente is None:
        raise HTTPException(503, "Ainda não há índice. Rode: python -m fauna.indexar, e reinicie a API.")
    return request.app.state.agente


AgentePronto = Annotated[Agente, Depends(agente_pronto)]


# --- Endpoints -------------------------------------------------------------------------------


@app.get("/saude")
def saude(request: Request) -> Saude:
    agente = request.app.state.agente
    trechos = agente.colecao.count() if agente else 0
    try:
        instalados = {m.model for m in ollama.list().models}
        no_ar = True
    except (ConnectionError, httpx.TransportError, ollama.ResponseError):
        instalados, no_ar = set(), False
    # O Ollama lista "bge-m3:latest" para quem baixou "bge-m3"
    faltando = [m for m in (MODELO_LLM, MODELO_EMBEDDING) if not {m, f"{m}:latest"} & instalados] if no_ar else []
    falta = ([] if trechos else ["índice: rode python -m fauna.indexar e reinicie a API"]) + ([] if no_ar else ["Ollama: abra o programa"])
    falta += [f"modelo: ollama pull {m}" for m in faltando]
    return Saude(pronto=not falta, trechos=trechos, ollama=no_ar, modelos_faltando=faltando, falta=falta)


@app.post("/perguntar")
def perguntar(corpo: Pergunta, agente: AgentePronto) -> RespostaAPI:
    inicio = time.perf_counter()
    if corpo.modo == "agente":
        resposta = agente.perguntar(corpo.pergunta)
    else:
        achados = buscar(agente.colecao, corpo.pergunta)
        livro = responder_pelo_livro(corpo.pergunta, achados, agente.modelo)
        resposta = Resposta(corpo.pergunta, livro, fontes=fontes_do_livro(achados))
    segundos = time.perf_counter() - inicio
    # O log guarda o caminho e o tempo, não o texto da pergunta
    log.info("modo=%s passos=%s segundos=%.1f", corpo.modo, [p.acao for p in resposta.passos], segundos)
    return RespostaAPI(**resposta.dados(), segundos=round(segundos, 2))


@app.get("/especies/{nome}/registros")
def registros(nome: str, agente: AgentePronto) -> RegistrosGBIF:
    """Aceita nome científico ou o nome popular usado no livro."""
    candidatas = agente.catalogo.achar(nome)
    if len(candidatas) > 1:
        nomes = ", ".join(e.nome for e in candidatas)
        raise HTTPException(409, f"Esse nome popular é de mais de uma espécie: {nomes}. Use o nome científico.")
    cientifico = candidatas[0].nome if candidatas else nome.strip()
    if not BINOMIO.fullmatch(cientifico):
        raise HTTPException(404, "Não conheço esse nome popular. Use o nome científico, como Bothrops insularis.")
    try:
        return RegistrosGBIF(**asdict(agente.gbif.registros(cientifico)))
    except EspecieNaoEncontrada:
        raise HTTPException(404, "O GBIF não reconhece esse nome como espécie.") from None
