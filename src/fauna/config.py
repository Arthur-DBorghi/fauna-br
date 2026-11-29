"""Configurações em um lugar só: caminhos, modelos e fonte."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"
BRUTOS = DADOS / "brutos"
PROCESSADOS = DADOS / "processados"
CHROMA = DADOS / "chroma"

PAGINAS_JSON = PROCESSADOS / "paginas.json"
PEDACOS_JSON = PROCESSADOS / "pedacos.json"

# Modelos do Ollama (troque aqui para testar outros)
MODELO_EMBEDDING = "bge-m3"
MODELO_LLM = "qwen3:8b"

COLECAO = "livro_vermelho_repteis"
FONTE = "Livro Vermelho da Fauna Brasileira Ameaçada de Extinção, Vol. IV – Répteis (ICMBio/MMA, 2018)"
FONTE_CURTA = "Livro Vermelho 2018, Vol. IV"
