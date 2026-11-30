"""Roda as perguntas de teste e gera avaliacao/resultados.md para conferir.

Mede três coisas por pergunta:
- BUSCA: a espécie esperada veio entre os trechos?
- CITAÇÃO: a resposta citou pelo menos uma das páginas aceitas (onde o fato está no livro)?
- INVENTADA: a resposta citou alguma página que não aparece nos trechos entregues ao modelo?
  (ou citou intervalo "p. 91-93", que o prompt proíbe)
A fidelidade do conteúdo você julga lendo, no campo "Nota" do relatório.

Uso:
    uv run python avaliacao/rodar.py
"""

import json
import re
import time
from pathlib import Path

import chromadb
import ollama

from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.perguntar import INSTRUCOES, buscar, montar_prompt, paginas

PASTA = Path(__file__).parent
CITACAO = re.compile(r"p\.\s*(\d+)(\s*[-–]\s*\d+)?")
MARCA = re.compile(r"\[p\. ([^\]]+)\]")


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


def checar_citacoes(resposta: str, achados: list[dict], aceitas: list[str]) -> tuple[str, str]:
    citadas = CITACAO.findall(resposta)
    paginas_citadas = {pg for pg, _ in citadas}
    intervalos = [f"{pg}{resto.strip()}" for pg, resto in citadas if resto]
    no_contexto = {pg for a in achados for pg in MARCA.findall(a["texto"])}
    for a in achados:  # pedaços indexados antes das marcas: usa o intervalo dos metadados
        no_contexto |= {a["meta"]["pagina_inicio"], a["meta"]["pagina_fim"]}

    if not aceitas:
        citacao = "— (não há página certa)" if not paginas_citadas else f"citou {sorted(paginas_citadas)} sem precisar"
    elif paginas_citadas & set(aceitas):
        citacao = "✅ página certa"
    else:
        citacao = f"❌ citou {sorted(paginas_citadas) or 'nada'}"

    problemas = sorted(paginas_citadas - no_contexto)
    inventada = []
    if problemas:
        inventada.append(f"fora dos trechos: {problemas}")
    if intervalos:
        inventada.append(f"intervalo: {intervalos}")
    return citacao, "; ".join(inventada) or "ok"


def main() -> None:
    perguntas = [json.loads(l) for l in (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    linhas = [f"# Resultados ({MODELO_LLM} + {MODELO_EMBEDDING}, top-3)\n"]
    n_busca = ok_busca = n_cit = ok_cit = n_inv = 0
    for q in perguntas:
        inicio = time.time()
        achados = buscar(colecao, q["pergunta"])
        resposta = gerar(q["pergunta"], achados)
        segundos = time.time() - inicio

        trazidas = [a["meta"]["especie"] or "texto geral" for a in achados]
        esperadas = [e.strip() for e in q["especie_esperada"].split(";")]
        if all(e[:1].isupper() and " " in e for e in esperadas):
            n_busca += 1
            achou = all(e in trazidas for e in esperadas)
            ok_busca += achou
            busca = "✅" if achou else "❌"
        else:
            busca = "—"

        citacao, inventada = checar_citacoes(resposta, achados, q["paginas_aceitas"])
        if q["paginas_aceitas"]:
            n_cit += 1
            ok_cit += citacao.startswith("✅")
        n_inv += inventada != "ok"

        print(f"[{q['id']:>2}] busca {busca}  citação {citacao:22} inventada: {inventada:22} {segundos:4.1f}s")
        linhas += [
            f"## {q['id']}. {q['pergunta']}",
            f"- **Busca:** {busca} | esperada: {q['especie_esperada']}",
            "- **Trechos:** " + "; ".join(f"{t} (p. {paginas(a['meta'])}, dist. {a['distancia']:.3f})" for t, a in zip(trazidas, achados)),
            f"- **Citação:** {citacao} (aceitas: {', '.join(q['paginas_aceitas']) or '—'}) | inventada: {inventada}",
            f"- **Esperada:** {q['resposta_esperada']}",
            f"- **Resposta:** {resposta}",
            "- **Nota (fiel?):** ",
            "",
        ]

    resumo = (
        f"Busca: {ok_busca}/{n_busca} | Citação na página certa: {ok_cit}/{n_cit} | "
        f"Respostas com citação inventada ou em intervalo: {n_inv}/{len(perguntas)}"
    )
    linhas.insert(1, resumo + "\n")
    (PASTA / "resultados.md").write_text("\n".join(linhas), encoding="utf-8")
    print(f"\n{resumo}\nRelatório: {PASTA / 'resultados.md'}")


if __name__ == "__main__":
    main()
