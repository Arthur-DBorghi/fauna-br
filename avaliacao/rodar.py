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

Cada rodada gera avaliacao/resultados-<modelo>-<modo>.md e acrescenta uma linha em
avaliacao/historico.jsonl (para comparar configurações com avaliacao/comparar.py).

Uso:
    uv run python avaliacao/rodar.py
    uv run python avaliacao/rodar.py --pensar                     (modo de raciocínio)
    uv run python avaliacao/rodar.py --modelo qwen3:14b [--pensar]
    uv run python avaliacao/rodar.py --so 11-31                   (só algumas perguntas)
    uv run python avaliacao/rodar.py --temperatura 0.2            (como no uso normal; padrão é 0)
    uv run python avaliacao/rodar.py --rotulo com-anfibios        (dá nome à rodada: antes/depois de uma mudança)
    uv run python avaliacao/rodar.py --busca vetor                (só significado; padrão: híbrida)
"""

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path

import chromadb

from fauna.config import CHROMA, COLECAO, FONTE_PADRAO, FONTES, MODELO_EMBEDDING, MODELO_LLM
from fauna.busca import MODOS
from fauna.perguntar import buscar, com_fonte, como_achou, gerar_completo, origem
from fauna.verificar import corrigir, normalizar, relatorio, verificar, volume_da_fonte

PASTA = Path(__file__).parent
SITUACOES = ["ok", "pagina_errada", "intervalo", "sem_citacao", "sem_suporte"]
MARCA_DE_CONTEUDO = re.compile(r"\[p\. ([^\]]+)\]\n(?!.*continuação da ficha)")


def marca(valor: bool | None) -> str:
    return "—" if valor is None else ("✅" if valor else "❌")


def taxa(lista: list[bool | None]) -> str:
    validos = [v for v in lista if v is not None]
    return f"{sum(validos)}/{len(validos)}" if validos else "—"


def paginas_aceitas(q: dict) -> set[tuple[str, str]]:
    """Páginas onde o fato está, como (fonte, página). Cada página é da fonte da pergunta
    (campo "fonte"; padrão: répteis), ou diz a sua: "lv2018-v4:211" (perguntas que juntam dois volumes).
    Sem isso, a p. 74 do Vol. IV valeria para uma pergunta sobre a p. 74 do Vol. V."""
    fonte_q = q.get("fonte", FONTE_PADRAO)
    return {tuple(pg.split(":", 1)) if ":" in pg else (fonte_q, pg) for pg in q["paginas_aceitas"]}


def cita(volume: str | None, pagina: str, aceita: tuple[str, str]) -> bool:
    fonte, pg = aceita
    return pagina == pg and volume in (None, volume_da_fonte(FONTES[fonte].curta))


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
    p.add_argument("--modelo", default=MODELO_LLM, help=f"modelo do Ollama (padrão: {MODELO_LLM})")
    p.add_argument("--pensar", action="store_true", help="liga o modo de raciocínio (think=True)")
    p.add_argument("--contexto", type=int, help="num_ctx (padrão: 8192; 16384 com --pensar)")
    p.add_argument(
        "--temperatura", type=float, default=0.0,
        help="padrão 0: o modelo responde sempre do mesmo jeito, então a diferença entre rodadas vem da configuração, não da sorte",
    )
    p.add_argument("--rotulo", default="", help="nome curto da rodada (vai no nome do relatório e no histórico)")
    p.add_argument("--busca", choices=MODOS, default="hibrida", help="hibrida (padrão), vetor ou palavra")
    args = p.parse_args()
    contexto = args.contexto or (16384 if args.pensar else 8192)
    modo = "pensando" if args.pensar else "direto"
    nome = f"{args.modelo.replace(':', '-')}-{modo}" + (f"-{args.rotulo}" if args.rotulo else "")

    linhas_jsonl = (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines()
    perguntas = filtrar([json.loads(l) for l in linhas_jsonl if l.strip()], args.so)
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    linhas = [f"# Resultados ({args.modelo}, {modo}, temperatura {args.temperatura}, contexto {contexto} + {MODELO_EMBEDDING}, busca {args.busca}, top-3)\n"]
    tempos, tokens = [], []
    resultados = []  # um dict por pergunta, para os totais e a tabela por tipo
    total = {s: 0 for s in SITUACOES}
    for q in perguntas:
        inicio = time.time()
        achados = buscar(colecao, q["pergunta"], modo=args.busca)
        saida = gerar_completo(q["pergunta"], achados, args.modelo, args.pensar, contexto, args.temperatura)
        resposta = saida["resposta"]
        segundos = time.time() - inicio
        if not saida["guarda"]:  # recusa da guarda não chama o modelo: não entra na média
            tempos.append(segundos)
            tokens.append(saida["tokens"])
        frases = verificar(resposta, com_fonte(achados))
        contagem = {s: sum(f.situacao == s for f in frases) for s in SITUACOES}
        for s in SITUACOES:
            total[s] += contagem[s]

        trazidas = [a["meta"]["especie"] or "texto geral" for a in achados]
        esperadas = [e.strip() for e in q["especie_esperada"].split(";")]
        tem_especie = all(e[:1].isupper() and " " in e for e in esperadas)
        especie = all(e in trazidas for e in esperadas) if tem_especie else None

        aceitas = paginas_aceitas(q)  # {("lv2018-v5", "74"), ...}
        # Marca seguida do cabeçalho "continuação da ficha" não conta: o cabeçalho leva a página
        # onde a ficha começa, mas o conteúdo daquela página não veio no trecho.
        nos_trechos = {(a["meta"].get("fonte"), pg) for a in achados for pg in MARCA_DE_CONTEUDO.findall(a["texto"])}
        trecho = bool(aceitas & nos_trechos) if aceitas else None
        # Citação sem volume conta para qualquer volume (o verificador também aceita)
        pagina = any(cita(vol, pg, aceita) for f in frases for vol, pg in f.citadas_vol for aceita in aceitas) if aceitas else None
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
            "- **Trechos:** " + "; ".join(f"{t} ({origem(a['meta'])}; {como_achou(a)})" for t, a in zip(trazidas, achados)),
            f"- **Trecho certo:** {marca(trecho)} | **Página aceita citada:** {marca(pagina)} (aceitas: {', '.join(q['paginas_aceitas']) or '—'}{' em ' + FONTES[q['fonte']].curta if 'fonte' in q else ''})"
            + (f" | **Recusou:** {marca(recusa)}" if recusa is not None else ""),
            f"- **Esperada:** {q['resposta_esperada']}",
            f"- **Resposta do modelo:** {resposta}"
            + (" _(recusa da guarda de identidade, sem chamar o modelo)_" if saida["guarda"] else ""),
            f"- **Verificação:**\n```\n{relatorio(frases) or '(nada para verificar)'}\n```",
            f"- **Resposta corrigida:** {corrigir(resposta, frases)}",
            f"- **Tempo:** {segundos:.1f}s | tokens gerados: {saida['tokens']}",
            "- **Nota (fiel?):** ",
        ]
        if saida["pensamento"]:
            linhas.append(f"<details><summary>Pensamento do modelo</summary>\n\n{saida['pensamento']}\n\n</details>")
        linhas.append("")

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

    tempo_medio = sum(tempos) / len(tempos) if tempos else 0
    tokens_medio = sum(tokens) / len(tokens) if tokens else 0
    resumo.insert(2, f"Tempo médio por resposta: {tempo_medio:.1f}s | tokens gerados em média: {tokens_medio:.0f}")

    linhas[1:1] = resumo + [""]
    arquivo = PASTA / f"resultados-{nome}.md"
    arquivo.write_text("\n".join(linhas), encoding="utf-8")

    # Uma linha por rodada no histórico, para comparar configurações depois
    registro = {
        "quando": datetime.now().isoformat(timespec="minutes"),
        "modelo": args.modelo,
        "modo": modo,
        "rotulo": args.rotulo,
        "busca": args.busca,
        "contexto": contexto,
        "temperatura": args.temperatura,
        "perguntas": len(resultados),
        "especie": col("especie", resultados),
        "trecho": col("trecho", resultados),
        "pagina": col("pagina", resultados),
        "recusa": col("recusa", resultados),
        "precisao": precisao,
        "frases": total,
        "tempo_medio_s": round(tempo_medio, 1),
        "tokens_medio": round(tokens_medio),
        "por_tipo": {
            tipo: {k: col(k, [r for r in resultados if r["tipo"] == tipo]) for k in ("trecho", "pagina", "recusa")}
            for tipo in dict.fromkeys(r["tipo"] for r in resultados)
        },
    }
    with open(PASTA / "historico.jsonl", "a", encoding="utf-8") as h:
        h.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print("\n" + "\n".join(resumo) + f"\n\nRelatório: {arquivo}\nHistórico: {PASTA / 'historico.jsonl'}")


if __name__ == "__main__":
    main()
