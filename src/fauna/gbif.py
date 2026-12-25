"""Cliente do GBIF: onde e quando uma espécie já foi registrada no Brasil.

O GBIF (gbif.org) junta registros de museus, universidades e aplicativos como o iNaturalist.
A API é pública e não pede cadastro. Aqui ela responde uma pergunta só: "quantos registros há
desta espécie no Brasil, em que estados, de quando e quem publicou".

Decisões deste arquivo:
- A API conta, o código não baixa registro por registro: pedimos limit=0 e um "facet", que é a
  contagem por valor (o GROUP BY da API). A API só atende UM facet por chamada: se mandar dois,
  ela responde só o primeiro, sem avisar. Por isso é uma chamada para cada um.
- Nome antigo vira nome atual. O livro diz "Hypsiboas cymbalum"; o GBIF usa "Boana cymbalum" e
  marca o antigo como sinônimo. A consulta usa a chave do nome aceito.
- Espécie que não existe no GBIF é recusada. Para um nome desconhecido, a API devolve o GÊNERO
  (matchType HIGHERRANK). Sem essa checagem, "Bothrops inventadus" traria os registros de todas
  as jararacas do Brasil.
- Estado é texto livre: "São Paulo", "Sao paulo", "Sp" e "Sao Paulo, Litoral Sul" são o mesmo
  lugar. normalizar_uf() junta tudo na sigla e o que não reconhece fica contado à parte.
- Sem coordenadas, de propósito. O livro aponta a captura ilegal como ameaça a várias espécies;
  a resposta para no nível do estado.
"""

import re
import threading
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

import httpx

from fauna.verificar import normalizar

URL = "https://api.gbif.org/v1"
SITE = "https://www.gbif.org/occurrence/search"
TENTATIVAS = 3
VALE_REPETIR = {429, 500, 502, 503, 504}  # "tente mais tarde"; um 404 não melhora repetindo
VALIDADE_CACHE = 3600  # segundos: os registros mudam devagar, não precisa perguntar toda hora
CONFIANCA_MIN = 90  # para aceitar um nome parecido (matchType FUZZY)
CONJUNTOS_CITADOS = 3

UFS = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão",
    "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará",
    "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima",
    "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}  # fmt: skip
_UF_POR_TEXTO = {normalizar(nome): uf for uf, nome in UFS.items()} | {uf.lower(): uf for uf in UFS}

TIPOS = {
    "PRESERVED_SPECIMEN": "exemplar de coleção",
    "HUMAN_OBSERVATION": "observação",
    "MACHINE_OBSERVATION": "registro automático",
    "MATERIAL_SAMPLE": "amostra",
    "MATERIAL_CITATION": "citação em publicação",
    "FOSSIL_SPECIMEN": "fóssil",
}


class GBIFIndisponivel(Exception):
    """A API não respondeu (rede, limite de uso ou erro do servidor)."""


class EspecieNaoEncontrada(Exception):
    """O GBIF não conhece esse nome como espécie."""


@dataclass
class Registros:
    nome: str  # como foi pedido (o nome do livro)
    nome_gbif: str  # o nome aceito hoje no GBIF
    aproximado: bool  # True quando o GBIF casou por semelhança, não por nome idêntico
    total: int
    link: str
    consultado_em: str
    por_uf: dict[str, int] = field(default_factory=dict)  # {"SP": 80}, do maior para o menor
    sem_uf: int = 0  # sem estado, ou com um texto que não deu para reconhecer
    primeiro_ano: int | None = None
    ultimo_ano: int | None = None
    por_tipo: dict[str, int] = field(default_factory=dict)
    conjuntos: list[dict] = field(default_factory=list)  # os maiores: {"titulo", "registros", "link"}
    total_conjuntos: int = 0


def normalizar_uf(texto: str) -> str | None:
    """"Sao Paulo, Litoral Sul" -> "SP". None se não reconhece ou se o texto cita dois estados."""
    achadas = set()
    for parte in re.split(r"[,;/()\-]", normalizar(texto)):
        parte = re.sub(r"^(estado|state) (de|do|da|of) ", "", parte.strip())
        if parte in _UF_POR_TEXTO:
            achadas.add(_UF_POR_TEXTO[parte])
    return achadas.pop() if len(achadas) == 1 else None


class ClienteGBIF:
    def __init__(self, http: httpx.Client | None = None, espera: float = 0.5, relogio: Callable[[], float] = time.monotonic):
        # http, espera e relogio entram por parâmetro para os testes não dependerem da rede nem do tempo
        self._http = http or httpx.Client(timeout=10, headers={"User-Agent": "fauna-br/0.1"})
        self._espera = espera
        self._relogio = relogio
        self._cache: dict[str, tuple[float, Registros]] = {}
        self._trava = threading.Lock()  # a API atende em várias threads

    def _get(self, caminho: str, **parametros) -> dict:
        """GET com repetição: espera 0,5 s e depois 1 s quando o erro é passageiro."""
        motivo = ""
        for tentativa in range(TENTATIVAS):
            if tentativa:
                time.sleep(self._espera * 2 ** (tentativa - 1))
            try:
                r = self._http.get(f"{URL}/{caminho}", params=parametros)
            except httpx.TransportError as erro:  # sem rede, tempo esgotado, conexão recusada
                motivo = type(erro).__name__
                continue
            if r.status_code in VALE_REPETIR:
                motivo = f"HTTP {r.status_code}"
                continue
            if r.is_error:
                raise GBIFIndisponivel(f"HTTP {r.status_code}")
            try:
                return r.json()
            except ValueError as erro:
                raise GBIFIndisponivel("resposta que não é JSON") from erro
        raise GBIFIndisponivel(motivo)

    def _especie(self, nome: str) -> tuple[int, str, bool]:
        """Nome científico -> (chave do nome aceito, nome aceito, casou por semelhança?)."""
        m = self._get("species/match", name=nome, kingdom="Animalia")
        tipo = m.get("matchType")
        parecido = tipo == "FUZZY" and m.get("confidence", 0) >= CONFIANCA_MIN
        if m.get("rank") not in ("SPECIES", "SUBSPECIES") or not (tipo == "EXACT" or parecido):
            raise EspecieNaoEncontrada(nome)
        if m.get("acceptedUsageKey"):  # sinônimo: segue para o nome que vale hoje
            return m["acceptedUsageKey"], m.get("species") or m["canonicalName"], parecido
        return m["usageKey"], m["canonicalName"], parecido

    def _contar(self, chave: int, campo: str) -> tuple[int, dict[str, int]]:
        r = self._get(
            "occurrence/search", taxonKey=chave, country="BR", occurrenceStatus="PRESENT",
            limit=0, facet=campo, facetLimit=300,
        )  # fmt: skip
        contagens = r["facets"][0]["counts"] if r.get("facets") else []
        return r["count"], {c["name"]: c["count"] for c in contagens}

    def registros(self, nome: str) -> Registros:
        chave_cache = normalizar(nome).strip()
        with self._trava:
            guardado = self._cache.get(chave_cache)
        if guardado and self._relogio() - guardado[0] < VALIDADE_CACHE:
            return guardado[1]
        resultado = self._consultar(nome)
        with self._trava:
            self._cache[chave_cache] = (self._relogio(), resultado)
        return resultado

    def _consultar(self, nome: str) -> Registros:
        chave, nome_gbif, aproximado = self._especie(nome)
        total, estados = self._contar(chave, "stateProvince")
        reg = Registros(
            nome=nome,
            nome_gbif=nome_gbif,
            aproximado=aproximado,
            total=total,
            link=f"{SITE}?taxon_key={chave}&country=BR&occurrence_status=present",
            consultado_em=date.today().isoformat(),
        )
        if not total:
            return reg

        ufs: Counter[str] = Counter()
        for texto, n in estados.items():
            if uf := normalizar_uf(texto):
                ufs[uf] += n
        reg.por_uf = dict(ufs.most_common())
        reg.sem_uf = total - sum(ufs.values())

        anos = [int(a) for a in self._contar(chave, "year")[1] if a.isdigit()]
        if anos:
            reg.primeiro_ano, reg.ultimo_ano = min(anos), max(anos)

        tipos: Counter[str] = Counter()
        for tipo, n in self._contar(chave, "basisOfRecord")[1].items():
            tipos[TIPOS.get(tipo, "outros")] += n
        reg.por_tipo = dict(tipos.most_common())

        conjuntos = self._contar(chave, "datasetKey")[1]
        reg.total_conjuntos = len(conjuntos)
        for id_, n in list(conjuntos.items())[:CONJUNTOS_CITADOS]:
            titulo = " ".join(str(self._get(f"dataset/{id_}").get("title", id_)).split())
            reg.conjuntos.append({"titulo": titulo[:120], "registros": n, "link": f"https://www.gbif.org/dataset/{id_}"})
        return reg


def _plural(n: int, um: str, varios: str) -> str:
    return f"{n} {um if n == 1 else varios}"


def em_texto(reg: Registros) -> str:
    """Escreve os registros em português. É código, não o modelo: um número copiado por um LLM
    pode sair errado; um número copiado por um f-string, não."""
    nome = reg.nome
    if normalizar(reg.nome_gbif) != normalizar(reg.nome):
        como = "o nome mais parecido no GBIF é" if reg.aproximado else "no GBIF,"
        nome = f"{reg.nome} ({como} {reg.nome_gbif})"
    dia = date.fromisoformat(reg.consultado_em).strftime("%d/%m/%Y")
    fonte = f"Fonte: GBIF.org, consulta em {dia}: {reg.link}"
    if not reg.total:
        return f"{nome} não tem nenhum registro no Brasil no GBIF. Isso não quer dizer que a espécie não exista aqui.\n{fonte}"

    anos = ""
    if reg.primeiro_ano:
        anos = f", de {reg.primeiro_ano} a {reg.ultimo_ano}" if reg.primeiro_ano != reg.ultimo_ano else f", de {reg.primeiro_ano}"
    linhas = [f"{nome} tem {_plural(reg.total, 'registro', 'registros')} no Brasil{anos}."]
    if reg.por_uf:
        linhas.append("Estados: " + ", ".join(f"{UFS[uf]} ({n})" for uf, n in reg.por_uf.items()) + ".")
    if reg.sem_uf:
        linhas.append(f"Sem estado reconhecido: {reg.sem_uf}.")
    if reg.por_tipo:
        linhas.append("Tipo: " + ", ".join(f"{tipo} ({n})" for tipo, n in reg.por_tipo.items()) + ".")
    if reg.conjuntos:
        maiores = "; ".join(f"{c['titulo']} ({c['registros']})" for c in reg.conjuntos)
        linhas.append(f"Quem publicou ({_plural(reg.total_conjuntos, 'conjunto', 'conjuntos')}, os maiores): {maiores}.")
    linhas.append("Registro não é contagem de animais, e o local pode ter erro de quem publicou.")
    linhas.append(fonte)
    return "\n".join(linhas)
