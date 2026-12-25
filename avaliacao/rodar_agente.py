"""Mede se o agente escolhe a ferramenta certa (critério de pronto da etapa 4).

A qualidade do texto e das citações já é medida pelo rodar.py. Aqui a pergunta é outra:
- FERRAMENTAS: as que deram resultado são exatamente as esperadas? Chamada recusada ou repetida
  não conta, porque o código barrou. A busca garantida (o modelo não pediu nada) também não conta:
  a resposta sai certa, mas quem acertou foi a rede de segurança, não o modelo.
- ESPÉCIE: o GBIF foi consultado para as espécies certas?

Uso (com o Ollama aberto, o índice pronto e internet):
    uv run python avaliacao/rodar_agente.py
    uv run python avaliacao/rodar_agente.py --so 13-15 --repeticoes 3
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import chromadb
from rodar import filtrar, marca

from fauna.agente import Agente, Resposta
from fauna.config import CHROMA, COLECAO, MODELO_LLM

PASTA = Path(__file__).parent
SEM_EFEITO = ("recusado", "repetida", "ferramenta desconhecida", "limite")


def usadas(resposta: Resposta) -> set[str]:
    return {p.acao for p in resposta.passos if p.acao in ("buscar_no_livro", "registros_no_gbif") and not p.resultado.startswith(SEM_EFEITO)}


def avaliar(q: dict, resposta: Resposta) -> dict:
    fora_do_ar = any(p.resultado.startswith("GBIF indisponível") for p in resposta.passos)
    return {
        "ferramentas": usadas(resposta) == set(q["ferramentas"]),
        # Não se aplica sem espécie esperada (consultar à toa já conta em "ferramentas") nem com o
        # GBIF fora do ar (a culpa não é do modelo)
        "especie": {r.nome for r in resposta.registros} == set(q["gbif"]) if q["gbif"] and not fora_do_ar else None,
        "fora_do_ar": fora_do_ar,
        "recusas": sum(p.resultado.startswith("recusado") for p in resposta.passos),
        "garantida": any(p.acao == "busca_garantida" for p in resposta.passos),
        "segundos": sum(p.segundos for p in resposta.passos),
    }


def fracao(medidas: list[dict], chave: str) -> str:
    validas = [m[chave] for m in medidas if m[chave] is not None]
    return f"{sum(validas)}/{len(validas)}" if validas else "—"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--so", help="ids das perguntas, ex.: 13-15 ou 1,4")
    p.add_argument("--modelo", default=MODELO_LLM)
    p.add_argument("--repeticoes", type=int, default=1, help="o modelo varia de uma rodada para outra (ver rodar.py)")
    args = p.parse_args()

    linhas = (PASTA / "perguntas-agente.jsonl").read_text(encoding="utf-8").splitlines()
    perguntas = filtrar([json.loads(linha) for linha in linhas if linha.strip()], args.so)
    agente = Agente(chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO), modelo=args.modelo)

    por_tipo: dict[str, list[dict]] = defaultdict(list)
    detalhes = []
    for rep in range(1, args.repeticoes + 1):
        for q in perguntas:
            resposta = agente.perguntar(q["pergunta"])
            m = avaliar(q, resposta)
            por_tipo[q["tipo"]].append(m)
            print(f"[{q['id']:>2}] {q['tipo']:14} ferramentas {marca(m['ferramentas'])} espécie {marca(m['especie'])} recusas {m['recusas']} {m['segundos']:5.1f}s")
            detalhes += [f"## {q['id']}. {q['pergunta']} (repetição {rep})", ""]
            detalhes += [f"- Ferramentas {marca(m['ferramentas'])} (esperadas: {', '.join(q['ferramentas'])}) | Espécie no GBIF {marca(m['especie'])}"]
            detalhes += [f"- {s.acao} [{s.entrada}] → {s.resultado} ({s.segundos:.1f}s)" for s in resposta.passos]
            detalhes += ["", resposta.texto(), ""]

    todas = [m for ms in por_tipo.values() for m in ms]
    resumo = ["| Tipo | Ferramentas certas | Espécie certa no GBIF | Pedidos recusados | Busca garantida | Tempo médio |", "|---|---|---|---|---|---|"]
    for tipo, ms in [*por_tipo.items(), ("**total**", todas)]:
        tempo = sum(m["segundos"] for m in ms) / len(ms)
        resumo.append(f"| {tipo} | {fracao(ms, 'ferramentas')} | {fracao(ms, 'especie')} | {sum(m['recusas'] for m in ms)} | {sum(m['garantida'] for m in ms)} | {tempo:.1f}s |")

    if sem_gbif := sum(m["fora_do_ar"] for m in todas):
        resumo += ["", f"Atenção: o GBIF não respondeu em {sem_gbif} pergunta(s), que ficaram fora da coluna da espécie."]

    arquivo = PASTA / f"resultados-agente-{args.modelo.replace(':', '-')}.md"
    titulo = f"# Escolha de ferramentas ({args.modelo}, {len(perguntas)} perguntas, {args.repeticoes} repetição(ões))"
    arquivo.write_text("\n".join([titulo, "", *resumo, "", *detalhes]), encoding="utf-8")
    print("\n" + "\n".join(resumo) + f"\n\nRelatório: {arquivo}")


if __name__ == "__main__":
    main()
