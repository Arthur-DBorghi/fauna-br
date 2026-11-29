"""Passo 1 do RAG: tirar o texto do PDF, página por página.

Uso:
    uv run python -m fauna.carregar dados/brutos/livro_vermelho_2018_vol4.pdf
    uv run python -m fauna.carregar --espiar 120      (mostra o texto da página 120)
"""

import argparse
import json

import pymupdf

from fauna.config import PAGINAS_JSON, PROCESSADOS


def extrair(caminho_pdf: str) -> list[dict]:
    """Devolve [{"pagina": 1, "texto": "..."}, ...]. Página = número no PDF (começa em 1)."""
    paginas = []
    with pymupdf.open(caminho_pdf) as doc:
        for i, pagina in enumerate(doc, start=1):
            paginas.append({"pagina": i, "texto": pagina.get_text("text")})
    return paginas


def main() -> None:
    p = argparse.ArgumentParser(description="Extrai o texto do PDF para dados/processados/paginas.json")
    p.add_argument("pdf", nargs="?", help="caminho do PDF")
    p.add_argument("--espiar", type=int, metavar="N", help="só mostra o texto da página N (depois de extrair)")
    args = p.parse_args()

    if args.espiar:
        paginas = json.loads(PAGINAS_JSON.read_text(encoding="utf-8"))
        print(paginas[args.espiar - 1]["texto"])
        return

    if not args.pdf:
        p.error("informe o caminho do PDF")

    paginas = extrair(args.pdf)
    PROCESSADOS.mkdir(parents=True, exist_ok=True)
    PAGINAS_JSON.write_text(json.dumps(paginas, ensure_ascii=False, indent=1), encoding="utf-8")

    vazias = [pg["pagina"] for pg in paginas if len(pg["texto"].strip()) < 30]
    total = sum(len(pg["texto"]) for pg in paginas)
    print(f"{len(paginas)} páginas, {total:,} caracteres -> {PAGINAS_JSON}")
    if vazias:
        # Página sem texto costuma ser imagem (foto, mapa ou página escaneada)
        print(f"{len(vazias)} páginas quase sem texto (imagens?): {vazias[:20]}{' ...' if len(vazias) > 20 else ''}")


if __name__ == "__main__":
    main()
