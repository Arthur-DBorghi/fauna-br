"""Guardas: checagens em código ANTES de chamar o modelo.

Guarda de identidade (por que existe): na pergunta "A perereca-de-alcatrazes está ameaçada?",
a busca trouxe a ficha da JARARACA-de-alcatrazes, e o modelo respondeu "Sim, a
perereca-de-alcatrazes (Bothrops alcatraz)...". Ele trocou um anfíbio por uma serpente e
ainda citou a página. Pedir no prompt não basta: o modelo preenche a lacuna.

A regra: se a pergunta nomeia um bicho (nome com hífen, como "jararaca-ilhoa", ou nome
científico) e NENHUM desses nomes aparece nos trechos, a resposta é "não encontrei", sem
chamar o modelo. Basta UM nome aparecer para seguir: "lagartixa-da-areia (Liolaemus lutzae)"
passa pelo nome científico, mesmo que o livro use outro nome popular.
"""

import re

from fauna.verificar import normalizar

NOME_POPULAR = re.compile(r"[A-Za-zÀ-ÿ]+(?:-[A-Za-zÀ-ÿ'´’]+)+")  # jararaca-ilhoa, cobra-d'água-...
NOME_CIENTIFICO = re.compile(r"\b[A-Z][a-z]+ [a-z]{3,}\b")  # Liolaemus lutzae

RECUSA = "Não encontrei isso no Livro Vermelho."


def so_letras(texto: str) -> str:
    """'tartaruga-de couro', 'tartaruga de couro' e 'tartaruga-de-couro' viram a mesma coisa."""
    return re.sub(r"[^a-z]", "", normalizar(texto))


def variantes(nome: str) -> set[str]:
    """O nome e a versão com a primeira palavra no singular ('cobras-de-...' -> 'cobra-de-...')."""
    partes = re.split(r"[-\s]", nome)
    singular = [partes[0][:-1] if partes[0].endswith("s") else partes[0]] + partes[1:]
    return {so_letras(nome), so_letras(" ".join(singular))}


def nomes_da_pergunta(pergunta: str) -> tuple[list[str], list[str]]:
    populares = NOME_POPULAR.findall(pergunta)
    # "Posso criar" tem o mesmo formato de "Liolaemus lutzae". Por isso, nome científico só
    # conta no meio da frase; um que abre a frase fica sem checagem (melhor não checar que recusar errado).
    cientificos = [
        m.group(0)
        for m in NOME_CIENTIFICO.finditer(pergunta)
        if m.start() > 0 and not re.search(r"[.?!]\s*$", pergunta[: m.start()])
    ]
    return populares, cientificos


def nome_fora_dos_trechos(pergunta: str, textos: list[str]) -> str | None:
    """Devolve o nome que não foi encontrado (para explicar a recusa), ou None se está tudo bem."""
    populares, cientificos = nomes_da_pergunta(pergunta)
    if not populares and not cientificos:
        return None  # pergunta sem nome de bicho: nada a checar
    contexto = so_letras(" ".join(textos))
    for nome in populares:
        if any(v and v in contexto for v in variantes(nome)):
            return None
    for nome in cientificos:
        if so_letras(nome) in contexto:
            return None
    return (populares + cientificos)[0]
