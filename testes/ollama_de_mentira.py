"""Um Ollama de mentira: atende as mesmas rotas HTTP, com respostas por regra em vez de modelo.

Serve para testar o caminho inteiro (API → agente → biblioteca do Ollama → rede → verificador) em
qualquer máquina, sem placa de vídeo. NÃO diz nada sobre a qualidade do qwen3: ele obedece sempre,
e o modelo de verdade, não. Isso quem mede é o avaliacao/rodar_agente.py, no PC com o Ollama.

    python testes/ollama_de_mentira.py 11434
"""

import json
import re
import sys
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIMENSOES = 256
MODELOS = ["qwen3:8b", "bge-m3:latest"]


def vetor(texto: str) -> list[float]:
    """Cada palavra soma 1 numa posição fixa: textos com as mesmas palavras ficam próximos."""
    v = [0.0] * DIMENSOES
    v[0] = 0.01  # nunca um vetor todo zerado (o cosseno não existiria)
    for p in re.findall(r"\w{4,}", texto.lower()):
        v[zlib.crc32(p.encode()) % DIMENSOES] += 1.0
    return v


def chamada(nome: str, **args) -> dict:
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": nome, "arguments": args}}]}


def decidir(mensagens: list[dict]) -> dict:
    """Regra no lugar do modelo: busca no livro; se a pergunta fala em registro, consulta o GBIF."""
    pergunta = next(m["content"] for m in mensagens if m["role"] == "user")
    resultados = [m["content"] for m in mensagens if m["role"] == "tool"]
    if not resultados:
        return chamada("buscar_no_livro", consulta=pergunta)
    if "registrad" in pergunta and len(resultados) == 1:
        return chamada("registros_no_gbif", especie=re.search(r"\[([A-Z][a-z]+ [a-z]+)\]", resultados[0]).group(1))
    return {"role": "assistant", "content": "pronto"}


def escrever(mensagens: list[dict]) -> dict:
    """Copia a primeira frase do primeiro trecho e cita a página dela."""
    prompt = mensagens[-1]["content"]
    fonte = re.search(r"\[Trecho 1 \| [^|]+ \| ([^\]]+)\]", prompt).group(1)
    pagina = re.search(r"\[p\. (\d+)\]", prompt).group(1)
    frase = next(l for l in prompt.split(f"[p. {pagina}]\n", 1)[1].splitlines() if l.endswith("."))
    return {"role": "assistant", "content": f"{frase[:-1]} ({fonte}, p. {pagina})."}


class Atende(BaseHTTPRequestHandler):
    def _json(self, dados: dict) -> None:
        corpo = json.dumps(dados).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):  # /api/tags: os modelos instalados
        self._json({"models": [{"model": m, "name": m} for m in MODELOS]})

    def do_POST(self):
        pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/embed":
            entrada = pedido["input"] if isinstance(pedido["input"], list) else [pedido["input"]]
            self._json({"model": pedido["model"], "embeddings": [vetor(t) for t in entrada]})
            return
        msg = decidir(pedido["messages"]) if pedido.get("tools") else escrever(pedido["messages"])
        fim = {"created_at": "2026-01-01T00:00:00Z", "done": True, "done_reason": "stop", "eval_count": 1}
        self._json({"model": pedido["model"], "message": msg} | fim)

    def log_message(self, *_):
        pass


def ligar(porta: int = 0, endereco: str = "127.0.0.1") -> ThreadingHTTPServer:
    return ThreadingHTTPServer((endereco, porta), Atende)


if __name__ == "__main__":
    ligar(int(sys.argv[1]) if len(sys.argv) > 1 else 11434, "0.0.0.0").serve_forever()
