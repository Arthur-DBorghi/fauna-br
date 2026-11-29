# fauna-br

> Work in progress — study project on RAG (retrieval-augmented generation).

An assistant that answers questions about Brazilian threatened fauna (starting with reptiles), always citing the source. Everything runs locally with [Ollama](https://ollama.com).

**Stage 1 — basic RAG over the reptile volume of the *Livro Vermelho da Fauna Brasileira Ameaçada de Extinção* (ICMBio/MMA, 2018).**

## Pipeline

```
PDF → carregar.py (text per page) → cortar.py (one chunk per species sheet)
    → indexar.py (bge-m3 embeddings → Chroma) → perguntar.py (top-3 search → LLM answer with page citations)
```

## Run

```powershell
uv sync
ollama pull bge-m3
ollama pull qwen3:8b
uv run python -m fauna.carregar dados/brutos/livro_vermelho_2018_vol4.pdf
uv run python -m fauna.cortar
uv run python -m fauna.indexar
uv run python -m fauna.perguntar --trechos "A jararaca-ilhoa está ameaçada?"
```

The source PDF is not stored in this repository. Source: ICMBio/MMA, *Livro Vermelho da Fauna Brasileira Ameaçada de Extinção*, Vol. IV – Répteis, 2018.

Answers are informational only — not legal or veterinary advice.
