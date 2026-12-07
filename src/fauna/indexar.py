"""Passo 3 do RAG: transformar cada pedaço em vetor (embedding) e guardar no Chroma.

Embedding = uma lista de ~1000 números que representa o SIGNIFICADO do texto.
Textos parecidos viram vetores próximos. É isso que permite achar a ficha certa
mesmo quando a pergunta usa palavras diferentes das do livro.

Junta os pedaços de TODAS as fontes numa coleção só: a busca escolhe entre répteis e
anfíbios pelo significado, e o metadado "fonte" diz de qual livro veio cada pedaço.

Uso:
    uv run python -m fauna.indexar
"""

import json
import time

import chromadb
import ollama

from fauna.config import CHROMA, COLECAO, FONTES, MODELO_EMBEDDING, pedacos_json
from fauna.cortar import MARCA_PAGINA

LOTE = 16  # quantos pedaços mandar ao Ollama de uma vez
CAMPOS = ("especie", "nome_comum", "categoria", "ordem", "familia", "autores", "pagina_inicio", "pagina_fim", "tipo", "fonte", "fonte_curta", "grupo")


def embed(textos: list[str]) -> list[list[float]]:
    # As marcas "[p. 92]" servem para o LLM citar, mas não dizem nada sobre o assunto:
    # saem do texto que vira vetor. O Chroma guarda o texto com as marcas.
    limpos = [MARCA_PAGINA.sub("", t) for t in textos]
    return ollama.embed(model=MODELO_EMBEDDING, input=limpos)["embeddings"]


def main() -> None:
    pedacos = []
    for fonte_id in FONTES:
        arquivo = pedacos_json(fonte_id)
        if not arquivo.exists():
            print(f"[{fonte_id}] {arquivo} não existe; fonte fica de fora (rode carregar e cortar).")
            continue
        da_fonte = json.loads(arquivo.read_text(encoding="utf-8"))
        print(f"[{fonte_id}] {len(da_fonte)} pedaços")
        pedacos += da_fonte

    cliente = chromadb.PersistentClient(path=str(CHROMA))
    # Recria do zero a cada execução (simples e sem duplicados)
    if COLECAO in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECAO)
    # "cosine": mede o ângulo entre os vetores, o padrão para comparar significado
    colecao = cliente.create_collection(COLECAO, metadata={"hnsw:space": "cosine"})

    inicio = time.time()
    for i in range(0, len(pedacos), LOTE):
        lote = pedacos[i : i + LOTE]
        colecao.add(
            ids=[pd["id"] for pd in lote],
            documents=[pd["texto"] for pd in lote],
            embeddings=embed([pd["texto"] for pd in lote]),
            metadatas=[
                {k: pd.get(k, "") for k in CAMPOS}
                for pd in lote
            ],
        )
        print(f"\r{min(i + LOTE, len(pedacos))}/{len(pedacos)} pedaços", end="", flush=True)

    dim = len(colecao.get(limit=1, include=["embeddings"])["embeddings"][0])
    print(f"\nPronto em {time.time() - inicio:.0f}s. Coleção '{COLECAO}' com {colecao.count()} vetores de {dim} dimensões em {CHROMA}")


if __name__ == "__main__":
    main()
