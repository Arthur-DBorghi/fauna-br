"""Testes do agente: o caminho pelo grafo e as regras das ferramentas, com um modelo roteirizado."""

import pytest
from langchain_core.messages import AIMessage

import fauna.agente as modulo
import fauna.perguntar as perguntar
from fauna.agente import MAX_ESPECIES, MAX_VOLTAS, NOTA_SO_O_LIVRO, Agente
from fauna.ferramentas import Catalogo, NomeRecusado, resolver_especie
from fauna.guardas import nomes_da_pergunta
from conftest import FICHAS

LIVRO, GBIF = "buscar_no_livro", "registros_no_gbif"


def pede(*chamadas):
    """Uma fala do modelo pedindo ferramentas: pede((LIVRO, "jararaca"), (GBIF, "Bothrops insularis"))."""
    arg = {LIVRO: "consulta", GBIF: "especie"}
    return AIMessage("", tool_calls=[{"name": n, "args": {arg.get(n, "x"): v}, "id": f"c{i}"} for i, (n, v) in enumerate(chamadas)])


PRONTO = AIMessage("pronto")


class Roteiro:
    """No lugar do qwen3: devolve as falas combinadas, uma por volta, e guarda o que recebeu."""

    def __init__(self, *falas):
        self.falas, self.recebidas = list(falas), []

    def invoke(self, mensagens):
        self.recebidas.append(mensagens)
        fala = self.falas.pop(0) if len(self.falas) > 1 else self.falas[0]
        return fala.model_copy(update={"id": None}, deep=True)


@pytest.fixture
def montar(colecao, cliente_gbif, ollama_falso):
    return lambda *falas: Agente(colecao, gbif=cliente_gbif, decisor=Roteiro(*falas))


def acoes(resposta):
    return [p.acao for p in resposta.passos]


def test_pergunta_do_livro_sai_igual_ao_rag(montar, colecao, monkeypatch):
    """A garantia principal: mesma busca e mesmo prompt do perguntar.py, mesmo que o modelo reescreva."""
    pergunta = "A jararaca-ilhoa está ameaçada?"
    vistos = []
    original = modulo.gerar_completo
    monkeypatch.setattr(modulo, "gerar_completo", lambda p, a, *r, **k: vistos.append(perguntar.montar_prompt(p, a)) or original(p, a, *r, **k))
    resposta = montar(pede((LIVRO, "bicho qualquer que o modelo inventou")), PRONTO).perguntar(pergunta)
    assert vistos == [perguntar.montar_prompt(pergunta, perguntar.buscar(colecao, pergunta))]
    assert resposta.registros == []
    assert resposta.livro["situacoes"] == ["ok"]
    assert "Vol. IV, p. 211" in resposta.texto()


def test_so_gbif_nao_chama_o_modelo_para_escrever(montar, monkeypatch):
    monkeypatch.setattr(modulo, "gerar_completo", lambda *a, **k: pytest.fail("não devia gerar texto"))
    resposta = montar(pede((GBIF, "jararaca-ilhoa")), PRONTO).perguntar("Onde a jararaca-ilhoa já foi registrada?")
    assert resposta.livro is None and resposta.fontes == []
    assert resposta.registros[0].nome == "Bothrops insularis"
    assert "São Paulo (81)" in resposta.texto()


def test_descobre_a_especie_no_livro_e_depois_vai_ao_gbif(montar):
    pergunta = "Qual serpente só existe na Ilha de Vitória, e onde já foi registrada?"
    # o modelo tenta pular etapa, é recusado, busca no livro e pede de novo a mesma espécie
    r = montar(pede((GBIF, "Bothrops otavioi")), pede((LIVRO, "serpente Ilha de Vitória")), pede((GBIF, "Bothrops otavioi")), PRONTO).perguntar(pergunta)
    assert acoes(r) == ["decidir", GBIF, "decidir", LIVRO, "decidir", GBIF, "decidir", "responder"]
    assert r.passos[1].resultado.startswith("recusado")
    assert [x.nome for x in r.registros] == ["Bothrops otavioi"]


def test_as_duas_juntas_o_livro_roda_antes(montar):
    r = montar(pede((GBIF, "Bothrops otavioi"), (LIVRO, "x")), PRONTO).perguntar("Que serpente vive só na Ilha de Vitória, e quantos registros tem?")
    assert acoes(r)[1:3] == [LIVRO, GBIF]
    assert len(r.registros) == 1


def test_modelo_que_nao_chama_nada_nao_responde_de_memoria(montar):
    r = montar(AIMessage("A jararaca-ilhoa vive em Marte.")).perguntar("Onde vive a jararaca-ilhoa?")
    assert "Marte" not in r.texto()
    assert "busca_garantida" in acoes(r)
    assert "p. 211" in r.texto()


def test_modelo_em_laco_para(montar):
    r = montar(pede((LIVRO, "jararaca"))).perguntar("Onde vive a jararaca-ilhoa?")
    assert acoes(r).count("decidir") == MAX_VOLTAS + 1
    assert acoes(r)[-1] == "responder"


def test_consulta_repetida_nao_roda_de_novo(montar, gbif_falso):
    r = montar(pede((GBIF, "jararaca-ilhoa")), pede((GBIF, "Bothrops insularis")), PRONTO).perguntar("Registros da jararaca-ilhoa no GBIF?")
    assert len(r.registros) == 1
    assert sum("match" in p.url.path for p in gbif_falso.pedidos) == 1


def test_ferramenta_inventada_vira_mensagem(montar):
    r = montar(pede(("apagar_tudo", "x")), PRONTO).perguntar("Onde vive a jararaca-ilhoa?")
    assert r.passos[1].resultado == "ferramenta desconhecida"
    assert r.livro


def test_gbif_fora_do_ar_nao_derruba_o_livro(montar, gbif_falso):
    gbif_falso.falhas = 99
    r = montar(pede((LIVRO, "x"), (GBIF, "jararaca-ilhoa")), PRONTO).perguntar("A jararaca-ilhoa está ameaçada, e onde já foi registrada?")
    assert "p. 211" in r.texto()
    assert "Não consegui consultar o GBIF agora" in r.texto()


def test_limite_de_especies(montar, monkeypatch):
    monkeypatch.setattr(modulo, "MAX_ESPECIES", 1)
    r = montar(pede((GBIF, "Bothrops insularis"), (GBIF, "Bothrops otavioi")), PRONTO).perguntar("Registros de Bothrops insularis e Bothrops otavioi?")
    assert len(r.registros) == 1 and MAX_ESPECIES > 1
    assert "Consultei só 1" in r.texto()


def test_busca_extra_acrescenta_sem_tirar_os_primeiros(montar):
    r = montar(pede((LIVRO, "a")), pede((LIVRO, "perereca Campo Grande descrição")), PRONTO).perguntar("Compare a jararaca-ilhoa com a jararaca-de-alcatrazes")
    assert len(r.fontes) > perguntar.K
    assert "Bothrops insularis" in [f["especie"] for f in r.fontes[:2]]


def test_titulo_de_terceiros_nao_chega_ao_modelo(montar):
    """O título do conjunto de dados é escrito por quem publica: poderia trazer uma ordem escondida."""
    agente = montar(pede((GBIF, "jararaca-ilhoa")), PRONTO)
    r = agente.perguntar("Registros da jararaca-ilhoa?")
    assert "Coleção aaa" in r.texto()
    assert not any("Coleção" in str(m.content) for m in agente.decisor.recebidas[-1])


def test_nota_nao_dispara_a_guarda_de_identidade():
    # "Os registros" no meio da frase teria o formato de um nome científico, e a guarda recusaria à toa
    assert nomes_da_pergunta(f"Qual serpente vive ali?\n{NOTA_SO_O_LIVRO}") == ([], [])


# --- Regras de nome --------------------------------------------------------------------------

CATALOGO = Catalogo(FICHAS)


def achado(especie):
    return {"meta": {"especie": especie}}


def test_popular_vira_cientifico():
    assert resolver_especie("jararaca ilhoa", CATALOGO, "Onde vive a jararaca-ilhoa?", []) == "Bothrops insularis"


def test_nome_tirado_da_memoria_e_recusado():
    with pytest.raises(NomeRecusado, match="buscar_no_livro"):
        resolver_especie("Bothrops alcatraz", CATALOGO, "Onde vive a jararaca-ilhoa?", [])


def test_nome_que_veio_nos_trechos_passa():
    assert resolver_especie("Bothrops otavioi", CATALOGO, "Que serpente é essa?", [achado("Bothrops otavioi")]) == "Bothrops otavioi"


def test_popular_de_duas_especies_pede_o_cientifico():
    with pytest.raises(NomeRecusado, match="mais de uma"):
        resolver_especie("perereca", CATALOGO, "Onde há registros de perereca?", [])
    assert resolver_especie("perereca", CATALOGO, "Onde há registros de perereca?", [achado("Hypsiboas cymbalum")]) == "Hypsiboas cymbalum"


def test_especie_fora_do_livro_so_se_a_pessoa_escreveu():
    assert resolver_especie("Boa constrictor", CATALOGO, "Onde já viram a Boa constrictor?", []) == "Boa constrictor"
    with pytest.raises(NomeRecusado):
        resolver_especie("Boa constrictor", CATALOGO, "Onde já viram jiboia?", [])
