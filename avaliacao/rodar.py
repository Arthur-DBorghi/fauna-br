"""Roda as perguntas de teste e gera avaliacao/resultados.md para conferir.

Por pergunta:
- ESPÉCIE: a espécie esperada veio entre os trechos? (busca, medida grossa)
- TRECHO CERTO: alguma página onde o fato está no livro veio dentro dos trechos? (busca, medida fina)
- PÁGINA ACEITA: a resposta citou pelo menos uma dessas páginas?
- RECUSA: nas perguntas fora do escopo, a resposta foi "Não encontrei"?
- VERIFICADOR (frase por frase, ver src/fauna/verificar.py):
    ok | pagina_errada | intervalo | sem_citacao | sem_suporte
  A "precisão de citação" é ok ÷ (ok + pagina_errada).
No fim, uma tabela por tipo de pergunta (direta, sem_nome, numero, comparacao...).
A fidelidade do conteúdo você julga lendo, no campo "Nota" do relatório.

Uso:
    uv run python avaliacao/rodar.py
    uv run python avaliacao/rodar.py --so 11-31     (só algumas perguntas)
"""

import argparse
import json
import re
import time
from pathlib import Path

import chromadb

from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.perguntar import buscar, gerar, paginas
from fauna.verificar import corrigir, normalizar, relatorio, verificar

PASTA = Path(__file__).parent
SITUACOES = ["ok", "pagina_errada", "intervalo", "sem_citacao", "sem_suporte"]
MARCA_DE_CONTEUDO = re.compile(r"\[p\. ([^\]]+)\]\n(?!.*continuação da ficha)")


def marca(valor: bool | None) -> str:
    return "—" if valor is None else ("✅" if valor else "❌")


def taxa(lista: list[bool | None]) -> str:
    validos = [v for v in lista if v is not None]
    return f"{sum(validos)}/{len(validos)}" if validos else "—"


def filtrar(perguntas: list[dict], so: str | None) -> list[dict]:
    if not so:
        return perguntas
    ids = set()
    for parte in so.split(","):
        ini, _, fim = parte.partition("-")
        ids |= set(range(int(ini), int(fim or ini) + 1))
    return [q for q in perguntas if q["id"] in ids]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--so", help="ids das perguntas, ex.: 11-31 ou 1,4,9")
    args = p.parse_args()

    linhas_jsonl = (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines()
    perguntas = filtrar([json.loads(l) for l in linhas_jsonl if l.strip()], args.so)
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    linhas = [f"# Resultados ({MODELO_LLM} + {MODELO_EMBEDDING}, top-3)\n"]
    resultados = []  # um dict por pergunta, para os totais e a tabela por tipo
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
        tem_especie = all(e[:1].isupper() and " " in e for e in esperadas)
        especie = all(e in trazidas for e in esperadas) if tem_especie else None

        aceitas = set(q["paginas_aceitas"])
        # Marca seguida do cabeçalho "continuação da ficha" não conta: o cabeçalho leva a página
        # onde a ficha começa, mas o conteúdo daquela página não veio no trecho.
        nos_trechos = {pg for a in achados for pg in MARCA_DE_CONTEUDO.findall(a["texto"])}
        trecho = bool(aceitas & nos_trechos) if aceitas else None
        citadas = {pg for f in frases for pg in f.citadas}
        pagina = bool(aceitas & citadas) if aceitas else None
        recusa = normalizar(resposta).startswith("nao encontrei") if q["tipo"] == "fora_do_escopo" else None

        r = {"tipo": q["tipo"], "especie": especie, "trecho": trecho, "pagina": pagina, "recusa": recusa}
        resultados.append(r)

        problemas = ", ".join(f"{s} {n}" for s, n in contagem.items() if n and s != "ok") or "nenhum"
        print(
            f"[{q['id']:>2}] {q['tipo']:14} espécie {marca(especie)} trecho {marca(trecho)} "
            f"página {marca(pagina)} recusa {marca(recusa)} | frases ok {contagem['ok']} | {problemas:30} {segundos:4.1f}s"
        )
        linhas += [
            f"## {q['id']}. {q['pergunta']}",
            f"- **Tipo:** {q['tipo']}",
            f"- **Espécie nos trechos:** {marca(especie)} | esperada: {q['especie_esperada']}",
            "- **Trechos:** " + "; ".join(f"{t} (p. {paginas(a['meta'])}, dist. {a['distancia']:.3f})" for t, a in zip(trazidas, achados)),
            f"- **Trecho certo:** {marca(trecho)} | **Página aceita citada:** {marca(pagina)} (aceitas: {', '.join(q['paginas_aceitas']) or '—'})"
            + (f" | **Recusou:** {marca(recusa)}" if recusa is not None else ""),
            f"- **Esperada:** {q['resposta_esperada']}",
            f"- **Resposta do modelo:** {resposta}",
            f"- **Verificação:**\n```\n{relatorio(frases) or '(nada para verificar)'}\n```",
            f"- **Resposta corrigida:** {corrigir(resposta, frases)}",
            "- **Nota (fiel?):** ",
            "",
        ]

    def col(chave: str, lista: list[dict]) -> str:
        return taxa([r[chave] for r in lista])

    com_citacao = total["ok"] + total["pagina_errada"]
    precisao = f"{total['ok']}/{com_citacao} ({total['ok'] / com_citacao:.0%})" if com_citacao else "—"
    resumo = [
        f"Espécie nos trechos: {col('especie', resultados)} | Trecho certo: {col('trecho', resultados)} | "
        f"Página aceita: {col('pagina', resultados)} | Recusa: {col('recusa', resultados)} | Precisão de citação: {precisao}",
        "Frases: " + " | ".join(f"{s} {n}" for s, n in total.items()),
        "",
        "| Tipo | Perguntas | Espécie | Trecho certo | Página aceita | Recusa |",
        "|---|---|---|---|---|---|",
    ]
    for tipo in dict.fromkeys(r["tipo"] for r in resultados):
        grupo = [r for r in resultados if r["tipo"] == tipo]
        resumo.append(f"| {tipo} | {len(grupo)} | {col('especie', grupo)} | {col('trecho', grupo)} | {col('pagina', grupo)} | {col('recusa', grupo)} |")

    linhas[1:1] = resumo + [""]
    (PASTA / "resultados.md").write_text("\n".join(linhas), encoding="utf-8")
    print("\n" + "\n".join(resumo) + f"\n\nRelatório: {PASTA / 'resultados.md'}")


if __name__ == "__main__":
    main()
