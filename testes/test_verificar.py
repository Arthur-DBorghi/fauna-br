"""Testes do verificador de citação.

Cada teste reproduz, com texto pequeno, um caso real encontrado nas avaliações.
Rodar:  uv run pytest
"""

from fauna.verificar import corrigir, verificar

FONTE = "(Livro Vermelho 2018, Vol. IV, p. {})"

# Ficha falsa, no mesmo formato dos pedaços: marcas [p. N] e cabeçalho de continuação
FICHA_PARTE_1 = """[p. 208]
Bothrops alcatraz Marques, Martins & Sazima, 2002
Ordem: Squamata
Família: Viperidae
Nome comum: jararaca-de-alcatrazes
Categoria de risco de extinção e critérios
Criticamente em Perigo (CR) B1ab(iii)+2ab(iii)
Justificativa
Bothrops alcatraz é endêmica da Ilha dos Alcatrazes, próxima à costa do município de São Sebastião,
litoral norte do estado de São Paulo. A extensão de ocorrência é de 1,72 km2 e a espécie ocorre
apenas na área florestada da ilha.
[p. 209]
História natural
Alimenta-se de centopeias e de pequenos lagartos. A reprodução ocorre na estação chuvosa."""

FICHA_PARTE_2 = """[p. 208]
Bothrops alcatraz (jararaca-de-alcatrazes) - Criticamente em Perigo (CR) B1ab(iii)+2ab(iii) - continuação da ficha
[p. 210]
Ameaças
Incêndios provocados por exercícios militares de tiro já destruíram parte da vegetação da ilha.
Ações de conservação
A espécie está inserida no Plano de Ação Nacional da Herpetofauna Ameaçada do Sudeste."""

OUTRA_ESPECIE = """[p. 31]
Eretmochelys imbricata (tartaruga-de-pente) - Criticamente em Perigo (CR) A2abcde - continuação da ficha
[p. 34]
A captura incidental em redes de emalhe é a principal causa de mortalidade conhecida."""

TRECHOS = [FICHA_PARTE_1, FICHA_PARTE_2, OUTRA_ESPECIE]


def situacoes(resposta, trechos=TRECHOS):
    return [(f.situacao, numeros(f.melhores)) for f in verificar(resposta, trechos) if f.situacao != "ignorada"]


def numeros(chaves):
    """[("Livro Vermelho 2018, Vol. IV", "208")] -> ["208"]: só o número da página."""
    return [pg for _, pg in chaves]


def test_citacao_certa():
    r = "A jararaca-de-alcatrazes vive na Ilha dos Alcatrazes, perto de São Sebastião " + FONTE.format(208) + "."
    assert situacoes(r) == [("ok", ["208"])]


def test_pagina_errada_e_corrigida():
    r = "Ela se alimenta de centopeias e pequenos lagartos " + FONTE.format(210) + "."
    frases = verificar(r, TRECHOS)
    assert frases[0].situacao == "pagina_errada"
    assert "p. 209)" in corrigir(r, frases)


def test_intervalo():
    r = "Incêndios de exercícios militares de tiro destruíram parte da vegetação da ilha " + FONTE.format("208-210") + "."
    assert situacoes(r) == [("intervalo", ["210"])]


def test_sem_citacao_recebe_pagina():
    r = "A espécie está no Plano de Ação Nacional da Herpetofauna Ameaçada do Sudeste."
    frases = verificar(r, TRECHOS)
    assert frases[0].situacao == "sem_citacao"
    assert "p. 210)" in corrigir(r, frases)


def test_frase_inventada_fica_sem_suporte():
    r = "A jararaca-de-alcatrazes come frutas tropicais e vive em cavernas profundas no Paraná " + FONTE.format(208) + "."
    assert situacoes(r)[0][0] == "sem_suporte"


def test_categoria_vem_do_cabecalho_com_a_pagina_da_ficha():
    # A parte 2 começa na p. 210, mas a categoria está na p. 208 (cabeçalho marcado com [p. 208])
    r = "A jararaca-de-alcatrazes está Criticamente em Perigo (CR) " + FONTE.format(208) + "."
    assert situacoes(r, [FICHA_PARTE_2]) == [("ok", ["208"])]


def test_frase_que_junta_duas_fontes_cita_as_duas():
    r = (
        "A jararaca-de-alcatrazes vive só na Ilha dos Alcatrazes e a tartaruga-de-pente morre "
        "principalmente por captura incidental em redes de emalhe."
    )
    frases = verificar(r, TRECHOS)
    assert frases[0].situacao == "sem_citacao"
    assert numeros(frases[0].melhores) == ["34", "208"]


def test_nao_encontrei_e_ignorada():
    assert situacoes("Não encontrei isso no Livro Vermelho.") == []


def test_ponto_de_vol_iv_nao_quebra_a_frase():
    r = "A extensão de ocorrência é de 1,72 km2 " + FONTE.format(208) + ". Ela se alimenta de centopeias e pequenos lagartos " + FONTE.format(209) + "."
    assert [s for s, _ in situacoes(r)] == ["ok", "ok"]


def test_citacao_solta_no_meio_do_texto():
    # "Vol." não pode quebrar a frase, e a citação sem parênteses conta
    r = "Segundo o Livro Vermelho 2018, Vol. IV, p. 208, a extensão de ocorrência é de 1,72 km2 na ilha."
    frases = verificar(r, TRECHOS)
    assert len(frases) == 1
    assert frases[0].citadas == ["208"] and frases[0].situacao == "ok"


def test_frases_seguintes_ficam_no_mesmo_paragrafo():
    r = "Ela come centopeias e pequenos lagartos " + FONTE.format(209) + ". Vive na Ilha dos Alcatrazes perto de São Sebastião " + FONTE.format(208) + "."
    assert "\n" not in corrigir(r, verificar(r, TRECHOS))


# --- Dois volumes: a mesma página existe nos dois livros -----------------------------------

VOL_IV = "Livro Vermelho 2018, Vol. IV"
VOL_V = "Livro Vermelho 2018, Vol. V"

# Mesma p. 74 nos dois volumes, com conteúdos diferentes (é o que acontece de verdade)
REPTIL_74 = """[p. 74]
Ameivula nativo (lagartinho-de-Linhares) - Em Perigo (EN) B1ab(iii) - continuação da ficha
[p. 74]
A especulação imobiliária nas restingas do Espírito Santo e da Bahia reduz o habitat do lagarto."""

ANFIBIO_74 = """[p. 74]
Ololygon alcatraz
Ordem: Anura
Família: Hylidae
Nome comum: Perereca-de-alcatrazes
Categoria de risco de extinção e critérios
Criticamente em Perigo (CR) B1ab(i,iii)+2ab(ii,iii)
Justificativa
A perereca-de-alcatrazes vive somente na Ilha dos Alcatrazes e se reproduz dentro de bromélias."""

DOIS_VOLUMES = [(REPTIL_74, VOL_IV), (ANFIBIO_74, VOL_V)]


def test_volume_certo():
    r = "A perereca-de-alcatrazes vive somente na Ilha dos Alcatrazes e se reproduz em bromélias (Livro Vermelho 2018, Vol. V, p. 74)."
    frases = verificar(r, DOIS_VOLUMES)
    assert frases[0].situacao == "ok"
    assert frases[0].melhores == [(VOL_V, "74")]


def test_volume_errado_e_corrigido():
    # Página certa, volume errado: a p. 74 do Vol. IV fala de um lagarto, não da perereca
    r = "A perereca-de-alcatrazes vive somente na Ilha dos Alcatrazes e se reproduz em bromélias (Livro Vermelho 2018, Vol. IV, p. 74)."
    frases = verificar(r, DOIS_VOLUMES)
    assert frases[0].situacao == "pagina_errada"
    assert "(Livro Vermelho 2018, Vol. V, p. 74)" in corrigir(r, frases)


def test_citacao_com_dois_volumes():
    r = (
        "O lagarto perde habitat com a especulação imobiliária nas restingas e a perereca-de-alcatrazes "
        "se reproduz em bromélias na Ilha dos Alcatrazes (Livro Vermelho 2018, Vol. IV, p. 74; Livro Vermelho 2018, Vol. V, p. 74)."
    )
    frases = verificar(r, DOIS_VOLUMES)
    assert frases[0].citadas_vol == [("IV", "74"), ("V", "74")]
    assert frases[0].situacao == "ok"


def test_citacao_sem_volume_vale_para_qualquer_volume():
    r = "A perereca-de-alcatrazes vive somente na Ilha dos Alcatrazes e se reproduz em bromélias (p. 74)."
    assert verificar(r, DOIS_VOLUMES)[0].situacao == "ok"
