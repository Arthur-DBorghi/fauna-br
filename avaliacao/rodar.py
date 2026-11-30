"""Roda as perguntas de teste e gera avaliacao/resultados.md para conferir.

Para cada pergunta mostra: o que a busca trouxe, se a espécie esperada veio entre os trechos
(acerto da BUSCA) e a resposta do modelo ao lado da esperada (para você julgar a GERAÇÃO).

Uso:
    uv run python avaliacao/rodar.py
"""

import json
import time
from pathlib import Path

import chromadb
import ollama

from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.perguntar import INSTRUCOES, buscar, montar_prompt, paginas

PASTA = Path(__file__).parent


def gerar(pergunta: str, achados: list[dict]) -> str:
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


def main() -> None:
    perguntas = [json.loads(l) for l in (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    linhas = [f"# Resultados ({MODELO_LLM} + {MODELO_EMBEDDING}, top-3)\n"]
    acertos, com_especie = 0, 0
    for q in perguntas:
        inicio = time.time()
        achados = buscar(colecao, q["pergunta"])
        resposta = gerar(q["pergunta"], achados)
        segundos = time.time() - inicio

        trazidas = [a["meta"]["especie"] or "texto geral" for a in achados]
        esperadas = [e.strip() for e in q["especie_esperada"].split(";")]
        # Só dá para medir a busca quando há espécie esperada com nome científico
        mediu = all(e[:1].isupper() and " " in e for e in esperadas)
        if mediu:
            com_especie += 1
            achou = all(e in trazidas for e in esperadas)
            acertos += achou
            busca = "✅ achou" if achou else "❌ não achou"
        else:
            busca = "— (sem espécie esperada)"

        print(f"[{q['id']:>2}] busca {busca:28} {segundos:4.1f}s  {q['pergunta'][:60]}")
        linhas += [
            f"## {q['id']}. {q['pergunta']}",
            f"- **Busca:** {busca} | esperada: {q['especie_esperada']} (p. {q['pagina_esperada']})",
            "- **Trechos:** " + "; ".join(f"{t} (p. {paginas(a['meta'])}, dist. {a['distancia']:.3f})" for t, a in zip(trazidas, achados)),
            f"- **Esperada:** {q['resposta_esperada']}",
            f"- **Resposta:** {resposta}",
            "- **Nota (fiel? citou certo?):** ",
            "",
        ]

    resumo = f"Busca: {acertos}/{com_especie} perguntas com a espécie esperada entre os 3 trechos."
    linhas.insert(1, resumo + "\n")
    (PASTA / "resultados.md").write_text("\n".join(linhas), encoding="utf-8")
    print(f"\n{resumo}\nRelatório: {PASTA / 'resultados.md'}")


if __name__ == "__main__":
    main()
