"""Compara as rodadas guardadas em avaliacao/historico.jsonl (a mais recente de cada configuração).

Com --repeticoes, os números são médias e aparecem como "25.3 (24–26)/28": média, mínimo e máximo.

Uso:
    uv run python avaliacao/comparar.py
"""

import json
from pathlib import Path

PASTA = Path(__file__).parent


def main() -> None:
    arquivo = PASTA / "historico.jsonl"
    if not arquivo.exists():
        print("Ainda não há histórico: rode avaliacao/rodar.py primeiro.")
        return
    ultimas: dict[tuple, dict] = {}
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            r = json.loads(linha)
            ultimas[(r["modelo"], r["modo"], r.get("busca", "vetor"), r.get("rotulo", ""), r.get("temperatura"), r["perguntas"], r.get("repeticoes", 1))] = r  # a última de cada configuração vence

    colunas = ["Modelo", "Modo", "Busca", "Rótulo", "Temp.", "Perg.", "Rep.", "Trecho certo", "Página aceita", "Precisão citação", "Recusa", "Sem suporte", "Tempo médio", "Tokens"]
    print("| " + " | ".join(colunas) + " |")
    print("|" + "---|" * len(colunas))
    for r in ultimas.values():
        print(
            f"| {r['modelo']} | {r['modo']} | {r.get('busca', 'vetor')} | {r.get('rotulo') or '—'} | {r.get('temperatura', '?')} | {r['perguntas']} | {r.get('repeticoes', 1)} | {r['trecho']} | {r['pagina']} | {r['precisao']} | "
            f"{r['recusa']} | {r['frases']['sem_suporte']} | {r['tempo_medio_s']}s | {r['tokens_medio']} |"
        )
    print("\nPor tipo (página aceita):")
    tipos = list(dict.fromkeys(t for r in ultimas.values() for t in r["por_tipo"]))
    print("| Modelo | Modo | Busca | Rótulo | " + " | ".join(tipos) + " |")
    print("|" + "---|" * (len(tipos) + 4))
    for r in ultimas.values():
        valores = [r["por_tipo"].get(t, {}).get("pagina" if t != "fora_do_escopo" else "recusa", "—") for t in tipos]
        print(f"| {r['modelo']} | {r['modo']} | {r.get('busca', 'vetor')} | {r.get('rotulo') or '—'} | " + " | ".join(valores) + " |")


if __name__ == "__main__":
    main()
