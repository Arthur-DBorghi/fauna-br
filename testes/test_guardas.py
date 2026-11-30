"""Testes da guarda de identidade (ver src/fauna/guardas.py)."""

from fauna.guardas import nome_fora_dos_trechos, nomes_da_pergunta

TRECHO = """[p. 208]
Bothrops alcatraz Marques, Martins & Sazima, 2002
Nome comum: jararaca-de-alcatrazes
[p. 91]
Liolaemus lutzae (lagartinho-branco-da-areia) - continuação da ficha
[p. 197]
Hydrodynastes melanogigas (cobra-d´água-grande-do- tocantins)
[p. 141]
Amphisbaena frontalis (cobra-de-duas-cabeças)
[p. 42]
Dermochelys coriacea (tartaruga-de couro, tartaruga-gigante)"""


def test_nome_que_nao_esta_nos_trechos_e_recusado():
    assert nome_fora_dos_trechos("A perereca-de-alcatrazes está ameaçada?", [TRECHO]) == "perereca-de-alcatrazes"


def test_nome_presente_passa():
    assert nome_fora_dos_trechos("Onde vive a jararaca-de-alcatrazes?", [TRECHO]) is None


def test_basta_um_nome_aparecer():
    # o livro não usa "lagartixa-da-areia", mas o nome científico está nos trechos
    assert nome_fora_dos_trechos("Onde ocorre a lagartixa-da-areia (Liolaemus lutzae)?", [TRECHO]) is None


def test_grafias_diferentes_do_livro():
    assert nome_fora_dos_trechos("O que ameaça a cobra-d'água-grande-do-tocantins?", [TRECHO]) is None
    assert nome_fora_dos_trechos("Qual a situação da tartaruga-de-couro?", [TRECHO]) is None
    assert nome_fora_dos_trechos("Quais cobras-de-duas-cabeças estão ameaçadas?", [TRECHO]) is None


def test_pergunta_sem_nome_nao_e_checada():
    assert nomes_da_pergunta("Posso criar uma jiboia em casa?") == ([], [])
    assert nome_fora_dos_trechos("Qual bioma tem mais espécies ameaçadas?", [TRECHO]) is None
