"""Busca híbrida: palavra exata (BM25) + significado (embeddings), juntadas por RRF.

Por que existe: na pergunta "A perereca-de-alcatrazes está ameaçada?", a busca por
significado trouxe a ficha da JARARACA-de-alcatrazes duas vezes e não trouxe a da
perereca. Para o embedding, as duas fichas "falam da mesma coisa" (bicho ameaçado da
Ilha dos Alcatrazes). Mas a palavra "perereca" só aparece numa delas, e é rara no
conjunto todo. Uma busca por palavras dá muito peso a palavra rara e acerta.

As duas buscas erram de jeitos diferentes:
- significado: acha "o lagarto ameaçado pela especulação imobiliária" sem precisar das
  palavras do livro, mas confunde fichas parecidas;
- palavra: acha o nome exato ("perereca-de-alcatrazes", "Ololygon peixotoi"), mas não
  entende sinônimo nem paráfrase.
Juntando as duas listas, um pedaço que está bem colocado em qualquer uma sobe.

BM25 (a fórmula clássica de busca por palavras, a mesma ideia dos buscadores antigos):
para cada palavra da pergunta que aparece no pedaço, soma
    idf(palavra) × tf × (k1 + 1) / (tf + k1 × (1 − b + b × tamanho / tamanho_médio))
- idf: palavra rara vale mais ("perereca" > "ameaçada", que está em todo pedaço);
- tf: quantas vezes a palavra aparece no pedaço, com retorno decrescente (k1);
- tamanho: pedaço longo é penalizado um pouco (b), senão ganharia só por ter mais texto.

RRF (Reciprocal Rank Fusion): cada lista dá ao pedaço 1 / (60 + posição). Usa só a
POSIÇÃO, não a nota, porque a nota do BM25 e a distância do embedding estão em escalas
que não se comparam. O 60 é o valor do artigo original: diminui a diferença entre o
1º e o 2º lugar, para nenhuma das buscas mandar sozinha.
"""

import math
import re
from collections import Counter

from fauna.verificar import normalizar

MODOS = ("hibrida", "vetor", "palavra")
CANDIDATOS = 20  # quantos pedaços cada busca traz antes de juntar
RRF_K = 60
K1, B = 1.5, 0.75

MARCA_PAGINA = re.compile(r"^\[p\. [^\]]+\]$", re.MULTILINE)
VAZIAS = set(
    """que para com uma por dos das nos nas pela pelo pelos pelas como mais mas tem são sua seu
    suas seus essa esse esta este isso isto ela ele elas eles também ainda entre sobre onde quando
    foi ser está estão sendo pode podem muito muitos qual quais quantos quantas existe existem
    livro vermelho""".split()
)


def palavras(texto: str) -> list[str]:
    """Palavras para o BM25, sem acento e em minúsculas.

    Nome com hífen vira as partes E o nome inteiro: "perereca-de-alcatrazes" ->
    "perereca", "alcatrazes" e "pererecadealcatrazes". Assim o nome completo, que é
    raríssimo, pesa muito quando a pergunta usa exatamente esse nome.
    """
    texto = normalizar(MARCA_PAGINA.sub(" ", texto))
    saida = []
    for bruto in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", texto):
        partes = bruto.split("-")
        saida += [p for p in partes if (len(p) >= 3 and p not in VAZIAS) or p.isdigit()]
        if len(partes) > 1:
            saida.append("".join(partes))
    return saida


class IndiceBM25:
    def __init__(self, ids: list[str], textos: list[str], metas: list[dict]):
        self.ids, self.textos, self.metas = ids, textos, metas
        self.contagens = [Counter(palavras(t)) for t in textos]
        self.tamanhos = [sum(c.values()) for c in self.contagens]
        self.medio = sum(self.tamanhos) / len(self.tamanhos)
        n = len(textos)
        em_quantos = Counter(p for c in self.contagens for p in c)
        # idf do BM25 (com +1 para nunca ficar negativo)
        self.idf = {p: math.log(1 + (n - d + 0.5) / (d + 0.5)) for p, d in em_quantos.items()}

    def notas(self, pergunta: str) -> list[float]:
        termos = set(palavras(pergunta))
        notas = []
        for contagem, tamanho in zip(self.contagens, self.tamanhos):
            nota = 0.0
            for p in termos:
                tf = contagem.get(p, 0)
                if tf:
                    nota += self.idf[p] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * tamanho / self.medio))
            notas.append(nota)
        return notas

    def buscar(self, pergunta: str, n: int) -> list[int]:
        """Posições dos n pedaços com maior nota (só os que têm alguma palavra em comum)."""
        notas = self.notas(pergunta)
        ordem = sorted(range(len(notas)), key=lambda i: notas[i], reverse=True)
        return [i for i in ordem[:n] if notas[i] > 0]


def juntar_rrf(listas: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """Junta listas de ids (cada uma em ordem de relevância) pela posição em cada lista."""
    pontos: dict[str, float] = {}
    for lista in listas:
        for posicao, id_ in enumerate(lista, start=1):
            pontos[id_] = pontos.get(id_, 0.0) + 1 / (k + posicao)
    return sorted(pontos.items(), key=lambda x: x[1], reverse=True)


_indices: dict[str, IndiceBM25] = {}


def indice_da_colecao(colecao) -> IndiceBM25:
    """Monta o índice BM25 com os textos que já estão no Chroma (uma vez por execução)."""
    chave = f"{colecao.name}:{colecao.count()}"
    if chave not in _indices:
        tudo = colecao.get(include=["documents", "metadatas"])
        _indices[chave] = IndiceBM25(tudo["ids"], tudo["documents"], tudo["metadatas"])
    return _indices[chave]
