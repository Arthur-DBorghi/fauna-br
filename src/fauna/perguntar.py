"""Passos 4 e 5 do RAG: buscar os pedaços mais parecidos e pedir ao LLM uma resposta citada.

Uso:
    uv run python -m fauna.perguntar "A jararaca-ilhoa está ameaçada? Por quê?"
    uv run python -m fauna.perguntar --trechos "..."     (mostra a busca, a verificação e a resposta original)
    uv run python -m fauna.perguntar                     (modo conversa; Enter vazio sai)
"""

import argparse

import chromadb
import ollama

from fauna.config import CHROMA, COLECAO, FONTE_CURTA, MODELO_EMBEDDING, MODELO_LLM
from fauna.guardas import RECUSA, nome_fora_dos_trechos
from fauna.verificar import corrigir, relatorio, verificar

K = 3  # quantos pedaços entram no prompt

INSTRUCOES = f"""Você é um assistente sobre a fauna brasileira ameaçada.
Responda em português, usando SOMENTE os trechos fornecidos abaixo.
Regras:
- Dentro dos trechos, uma linha "[p. N]" marca o começo da página N. Cada frase está na página
  da última marca "[p. N]" que aparece ANTES dela.
- Depois de cada afirmação, cite a fonte no formato ({FONTE_CURTA}, p. N), com a página exata
  onde a informação aparece, seguindo as marcas. Nunca cite um intervalo de páginas.
- Se os trechos não trazem a resposta, diga "Não encontrei isso no Livro Vermelho." e não invente.
- Não dê orientação jurídica nem veterinária.
- Seja direto: no máximo dois parágrafos."""


def paginas(meta: dict) -> str:
    ini, fim = meta["pagina_inicio"], meta["pagina_fim"]
    return str(ini) if ini == fim else f"{ini}-{fim}"


def buscar(colecao, pergunta: str, k: int = K) -> list[dict]:
    vetor = ollama.embed(model=MODELO_EMBEDDING, input=[pergunta])["embeddings"][0]
    r = colecao.query(query_embeddings=[vetor], n_results=k)
    return [
        {"id": i, "texto": t, "meta": m, "distancia": d}
        for i, t, m, d in zip(r["ids"][0], r["documents"][0], r["metadatas"][0], r["distances"][0])
    ]


def montar_prompt(pergunta: str, achados: list[dict]) -> str:
    blocos = []
    for n, a in enumerate(achados, start=1):
        especie = a["meta"]["especie"] or "texto geral"
        blocos.append(f"[Trecho {n} | {especie} | p. {paginas(a['meta'])}]\n{a['texto']}")
    return "TRECHOS:\n\n" + "\n\n---\n\n".join(blocos) + f"\n\nPERGUNTA: {pergunta}"


def gerar(pergunta: str, achados: list[dict]) -> str:
    """Resposta inteira de uma vez (sem streaming): é o que o verificador precisa.
    Antes de chamar o modelo, passa pela guarda de identidade (ver guardas.py)."""
    ausente = nome_fora_dos_trechos(pergunta, [a["texto"] for a in achados])
    if ausente:
        return f"{RECUSA[:-1]}: os trechos encontrados não falam de “{ausente}”."
    r = ollama.chat(
        model=MODELO_LLM,
        messages=[
            {"role": "system", "content": INSTRUCOES},
            {"role": "user", "content": montar_prompt(pergunta, achados)},
        ],
        think=False,
        options={"temperature": 0.2, "num_ctx": 8192},
    )
    return r["message"]["content"].strip()


def responder(colecao, pergunta: str, mostrar_trechos: bool) -> None:
    achados = buscar(colecao, pergunta)

    if mostrar_trechos:
        print("\n== O que a busca encontrou (distância menor = mais parecido) ==")
        for a in achados:
            print(f"- {a['id']} | {a['meta']['especie'] or 'texto geral'} | p. {paginas(a['meta'])} | distância {a['distancia']:.3f}")
            print("  " + a["texto"][:200].replace("\n", " ") + "...")
        print()

    resposta = gerar(pergunta, achados)
    frases = verificar(resposta, [a["texto"] for a in achados])
    corrigida = corrigir(resposta, frases)
    print(corrigida)
    if mostrar_trechos:
        print("\n== Verificação das citações ==")
        print(relatorio(frases) or "(nada para verificar)")
        if any(f.situacao not in ("ok", "ignorada") for f in frases):
            print("\n== Resposta original do modelo ==\n" + resposta)
    fontes = "; ".join(f"{a['meta']['especie'] or 'texto geral'} (p. {paginas(a['meta'])})" for a in achados)
    print(f"\n\nTrechos usados: {fontes}\n")


def main() -> None:
    p = argparse.ArgumentParser(description="Pergunte sobre os répteis do Livro Vermelho")
    p.add_argument("pergunta", nargs="?")
    p.add_argument("--trechos", action="store_true", help="mostra os pedaços encontrados pela busca")
    args = p.parse_args()

    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    if args.pergunta:
        responder(colecao, args.pergunta, args.trechos)
        return
    while pergunta := input("Pergunta (Enter para sair): ").strip():
        responder(colecao, pergunta, args.trechos)


if __name__ == "__main__":
    main()
