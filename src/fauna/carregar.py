"""Passo 1 do RAG: tirar o texto do PDF, página por página.

Uso:
    uv run python -m fauna.carregar                          (todas as fontes cujo PDF está em dados/brutos/)
    uv run python -m fauna.carregar --fonte lv2018-v5        (só uma fonte)
    uv run python -m fauna.carregar --fonte lv2018-v5 --espiar 74   (mostra o texto da página 74)

As fontes ficam em config.FONTES. Cada uma grava em dados/processados/<id>/paginas.json.
"""

import argparse
import json

import pymupdf

from fauna.config import BRUTOS, FONTE_PADRAO, FONTES, pasta_da_fonte, paginas_json


def extrair(caminho_pdf) -> list[dict]:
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


def espiar(fonte_id: str, rotulo: str) -> None:
    arquivo = paginas_json(fonte_id)
    if not arquivo.exists():
        print(f"{arquivo} não existe. Rode primeiro: uv run python -m fauna.carregar --fonte {fonte_id}")
        return
    paginas = json.loads(arquivo.read_text(encoding="utf-8"))
    achadas = [pg for pg in paginas if pg.get("rotulo") == rotulo]
    if not achadas:
        print(f"Nenhuma página com rótulo '{rotulo}' em {fonte_id}.")
        return
    for pg in achadas:
        print(f"===== {FONTES[fonte_id].curta} | rótulo {pg['rotulo']} | página física {pg['pagina']} do PDF =====")
        print(pg["texto"])


def carregar(fonte_id: str) -> None:
    fonte = FONTES[fonte_id]
    pdf = BRUTOS / fonte.arquivo
    if not pdf.exists():
        print(f"[{fonte_id}] PDF não encontrado em {pdf}; pulando.")
        return
    paginas = extrair(pdf)
    pasta_da_fonte(fonte_id).mkdir(parents=True, exist_ok=True)
    paginas_json(fonte_id).write_text(json.dumps(paginas, ensure_ascii=False, indent=1), encoding="utf-8")

    vazias = [pg["pagina"] for pg in paginas if len(pg["texto"].strip()) < 30]
    total = sum(len(pg["texto"]) for pg in paginas)
    print(f"[{fonte_id}] {len(paginas)} páginas, {total:,} caracteres -> {paginas_json(fonte_id)}")
    diferentes = [pg for pg in paginas if pg["rotulo"] != str(pg["pagina"])]
    if diferentes:
        ex = diferentes[-1]
        print(f"  O PDF tem rótulos de página (ex.: página física {ex['pagina']} = rótulo '{ex['rotulo']}'); as citações usam o rótulo.")
    else:
        print("  O PDF não define rótulos; as citações usam a posição física.")
    if vazias:
        # Página sem texto costuma ser imagem (foto, mapa ou página escaneada)
        print(f"  {len(vazias)} páginas quase sem texto (imagens?): {vazias[:20]}{' ...' if len(vazias) > 20 else ''}")


def main() -> None:
    p = argparse.ArgumentParser(description="Extrai o texto dos PDFs para dados/processados/<fonte>/paginas.json")
    p.add_argument("--fonte", choices=list(FONTES), help="só esta fonte (padrão: todas)")
    p.add_argument("--espiar", metavar="N", help="mostra a página cujo rótulo é N (o número que o visualizador mostra)")
    args = p.parse_args()

    if args.espiar:
        espiar(args.fonte or FONTE_PADRAO, args.espiar)
        return
    for fonte_id in [args.fonte] if args.fonte else FONTES:
        carregar(fonte_id)


if __name__ == "__main__":
    main()
