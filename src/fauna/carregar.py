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
    """Devolve [{"pagina": 1, "rotulo": "i", "texto": "..."}, ...].

    pagina = posição física no arquivo (1, 2, 3...).
    rotulo = número que o PDF dá à página e que o visualizador mostra (ex.: capa sem
             número, "iv", depois 1, 2, 3 do livro). É o que vai na citação, porque é
             o que o leitor encontra. Se o PDF não define rótulos, usamos a posição.
    """
    paginas = []
    with pymupdf.open(caminho_pdf) as doc:
        for i, pagina in enumerate(doc, start=1):
            rotulo = pagina.get_label() or str(i)
            paginas.append({"pagina": i, "rotulo": rotulo, "texto": pagina.get_text("text")})
    return paginas


def main() -> None:
    p = argparse.ArgumentParser(description="Extrai o texto do PDF para dados/processados/paginas.json")
    p.add_argument("pdf", nargs="?", help="caminho do PDF")
    p.add_argument("--espiar", metavar="N", help="mostra a página cujo rótulo é N (o número que o visualizador mostra)")
    args = p.parse_args()

    if args.espiar:
        paginas = json.loads(PAGINAS_JSON.read_text(encoding="utf-8"))
        achadas = [pg for pg in paginas if pg.get("rotulo") == args.espiar]
        if not achadas:
            print(f"Nenhuma página com rótulo '{args.espiar}'. Rode o carregar de novo para gerar os rótulos.")
            return
        for pg in achadas:
            print(f"===== rótulo {pg['rotulo']} | página física {pg['pagina']} do PDF =====")
            print(pg["texto"])
        return

    if not args.pdf:
        p.error("informe o caminho do PDF")

    paginas = extrair(args.pdf)
    PROCESSADOS.mkdir(parents=True, exist_ok=True)
    PAGINAS_JSON.write_text(json.dumps(paginas, ensure_ascii=False, indent=1), encoding="utf-8")

    vazias = [pg["pagina"] for pg in paginas if len(pg["texto"].strip()) < 30]
    total = sum(len(pg["texto"]) for pg in paginas)
    print(f"{len(paginas)} páginas, {total:,} caracteres -> {PAGINAS_JSON}")
    diferentes = [pg for pg in paginas if pg["rotulo"] != str(pg["pagina"])]
    if diferentes:
        ex = diferentes[-1]
        print(f"O PDF tem rótulos de página (ex.: página física {ex['pagina']} = rótulo '{ex['rotulo']}'); as citações usam o rótulo.")
    else:
        print("O PDF não define rótulos; as citações usam a posição física.")
    if vazias:
        # Página sem texto costuma ser imagem (foto, mapa ou página escaneada)
        print(f"{len(vazias)} páginas quase sem texto (imagens?): {vazias[:20]}{' ...' if len(vazias) > 20 else ''}")


if __name__ == "__main__":
    main()
