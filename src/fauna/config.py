"""Configurações em um lugar só: caminhos, modelos e fontes."""

from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"
BRUTOS = DADOS / "brutos"
PROCESSADOS = DADOS / "processados"
CHROMA = DADOS / "chroma"

# Modelos do Ollama (troque aqui para testar outros)
MODELO_EMBEDDING = "bge-m3"
MODELO_LLM = "qwen3:8b"

COLECAO = "fauna_br"  # uma coleção só, com os pedaços de todas as fontes


@dataclass(frozen=True)
class Fonte:
    arquivo: str  # nome do PDF em dados/brutos/
    titulo: str  # referência completa
    curta: str  # o que vai na citação: "(Livro Vermelho 2018, Vol. IV, p. 211)"
    grupo: str  # répteis, anfíbios... (metadado, permite filtrar a busca no futuro)


# Para colocar uma fonte nova: acrescente aqui, ponha o PDF em dados/brutos/ e rode
# carregar -> cortar -> indexar. O id vira o prefixo dos pedaços e o nome da pasta dos dados.
FONTES = {
    "lv2018-v4": Fonte(
        arquivo="livro_vermelho_2018_vol4.pdf",
        titulo="Livro Vermelho da Fauna Brasileira Ameaçada de Extinção, Vol. IV – Répteis (ICMBio/MMA, 2018)",
        curta="Livro Vermelho 2018, Vol. IV",
        grupo="répteis",
    ),
    "lv2018-v5": Fonte(
        arquivo="livro_vermelho_2018_vol5.pdf",
        titulo="Livro Vermelho da Fauna Brasileira Ameaçada de Extinção, Vol. V – Anfíbios (ICMBio/MMA, 2018)",
        curta="Livro Vermelho 2018, Vol. V",
        grupo="anfíbios",
    ),
}
FONTE_PADRAO = "lv2018-v4"  # usada quando um trecho não diz de onde veio (ex.: nos testes)


def pasta_da_fonte(fonte_id: str) -> Path:
    """Cada fonte tem a sua pasta: dados/processados/lv2018-v5/paginas.json e pedacos.json."""
    return PROCESSADOS / fonte_id


def paginas_json(fonte_id: str) -> Path:
    return pasta_da_fonte(fonte_id) / "paginas.json"


def pedacos_json(fonte_id: str) -> Path:
    return pasta_da_fonte(fonte_id) / "pedacos.json"
