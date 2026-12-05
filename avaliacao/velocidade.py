"""Mede ONDE o tempo de cada resposta é gasto, para saber o que vale a pena acelerar.

Para cada pergunta, separa:
- busca:      embedding da pergunta (bge-m3) + consulta ao Chroma
- carga:      o Ollama carregando o modelo na placa (deveria ser ~0 depois da 1ª pergunta)
- leitura:    o modelo lendo o prompt (instruções + 3 trechos), em tokens por segundo
- escrita:    o modelo gerando a resposta, em tokens por segundo
- 1ª palavra: quanto tempo até o primeiro pedaço de texto aparecer (o que a pessoa sente numa conversa)

Não avalia qualidade: para isso continua valendo avaliacao/rodar.py.
Cada rodada é guardada em avaliacao/velocidade.jsonl com o rótulo que você der.

Uso:
    uv run python avaliacao/velocidade.py --modelo qwen3:14b --rotulo "padrao"
    uv run python avaliacao/velocidade.py --modelo qwen3:14b --contexto 6144 --rotulo "ctx6k"
    uv run python avaliacao/velocidade.py --modelo qwen3:14b --k 2 --rotulo "k2"
    uv run python avaliacao/velocidade.py --modelo qwen3:14b --embedding-cpu --rotulo "emb-cpu"
"""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import chromadb
import ollama

from fauna.config import CHROMA, COLECAO, MODELO_EMBEDDING, MODELO_LLM
from fauna.perguntar import INSTRUCOES, SEMENTE, montar_prompt

PASTA = Path(__file__).parent
# Perguntas variadas: direta, longa, número, comparação, lista e uma que costuma gerar resposta longa
PERGUNTAS_PADRAO = [1, 4, 14, 22, 26, 29]
NS = 1e9  # o Ollama informa os tempos em nanossegundos


def buscar_k(colecao, pergunta: str, k: int, keep_alive: str, embedding_cpu: bool) -> list[dict]:
    # num_gpu=0 roda o bge-m3 no processador: libera ~0,7 GB da placa para o modelo grande.
    # Para uma pergunta curta o processador dá conta rápido.
    opcoes = {"num_gpu": 0} if embedding_cpu else None
    vetor = ollama.embed(model=MODELO_EMBEDDING, input=[pergunta], keep_alive=keep_alive, options=opcoes)["embeddings"][0]
    r = colecao.query(query_embeddings=[vetor], n_results=k)
    return [{"texto": t, "meta": m} for t, m in zip(r["documents"][0], r["metadatas"][0])]


def medir(colecao, pergunta: str, args) -> dict:
    t0 = time.perf_counter()
    achados = buscar_k(colecao, pergunta, args.k, args.keep_alive, args.embedding_cpu)
    t_busca = time.perf_counter() - t0

    t1 = time.perf_counter()
    primeira = None
    final = None
    for parte in ollama.chat(
        model=args.modelo,
        messages=[
            {"role": "system", "content": INSTRUCOES},
            {"role": "user", "content": montar_prompt(pergunta, achados)},
        ],
        think=args.pensar,
        options={"temperature": 0, "seed": SEMENTE, "num_ctx": args.contexto, "num_predict": args.max_tokens},
        keep_alive=args.keep_alive,
        stream=True,
    ):
        if primeira is None and (parte.message.content or getattr(parte.message, "thinking", None)):
            primeira = time.perf_counter() - t1
        if parte.done:
            final = parte
    t_modelo = time.perf_counter() - t1

    def seg(v):
        return (v or 0) / NS

    leitura_s, escrita_s = seg(final.prompt_eval_duration), seg(final.eval_duration)
    return {
        "busca_s": t_busca,
        "carga_s": seg(final.load_duration),
        "tokens_prompt": final.prompt_eval_count or 0,
        "leitura_s": leitura_s,
        "leitura_tok_s": (final.prompt_eval_count or 0) / leitura_s if leitura_s else 0,
        "tokens_resposta": final.eval_count or 0,
        "escrita_s": escrita_s,
        "escrita_tok_s": (final.eval_count or 0) / escrita_s if escrita_s else 0,
        "primeira_palavra_s": t_busca + (primeira or t_modelo),
        "total_s": t_busca + t_modelo,
        "cortada": final.done_reason == "length",  # parou por atingir --max-tokens
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Mede onde o tempo de cada resposta é gasto")
    p.add_argument("--modelo", default=MODELO_LLM)
    p.add_argument("--pensar", action="store_true")
    p.add_argument("--contexto", type=int, default=8192, help="num_ctx (padrão 8192)")
    p.add_argument("--k", type=int, default=3, help="quantos trechos entram no prompt (padrão 3)")
    p.add_argument("--max-tokens", type=int, default=-1, help="num_predict: limite da resposta (-1 = sem limite)")
    p.add_argument("--keep-alive", default="30m", help="quanto tempo o modelo fica carregado depois de usado")
    p.add_argument("--perguntas", default=",".join(map(str, PERGUNTAS_PADRAO)), help="ids, ex.: 1,4,26")
    p.add_argument("--embedding-cpu", action="store_true", help="roda o bge-m3 no processador (libera memória da placa)")
    p.add_argument("--rotulo", default="", help="nome desta rodada no histórico (ex.: 'flash+q8')")
    args = p.parse_args()

    ids = {int(i) for i in args.perguntas.split(",")}
    todas = [json.loads(l) for l in (PASTA / "perguntas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    perguntas = [q for q in todas if q["id"] in ids]
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)

    print(f"Aquecendo {args.modelo} (a 1ª carga não entra na média)...")
    medir(colecao, perguntas[0]["pergunta"], args)

    cab = f"{'id':>3} {'busca':>6} {'carga':>6} {'tok.prompt':>10} {'leitura':>8} {'tok/s':>6} {'tok.resp':>8} {'escrita':>8} {'tok/s':>6} {'1ª pal.':>8} {'total':>7}"
    print(cab)
    medidas = []
    for q in perguntas:
        m = medir(colecao, q["pergunta"], args)
        medidas.append(m)
        print(
            f"{q['id']:>3} {m['busca_s']:5.1f}s {m['carga_s']:5.1f}s {m['tokens_prompt']:>10} {m['leitura_s']:7.1f}s {m['leitura_tok_s']:6.0f} "
            f"{m['tokens_resposta']:>8} {m['escrita_s']:7.1f}s {m['escrita_tok_s']:6.1f} {m['primeira_palavra_s']:7.1f}s {m['total_s']:6.1f}s"
            + ("  (cortada)" if m["cortada"] else "")
        )

    media = {k: sum(m[k] for m in medidas) / len(medidas) for k in medidas[0] if k != "cortada"}
    # Velocidade média = total de tokens ÷ total de segundos (a média das razões distorce quando
    # o Ollama reaproveita parte do prompt do cache e a leitura dura quase zero)
    soma = lambda k: sum(m[k] for m in medidas)
    media["leitura_tok_s"] = soma("tokens_prompt") / soma("leitura_s") if soma("leitura_s") else 0
    media["escrita_tok_s"] = soma("tokens_resposta") / soma("escrita_s") if soma("escrita_s") else 0
    print(
        f"\nMédia: total {media['total_s']:.1f}s | 1ª palavra {media['primeira_palavra_s']:.1f}s | "
        f"busca {media['busca_s']:.1f}s | carga {media['carga_s']:.1f}s | "
        f"leitura {media['leitura_s']:.1f}s ({media['tokens_prompt']:.0f} tokens a {media['leitura_tok_s']:.0f} tok/s) | "
        f"escrita {media['escrita_s']:.1f}s ({media['tokens_resposta']:.0f} tokens a {media['escrita_tok_s']:.1f} tok/s)"
    )
    registro = {
        "quando": datetime.now().isoformat(timespec="minutes"),
        "rotulo": args.rotulo,
        "modelo": args.modelo,
        "pensar": args.pensar,
        "contexto": args.contexto,
        "k": args.k,
        "max_tokens": args.max_tokens,
        "embedding_cpu": args.embedding_cpu,
        "perguntas": sorted(ids),
        **{k: round(v, 2) for k, v in media.items()},
    }
    with open(PASTA / "velocidade.jsonl", "a", encoding="utf-8") as h:
        h.write(json.dumps(registro, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
