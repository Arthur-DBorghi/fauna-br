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
    uv run python avaliacao/rodar.py --repeticoes 3               (roda 3 vezes e mostra média, mínimo e máximo)

Por que repetir: mesmo com temperatura 0 e semente fixa, o Ollama na placa de vídeo nem
sempre dá a mesma resposta para o mesmo prompt (o modelo recém-carregado e o que estava no
cache mudam as contas por um fio, e numa palavra quase empatada isso troca a escolha).
A pergunta 2 saiu de três jeitos diferentes com os mesmos trechos. Uma rodada só é uma
amostra: para comparar configurações, use a média de algumas repetições. A partir da 2ª,
a ordem das perguntas é embaralhada, para o cache variar de verdade.
"""

import argparse
import json
import random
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


def avaliar(q: dict, colecao, args, contexto: int) -> dict:
    """Busca, gera, verifica e mede uma pergunta. Devolve tudo o que o relatório precisa."""
    inicio = time.time()
    achados = buscar(colecao, q["pergunta"], modo=args.busca)
    saida = gerar_completo(q["pergunta"], achados, args.modelo, args.pensar, contexto, args.temperatura)
    resposta = saida["resposta"]
    segundos = time.time() - inicio
    frases = verificar(resposta, com_fonte(achados))
    contagem = {s: sum(f.situacao == s for f in frases) for s in SITUACOES}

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

    detalhes = [
        f"## {q['id']}. {q['pergunta']}",
        f"- **Tipo:** {q['tipo']}",
        f"- **Espécie nos trechos:** {marca(especie)} | esperada: {q['especie_esperada']}",
        "- **Trechos:** " + "; ".join(f"{t} ({origem(a['meta'])}; {como_achou(a)})" for t, a in zip(trazidas, achados)),
        f"- **Trecho certo:** {marca(trecho)} | **Página aceita citada:** {marca(pagina)} (aceitas: {', '.join(q['paginas_aceitas']) or '—'}{' em ' + FONTES[q['fonte']].curta if 'fonte' in q else ''})"
        + (f" | **Recusou:** {marca(recusa)}" if recusa is not None else ""),
        f"- **Esperada:** {q['resposta_esperada']}",
        f"- **Resposta do modelo:** {resposta}" + (" _(recusa da guarda de identidade, sem chamar o modelo)_" if saida["guarda"] else ""),
        f"- **Verificação:**\n```\n{relatorio(frases) or '(nada para verificar)'}\n```",
        f"- **Resposta corrigida:** {corrigir(resposta, frases)}",
        f"- **Tempo:** {segundos:.1f}s | tokens gerados: {saida['tokens']}",
        "- **Nota (fiel?):** ",
    ]
    if saida["pensamento"]:
        detalhes.append(f"<details><summary>Pensamento do modelo</summary>\n\n{saida['pensamento']}\n\n</details>")
    detalhes.append("")
    return {
        "id": q["id"], "tipo": q["tipo"], "especie": especie, "trecho": trecho, "pagina": pagina, "recusa": recusa,
        "contagem": contagem, "segundos": segundos, "tokens": saida["tokens"], "guarda": saida["guarda"],
        "resposta": resposta, "detalhes": detalhes,
    }


def soma(resultados: list[dict], chave: str) -> tuple[int, int]:
    """(acertos, total válido) de uma métrica: "página aceita" = (24, 28)."""
    validos = [r[chave] for r in resultados if r[chave] is not None]
    return sum(validos), len(validos)


def faixa(valores: list[float], total: int | None = None, sufixo: str = "") -> str:
    """"25.3/28 (24–26)": média e, se variou entre as repetições, mínimo e máximo."""
    media = sum(valores) / len(valores)
    de = f"/{total}" if total is not None else ""
    if min(valores) == max(valores):
        return f"{media:.0f}{de}{sufixo}"
    return f"{media:.1f}{de}{sufixo} ({min(valores):.0f}–{max(valores):.0f}{sufixo})"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--so", help="ids das perguntas, ex.: 11-31 ou 1,4,9")
    p.add_argument("--modelo", default=MODELO_LLM, help=f"modelo do Ollama (padrão: {MODELO_LLM})")
    p.add_argument("--pensar", action="store_true", help="liga o modo de raciocínio (think=True)")
    p.add_argument("--contexto", type=int, help="num_ctx (padrão: 8192; 16384 com --pensar)")
    p.add_argument("--temperatura", type=float, default=0.0, help="padrão 0 (a resposta mais provável; ver o aviso sobre repetições acima)")
    p.add_argument("--rotulo", default="", help="nome curto da rodada (vai no nome do relatório e no histórico)")
    p.add_argument("--busca", choices=MODOS, default="hibrida", help="hibrida (padrão), vetor ou palavra")
    p.add_argument("--repeticoes", type=int, default=1, help="quantas vezes rodar o conjunto (padrão 1)")
    args = p.parse_args()
    contexto = args.contexto or (16384 if args.pensar else 8192)
    modo = "pensando" if args.pensar else "direto"
    nome = f"{args.modelo.replace(':', '-')}-{modo}" + (f"-{args.rotulo}" if args.rotulo else "")

    linhas_jsonl = (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines()
    perguntas = filtrar([json.loads(l) for l in linhas_jsonl if l.strip()], args.so)
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    rodadas: list[list[dict]] = []  # uma lista de resultados por repetição, na ordem do arquivo
    for rep in range(1, args.repeticoes + 1):
        ordem = list(perguntas)
        if rep > 1:
            random.Random(rep).shuffle(ordem)  # ordem diferente, mas a mesma em todo PC
        if args.repeticoes > 1:
            print(f"\n== Repetição {rep}/{args.repeticoes} ==")
        por_id = {}
        for q in ordem:
            r = avaliar(q, colecao, args, contexto)
            por_id[q["id"]] = r
            c = r["contagem"]
            problemas = ", ".join(f"{s} {n}" for s, n in c.items() if n and s != "ok") or "nenhum"
            print(
                f"[{q['id']:>2}] {q['tipo']:14} espécie {marca(r['especie'])} trecho {marca(r['trecho'])} "
                f"página {marca(r['pagina'])} recusa {marca(r['recusa'])} | frases ok {c['ok']} | {problemas:30} {r['segundos']:4.1f}s"
            )
        rodadas.append([por_id[q["id"]] for q in perguntas])

    # --- Números por repetição -------------------------------------------------------------
    def numeros(resultados: list[dict]) -> dict:
        total = {s: sum(r["contagem"][s] for r in resultados) for s in SITUACOES}
        com_citacao = total["ok"] + total["pagina_errada"]
        medidos = [r for r in resultados if not r["guarda"]]  # recusa da guarda não chama o modelo
        return {
            "especie": soma(resultados, "especie"), "trecho": soma(resultados, "trecho"),
            "pagina": soma(resultados, "pagina"), "recusa": soma(resultados, "recusa"),
            "frases": total, "precisao": total["ok"] / com_citacao if com_citacao else None,
            "tempo": sum(r["segundos"] for r in medidos) / len(medidos) if medidos else 0,
            "tokens": sum(r["tokens"] for r in medidos) / len(medidos) if medidos else 0,
        }

    por_rep = [numeros(res) for res in rodadas]
    n = len(por_rep)

    def contagem(chave: str) -> str:
        acertos = [x[chave][0] for x in por_rep]
        total = por_rep[0][chave][1]
        return faixa(acertos, total) if total else "—"

    precisoes = [x["precisao"] for x in por_rep if x["precisao"] is not None]
    total_frases = {s: sum(x["frases"][s] for x in por_rep) for s in SITUACOES}
    com_cit = total_frases["ok"] + total_frases["pagina_errada"]
    if n == 1:
        precisao = f"{total_frases['ok']}/{com_cit} ({total_frases['ok'] / com_cit:.0%})" if com_cit else "—"
    else:
        precisao = faixa([p * 100 for p in precisoes], sufixo="%") if precisoes else "—"
    tempo_medio = sum(x["tempo"] for x in por_rep) / n
    tokens_medio = sum(x["tokens"] for x in por_rep) / n

    def col_tipo(chave: str, tipo: str) -> str:
        acertos = [soma([r for r in res if r["tipo"] == tipo], chave) for res in rodadas]
        total = acertos[0][1]
        return faixa([a for a, _ in acertos], total) if total else "—"

    tipos = list(dict.fromkeys(r["tipo"] for r in rodadas[0]))
    resumo = [
        (f"{n} repetições (média, e entre parênteses o mínimo e o máximo quando variou). " if n > 1 else "")
        + f"Espécie nos trechos: {contagem('especie')} | Trecho certo: {contagem('trecho')} | "
        f"Página aceita: {contagem('pagina')} | Recusa: {contagem('recusa')} | Precisão de citação: {precisao}",
        "Frases" + (" (somadas nas repetições)" if n > 1 else "") + ": " + " | ".join(f"{s} {v}" for s, v in total_frases.items()),
        f"Tempo médio por resposta: {tempo_medio:.1f}s | tokens gerados em média: {tokens_medio:.0f}",
        "",
        "| Tipo | Perguntas | Espécie | Trecho certo | Página aceita | Recusa |",
        "|---|---|---|---|---|---|",
    ]
    for tipo in tipos:
        qtd = sum(1 for r in rodadas[0] if r["tipo"] == tipo)
        resumo.append(f"| {tipo} | {qtd} | {col_tipo('especie', tipo)} | {col_tipo('trecho', tipo)} | {col_tipo('pagina', tipo)} | {col_tipo('recusa', tipo)} |")

    if n > 1:
        resumo += ["", "| Repetição | Trecho certo | Página aceita | Precisão de citação | ok | página errada |", "|---|---|---|---|---|---|"]
        for i, x in enumerate(por_rep, start=1):
            prec = f"{x['precisao']:.0%}" if x["precisao"] is not None else "—"
            resumo.append(f"| {i} | {x['trecho'][0]}/{x['trecho'][1]} | {x['pagina'][0]}/{x['pagina'][1]} | {prec} | {x['frases']['ok']} | {x['frases']['pagina_errada']} |")
        # Perguntas instáveis: mudou a página aceita ou a contagem de frases certas/erradas
        instaveis = []
        for i, q in enumerate(perguntas):
            versoes = [res[i] for res in rodadas]
            assinaturas = {(v["pagina"], v["contagem"]["ok"], v["contagem"]["pagina_errada"]) for v in versoes}
            respostas = list(dict.fromkeys(v["resposta"] for v in versoes))
            if len(assinaturas) > 1 or len(respostas) > 1:
                instaveis.append((q, versoes, respostas))
        resumo += ["", f"Perguntas cuja resposta mudou entre as repetições: {len(instaveis)} de {len(perguntas)}", ""]
        for q, versoes, respostas in instaveis:
            marcas = " ".join(f"{marca(v['pagina'])}{v['contagem']['ok']}/{v['contagem']['pagina_errada']}" for v in versoes)
            resumo.append(f"- [{q['id']}] página aceita e frases ok/erradas por repetição: {marcas} | {len(respostas)} respostas diferentes")

    linhas = [f"# Resultados ({args.modelo}, {modo}, temperatura {args.temperatura}, contexto {contexto} + {MODELO_EMBEDDING}, busca {args.busca}, top-3)\n"]
    linhas += resumo + [""]
    if n > 1:
        linhas.append("Abaixo, o detalhe da 1ª repetição (ordem do arquivo).\n")
    for r in rodadas[0]:
        linhas += r["detalhes"]
    arquivo = PASTA / f"resultados-{nome}.md"
    arquivo.write_text("\n".join(linhas), encoding="utf-8")

    # Uma linha por rodada no histórico, para comparar configurações depois
    registro = {
        "quando": datetime.now().isoformat(timespec="minutes"),
        "modelo": args.modelo,
        "modo": modo,
        "rotulo": args.rotulo,
        "busca": args.busca,
        "repeticoes": n,
        "contexto": contexto,
        "temperatura": args.temperatura,
        "perguntas": len(perguntas),
        "especie": contagem("especie"),
        "trecho": contagem("trecho"),
        "pagina": contagem("pagina"),
        "recusa": contagem("recusa"),
        "precisao": precisao,
        "frases": total_frases,
        "tempo_medio_s": round(tempo_medio, 1),
        "tokens_medio": round(tokens_medio),
        "por_tipo": {tipo: {k: col_tipo(k, tipo) for k in ("trecho", "pagina", "recusa")} for tipo in tipos},
    }
    with open(PASTA / "historico.jsonl", "a", encoding="utf-8") as h:
        h.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print("\n" + "\n".join(resumo) + f"\n\nRelatório: {arquivo}\nHistórico: {PASTA / 'historico.jsonl'}")


if __name__ == "__main__":
    main()
