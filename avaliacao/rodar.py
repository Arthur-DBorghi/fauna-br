"""Roda as perguntas de teste e gera avaliacao/resultados.md para conferir.

Mede por pergunta:
- BUSCA: a espécie esperada veio entre os trechos?
- PÁGINA ACEITA: a resposta citou pelo menos uma página onde o fato está no livro (gabarito)?
- VERIFICADOR (frase por frase, ver src/fauna/verificar.py):
    ok | pagina_errada | intervalo | sem_citacao | sem_suporte
  A "precisão de citação" é ok ÷ (frases com citação de página única).
A fidelidade do conteúdo você julga lendo, no campo "Nota" do relatório.

Uso:
    uv run python avaliacao/rodar.py
"""

import json
import time
from pathlib import Path

import chromadb

from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.perguntar import buscar, gerar, paginas
from fauna.verificar import corrigir, relatorio, verificar

PASTA = Path(__file__).parent
SITUACOES = ["ok", "pagina_errada", "intervalo", "sem_citacao", "sem_suporte"]


def main() -> None:
    perguntas = [json.loads(l) for l in (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    linhas = [f"# Resultados ({MODELO_LLM} + {MODELO_EMBEDDING}, top-3)\n"]
    n_busca = ok_busca = n_aceita = ok_aceita = 0
    total = {s: 0 for s in SITUACOES}
    for q in perguntas:
        inicio = time.time()
        achados = buscar(colecao, q["pergunta"])
        resposta = gerar(q["pergunta"], achados)
        segundos = time.time() - inicio
        frases = verificar(resposta, [a["texto"] for a in achados])
        contagem = {s: sum(f.situacao == s for f in frases) for s in SITUACOES}
        for s in SITUACOES:
            total[s] += contagem[s]

        trazidas = [a["meta"]["especie"] or "texto geral" for a in achados]
        esperadas = [e.strip() for e in q["especie_esperada"].split(";")]
        if all(e[:1].isupper() and " " in e for e in esperadas):
            n_busca += 1
            achou = all(e in trazidas for e in esperadas)
            ok_busca += achou
            busca = "✅" if achou else "❌"
        else:
            busca = "—"

        citadas = {pg for f in frases for pg in f.citadas}
        if q["paginas_aceitas"]:
            n_aceita += 1
            certa = bool(citadas & set(q["paginas_aceitas"]))
            ok_aceita += certa
            aceita = "✅" if certa else "❌"
        else:
            aceita = "—"

        problemas = ", ".join(f"{s} {n}" for s, n in contagem.items() if n and s != "ok") or "nenhum"
        print(f"[{q['id']:>2}] busca {busca}  página aceita {aceita}  frases ok {contagem['ok']}  problemas: {problemas:32} {segundos:4.1f}s")
        linhas += [
            f"## {q['id']}. {q['pergunta']}",
            f"- **Busca:** {busca} | esperada: {q['especie_esperada']}",
            "- **Trechos:** " + "; ".join(f"{t} (p. {paginas(a['meta'])}, dist. {a['distancia']:.3f})" for t, a in zip(trazidas, achados)),
            f"- **Página aceita:** {aceita} (aceitas: {', '.join(q['paginas_aceitas']) or '—'})",
            f"- **Esperada:** {q['resposta_esperada']}",
            f"- **Resposta do modelo:** {resposta}",
            f"- **Verificação:**\n```\n{relatorio(frases) or '(nada para verificar)'}\n```",
            f"- **Resposta corrigida:** {corrigir(resposta, frases)}",
            "- **Nota (fiel?):** ",
            "",
        ]

    com_citacao = total["ok"] + total["pagina_errada"]
    precisao = f"{total['ok']}/{com_citacao} ({total['ok'] / com_citacao:.0%})" if com_citacao else "—"
    resumo = (
        f"Busca: {ok_busca}/{n_busca} | Página aceita: {ok_aceita}/{n_aceita} | Precisão de citação: {precisao}\n"
        f"Frases: " + " | ".join(f"{s} {n}" for s, n in total.items())
    )
    linhas.insert(1, resumo + "\n")
    (PASTA / "resultados.md").write_text("\n".join(linhas), encoding="utf-8")
    print(f"\n{resumo}\nRelatório: {PASTA / 'resultados.md'}")


if __name__ == "__main__":
    main()
