"""Verificador de citação: confere, frase por frase, se a página citada sustenta o que foi dito.

Por que existe: o prompt PEDE para citar a página exata, mas um LLM não obedece 100%.
Ele erra a página por uma ou duas, às vezes cita intervalo e às vezes deixa frase sem fonte.
Este módulo checa isso em código, depois da resposta, usando só os trechos que o modelo recebeu.

Como funciona:
1. Divide os trechos pelas marcas "[p. N]", o que dá o texto de cada página que o modelo viu.
2. Quebra a resposta em frases e lê a citação de cada uma.
3. Para cada frase, mede quanto das palavras dela aparece no texto de cada página
   ("cobertura"). A página com maior cobertura é onde o conteúdo está.
4. Compara com a página citada e classifica a frase:
   ok | pagina_errada | intervalo | sem_citacao | sem_suporte

Uso direto (para testar):
    uv run python -m fauna.verificar "pergunta"
"""

import re
import unicodedata
from dataclasses import dataclass, field

MARCA = re.compile(r"^\[p\. ([^\]]+)\]$", re.MULTILINE)
# "(Livro Vermelho 2018, Vol. IV, p. 34)" ou "(… p. 34-35 e p. 28-29)"
CITACAO = re.compile(r"\s*\(([^()]*?\bp\.\s*\d+[^()]*)\)")
CITACAO_SOLTA = re.compile(r"Livro Vermelho(?: \d{4})?,?(?: Vol\. [IVX]+)?,?", re.IGNORECASE)
PAGINA = re.compile(r"\bp\.\s*(\d+)(?:\s*[-–]\s*(\d+))?")
FIM_DE_FRASE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý*\"“(])")

SUPORTE_MIN = 0.5  # abaixo disso, nenhuma página sustenta a frase
TOLERANCIA = 0.25  # página citada vale se o placar ficar até 0,25 abaixo da melhor (fato repetido em 2 páginas)
VIZINHA = 300  # caracteres da página seguinte somados a cada página (frase que atravessa a virada)

PALAVRAS_VAZIAS = set(
    """que para com uma por dos das nos nas pela pelo pelos pelas como mais mas tem são
    sua seu suas seus essa esse esta este isso isto ela ele elas eles também ainda
    entre sobre onde quando foi ser está estão sendo pode podem muito muitos
    livro vermelho vol""".split()
)


def normalizar(texto: str) -> str:
    """Minúsculas e sem acento: 'ilhôa' e 'ilhoa' viram a mesma palavra."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def tokens(texto: str) -> list[str]:
    """Palavras de conteúdo, na ordem: 3+ letras fora da lista de vazias, ou qualquer número."""
    brutos = re.findall(r"[a-z]+|\d+", normalizar(texto))
    return [t for t in brutos if t.isdigit() or (len(t) >= 3 and t not in PALAVRAS_VAZIAS)]


def palavras(texto: str) -> set[str]:
    return set(tokens(texto))


def pares(texto: str) -> set[str]:
    """Pares de palavras vizinhas ("zonas_praia"): premiam a página que tem o trecho
    NA MESMA ORDEM, não só as mesmas palavras soltas."""
    t = tokens(texto)
    return {f"{a}_{b}" for a, b in zip(t, t[1:])}


def paginas_dos_trechos(textos: list[str]) -> dict[str, str]:
    """Junta o texto de cada página a partir das marcas [p. N] de todos os trechos."""
    paginas: dict[str, str] = {}
    for texto in textos:
        partes = MARCA.split(texto)  # ["antes", "91", "texto da 91", "92", "texto da 92", ...]
        for pagina, conteudo in zip(partes[1::2], partes[2::2]):
            paginas[pagina] = paginas.get(pagina, "") + "\n" + conteudo
    return paginas


@dataclass
class Frase:
    texto: str
    citadas: list[str] = field(default_factory=list)
    cobertas: list[str] = field(default_factory=list)  # citadas + páginas dentro de intervalos
    intervalo: bool = False
    melhor: str | None = None
    melhores: list[str] = field(default_factory=list)  # 1 página, ou 2 se a frase junta duas fontes
    cobertura: float = 0.0
    situacao: str = ""
    paragrafo: int = 0
    solta: bool = False  # citação no meio do texto, sem parênteses


def frases_da_resposta(resposta: str) -> list[Frase]:
    """Quebra em frases. As citações entre parênteses são trocadas por um marcador antes
    de quebrar, e o "Vol." é protegido, porque o ponto de "Vol. IV, p. 34" seria lido
    como fim de frase. Citação solta no meio do texto ("no Livro Vermelho 2018, Vol. IV,
    p. 141-142") também conta como citação."""
    guardadas: list[str] = []

    def guardar(m: re.Match) -> str:
        guardadas.append(m.group(1))
        return f" ⟦{len(guardadas) - 1}⟧"

    protegida = CITACAO.sub(guardar, resposta).replace("Vol.", "Vol⁘")
    frases = []
    for num_paragrafo, paragrafo in enumerate(protegida.split("\n")):
        for pedaco in FIM_DE_FRASE.split(paragrafo.strip()):
            if not pedaco.strip():
                continue
            refs = [guardadas[int(i)] for i in re.findall(r"⟦(\d+)⟧", pedaco)]
            texto = re.sub(r"\s*⟦\d+⟧", "", pedaco).strip().replace("Vol⁘", "Vol.")
            f = Frase(texto=texto, paragrafo=num_paragrafo)
            if not refs and PAGINA.search(texto):
                refs, f.solta = [texto], True
            for ref in refs:
                for ini, fim in PAGINA.findall(ref):
                    f.citadas.append(ini)
                    f.intervalo |= bool(fim)
                    ate = int(fim) if fim and int(fim) - int(ini) < 10 else int(ini)
                    f.cobertas += [str(pg) for pg in range(int(ini), ate + 1)]
            frases.append(f)
    return frases


def sem_citacao_no_texto(texto: str) -> str:
    """Tira a citação solta do texto antes de medir ("Livro Vermelho 2018, Vol. IV, p. 18")."""
    return PAGINA.sub(" ", CITACAO_SOLTA.sub(" ", texto))


def verificar(resposta: str, textos_trechos: list[str]) -> list[Frase]:
    """Duas medidas por página:
    - suporte: fração das PALAVRAS da frase que aparecem na página (decide se há suporte);
    - placar: suporte + fração dos PARES de palavras (decide QUAL página, desempata paráfrases).
    """
    paginas = paginas_dos_trechos(textos_trechos)

    def conjuntos(txt: str) -> tuple[set[str], set[str]]:
        return palavras(txt), pares(txt)

    so_pagina = {pg: conjuntos(txt) for pg, txt in paginas.items()}
    # Versão "estendida": a página enxerga o começo da seguinte. Serve só para ACEITAR uma
    # página citada quando a frase atravessa a virada; nunca para escolher a correção.
    estendida = {}
    for pg, txt in paginas.items():
        seguinte = str(int(pg) + 1) if pg.isdigit() else None
        estendida[pg] = conjuntos(txt + " " + paginas.get(seguinte, "")[:VIZINHA])

    frases = frases_da_resposta(resposta)
    for f in frases:
        medir_texto = sem_citacao_no_texto(f.texto) if f.solta else f.texto
        if len(tokens(medir_texto)) < 3 or normalizar(f.texto).startswith("nao encontrei"):
            f.situacao = "ignorada"  # frase curta demais para julgar, ou a resposta "não encontrei"
            continue
        p_frase, d_frase = palavras(medir_texto), pares(medir_texto)

        def medir(conj: tuple[set[str], set[str]]) -> tuple[float, float]:
            suporte = len(p_frase & conj[0]) / len(p_frase)
            placar = suporte + (len(d_frase & conj[1]) / len(d_frase) if d_frase else 0)
            return suporte, placar

        medidas = {pg: medir(c) for pg, c in so_pagina.items()}
        f.melhor = max(medidas, key=lambda pg: medidas[pg][1]) if medidas else None
        suporte_melhor, placar_melhor = medidas.get(f.melhor, (0.0, 0.0))
        f.cobertura = suporte_melhor
        # Frase que junta duas fontes ("a de pente é CR e a verde é VU"): suporte da soma das 2 melhores
        duas = sorted(medidas, key=lambda pg: medidas[pg][1], reverse=True)[:2]
        if len(duas) == 2:
            juntas = (so_pagina[duas[0]][0] | so_pagina[duas[1]][0], so_pagina[duas[0]][1] | so_pagina[duas[1]][1])
            suporte_juntas = medir(juntas)[0]
            if suporte_juntas >= suporte_melhor + 0.15:  # a segunda página acrescenta muito: são duas fontes
                f.melhores = sorted(duas, key=lambda pg: int(pg) if pg.isdigit() else 0)
            suporte_melhor = max(suporte_melhor, suporte_juntas)
        f.melhores = f.melhores or [f.melhor]

        # Páginas citadas: cada uma (com a vizinha) e, se forem várias, a soma delas
        citadas = [pg for pg in dict.fromkeys(f.cobertas) if pg in paginas]
        med_citadas = [medir(estendida[pg]) for pg in citadas]
        if len(citadas) > 1:
            uniao = (set().union(*(so_pagina[pg][0] for pg in citadas)), set().union(*(so_pagina[pg][1] for pg in citadas)))
            med_citadas.append(medir(uniao))
        suporte_cit = max((m[0] for m in med_citadas), default=0.0)
        placar_cit = max((m[1] for m in med_citadas), default=0.0)

        if max(suporte_melhor, suporte_cit) < SUPORTE_MIN:
            f.situacao = "sem_suporte"
        elif not f.citadas:
            f.situacao = "sem_citacao"
        elif f.intervalo:
            f.situacao = "intervalo"
        elif placar_cit >= placar_melhor - TOLERANCIA:
            f.situacao = "ok"
        else:
            f.situacao = "pagina_errada"
    return frases


def corrigir(resposta: str, frases: list[Frase]) -> str:
    """Reescreve a resposta: troca página errada ou intervalo pela página encontrada,
    acrescenta citação onde faltou e marca frase sem suporte nos trechos."""
    from fauna.config import FONTE_CURTA

    partes, anterior = [], None
    for f in frases:
        if anterior is not None and f.paragrafo != anterior:
            partes.append("\n\n")
        anterior = f.paragrafo
        if f.situacao in ("ok", "ignorada"):
            cit = f" ({FONTE_CURTA}, p. {', '.join(dict.fromkeys(f.citadas))})" if f.citadas and not f.solta else ""
        elif f.solta and f.situacao == "intervalo":
            cit = ""  # citação solta com intervalo: fica como está (o relatório já aponta)
        elif f.solta and f.situacao == "pagina_errada":
            cit = f" (página correta: p. {', '.join(f.melhores)})"  # a citação solta fica no texto
        elif f.situacao == "sem_suporte":
            cit = " [⚠️ não encontrei isto nos trechos]"
        else:  # pagina_errada, intervalo, sem_citacao
            cit = f" ({FONTE_CURTA}, p. {', '.join(f.melhores)})"
        texto = f.texto
        final = texto[-1] if texto and texto[-1] in ".!?" else ""
        partes.append(texto[: len(texto) - len(final)] + cit + (final or "."))
    return " ".join(partes).replace(" \n\n ", "\n\n")


def resumo(frases: list[Frase]) -> dict[str, int]:
    contagem: dict[str, int] = {}
    for f in frases:
        contagem[f.situacao] = contagem.get(f.situacao, 0) + 1
    return contagem


def relatorio(frases: list[Frase]) -> str:
    simbolo = {"ok": "✅", "pagina_errada": "❌", "intervalo": "↔️", "sem_citacao": "➕", "sem_suporte": "⚠️", "ignorada": "·"}
    linhas = []
    for f in frases:
        if f.situacao == "ignorada":
            continue
        citou = ", ".join(f.citadas) or "nada"
        linhas.append(
            f"{simbolo[f.situacao]} {f.situacao:13} citou {citou:8} | conteúdo na p. {', '.join(f.melhores)} "
            f"(cobertura {f.cobertura:.0%}) | {f.texto[:70]}..."
        )
    return "\n".join(linhas)


def main() -> None:
    import argparse

    import chromadb

    from fauna.config import CHROMA, COLECAO
    from fauna.perguntar import buscar, gerar

    p = argparse.ArgumentParser(description="Pergunta, responde e verifica as citações")
    p.add_argument("pergunta")
    args = p.parse_args()
    colecao = chromadb.PersistentClient(path=str(CHROMA)).get_collection(COLECAO)
    achados = buscar(colecao, args.pergunta)
    resposta = gerar(args.pergunta, achados)
    print(resposta, "\n")
    print(relatorio(verificar(resposta, [a["texto"] for a in achados])))


if __name__ == "__main__":
    main()
