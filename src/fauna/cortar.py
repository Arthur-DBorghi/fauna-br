"""Passo 2 do RAG: cortar o texto em pedaços (chunks).

Cada ficha de espécie do Livro Vermelho vira um pedaço (ou alguns, se for longa).
Assim a busca devolve "a ficha da jararaca-ilhoa", e não meia página misturando
o fim de uma espécie com o começo de outra.

Formato de uma ficha no volume de répteis (2018):
    Bothrops insularis (Amaral, 1922)          <- nome científico (às vezes o ano quebra a linha)
    Márcio Roberto Costa Martins, ...          <- autores (várias linhas)
    Ordem: Squamata
    Família: Viperidae
    Nome comum: jararaca-ilhôa                 <- ou "Nomes comuns:", podendo ocupar várias linhas
    Categoria de risco de extinção e critérios <- MARCADOR (aparece 1 vez por ficha)
    Criticamente em Perigo (CR) B1ab(v)+2ab(v)
    Justificativa ... Ameaças ... Pesquisas

Depois da última ficha vem "Referências Bibliográficas", que fica de fora.
O volume de anfíbios (Vol. V) tem o mesmo formato, com as seções extras "Outros nomes
aplicados ao táxon" e "Notas taxonômicas", que entram no texto normalmente.

Uso:
    uv run python -m fauna.cortar                       (todas as fontes já carregadas)
    uv run python -m fauna.cortar --fonte lv2018-v5     (só uma fonte)
    uv run python -m fauna.cortar --modo tamanho        (força o modo simples, por tamanho)
"""

import argparse
import json
import re

from fauna.config import FONTES, paginas_json, pedacos_json

MARCADOR = re.compile(r"Categoria de risco de extin", re.IGNORECASE)
FIM_DAS_FICHAS = re.compile(r"^Referências Bibliográficas", re.IGNORECASE)
# Gênero com maiúscula + epíteto(s) em minúscula: "Bothrops insularis", "Dipsas albifrons cavalheiroi"
NOME_CIENTIFICO = re.compile(r"^([A-Z][a-z]+ [a-z]{3,}(?: [a-z]{3,})?)\b")

# Ruído de diagramação que se repete nas páginas
CABECALHO = "Livro Vermelho da Fauna Brasileira Ameaçada de Extinção ICMBio"
RUIDO = re.compile(r"^(Foto:.*|ENDÊMICA|do brasil)$")
# Número de nota de rodapé grudado na palavra: "anterior252,271" -> "anterior".
# Só depois de 3+ letras minúsculas, para não estragar "km2" nem "B1ab(v)".
NOTA = re.compile(r"(?<=[a-zà-ú]{3})\d{1,3}(?:,\d{1,3})*(?=[\s.,;:)]|$)")

MARCA_SOLTA = re.compile(r"\s*\[p\. [^\]]+\]\s*$")
MARCA = re.compile(r"\[p\. ([^\]]+)\]")
MARCA_PAGINA = re.compile(r"^\[p\. [^\]]+\]\n", re.MULTILINE)

TAMANHO_MAX = 4000  # caracteres por pedaço (~1000 tokens); fichas maiores são divididas
SOBREPOSICAO = 300  # no modo tamanho, repete o fim do pedaço anterior para não perder contexto


def linhas_com_pagina(paginas: list[dict]) -> list[tuple[str, str]]:
    """Cada linha limpa junto com o rótulo da página de onde veio (é o que a citação usa)."""
    linhas = []
    for pg in paginas:
        rotulo = pg.get("rotulo") or str(pg["pagina"])
        for linha in pg["texto"].splitlines():
            linha = linha.strip()
            if not linha or linha == CABECALHO or linha == rotulo or RUIDO.match(linha):
                continue
            linhas.append((rotulo, NOTA.sub("", linha)))
    return linhas


def dividir(texto: str, tamanho: int, sobreposicao: int) -> list[tuple[int, int]]:
    """Corta texto longo em partes, tentando quebrar em fim de linha/frase.
    Devolve as posições (início, fim) de cada parte, para sabermos as páginas exatas."""
    partes, inicio = [], 0
    while inicio < len(texto):
        fim = min(inicio + tamanho, len(texto))
        if fim < len(texto):
            quebra = max(texto.rfind("\n", inicio + tamanho // 2, fim), texto.rfind(". ", inicio + tamanho // 2, fim))
            if quebra > inicio:
                fim = quebra + 1
        if texto[inicio:fim].strip():
            partes.append((inicio, fim))
        if fim >= len(texto):
            break
        proximo = fim - sobreposicao
        if sobreposicao:  # começa a sobreposição numa linha inteira (nunca no meio de "[p. N]")
            quebra = texto.find("\n", proximo, fim)
            proximo = quebra + 1 if quebra != -1 else fim
        inicio = max(proximo, inicio + 1)
    return partes


def campos_da_ficha(bloco: list[tuple[str, str]]) -> dict:
    """Lê ordem, família, nomes comuns e categoria do topo da ficha (viram metadados)."""
    linhas = [l for _, l in bloco[:40]]
    campos = {"ordem": "", "familia": "", "nome_comum": "", "categoria": ""}
    for i, l in enumerate(linhas):
        if l.startswith("Ordem:"):
            campos["ordem"] = l.split(":", 1)[1].strip()
        elif l.startswith("Família:"):
            campos["familia"] = l.split(":", 1)[1].strip()
        elif re.match(r"Nomes? comu(m|ns)\b", l):  # "Nome comum: x" ou "Nome comum desconhecido"
            nomes = re.sub(r"^Nomes? comu(m|ns):?\s*", "", l)
            for seguinte in linhas[i + 1 :]:  # continua até o marcador
                if MARCADOR.search(seguinte):
                    break
                nomes = juntar_nome(nomes, seguinte)
            campos["nome_comum"] = nomes.rstrip(",")
        elif MARCADOR.search(l) and i + 1 < len(linhas):
            campos["categoria"] = linhas[i + 1]
            break
    return campos


def juntar_nome(antes: str, depois: str) -> str:
    """Junta um nome comum quebrado em duas linhas sem estragar o hífen.

    No PDF, "sapinho-verde-de-barriga-vermelha" aparece como "sapinho-verde-de-barriga-" +
    "vermelha", ou "rãzinha-verrugosa-da-serra-de" + "-brade". Juntando com espaço, o nome
    vira "barriga- vermelha" e a guarda de identidade e a busca deixam de reconhecê-lo.
    Também junta com hífen quando a linha termina em preposição ("admirável-da" + "barriga").
    """
    if antes.endswith("-") or depois.startswith("-"):
        return antes + depois
    if re.search(r"-(de|da|do|das|dos)$", antes):
        return antes + "-" + depois
    return antes + " " + depois


def bloco_em_pedacos(bloco: list[tuple[str, str]], especie: str, tipo: str, fonte_id: str) -> list[dict]:
    """Transforma um bloco de linhas em 1+ pedaços, guardando a página de cada parte."""
    if not bloco:
        return []
    campos = campos_da_ficha(bloco) if tipo == "ficha" else {}

    # Monta o texto marcando onde cada página começa: "[p. 92]" numa linha própria.
    # Assim o modelo enxerga em que página está cada frase e cita a página exata,
    # em vez de escolher uma no intervalo "91-93" do pedaço.
    # Também guarda a posição de cada página no texto, para saber a página de cada parte.
    texto, inicios, anterior = "", [], None
    for pagina, linha in bloco:
        if pagina != anterior:
            inicios.append((len(texto), pagina))  # a marca já pertence à página nova
            texto += f"[p. {pagina}]\n"
            anterior = pagina
        inicios.append((len(texto), pagina))
        texto += linha + "\n"

    def pagina_em(pos: int) -> str:
        atual = inicios[0][1]
        for ini, pg in inicios:
            if ini > pos:
                break
            atual = pg
        return atual

    spans = [(0, len(texto))] if len(texto) <= TAMANHO_MAX else dividir(texto, TAMANHO_MAX, SOBREPOSICAO if tipo == "texto" else 0)
    resultado = []
    for i, (ini_pos, fim_pos) in enumerate(spans):
        parte = MARCA_SOLTA.sub("", texto[ini_pos:fim_pos].strip())  # marca no fim, sem texto depois
        if not parte.startswith("[p. "):
            parte = f"[p. {pagina_em(ini_pos)}]\n{parte}"  # parte que começa no meio de uma página
        marcas = MARCA.findall(parte)
        ini, fim = marcas[0], marcas[-1]  # as marcas dizem as páginas que o pedaço cobre
        if tipo == "ficha" and i > 0:
            # Repete a identificação no começo de cada parte: sem isso, a parte 2 da ficha
            # não tem o nome da espécie e a busca não a encontra por "tartaruga-cabeçuda".
            # A identificação leva a marca da página onde a ficha começa: é lá que estão
            # a categoria e os nomes comuns, então o modelo cita a página certa para "CR".
            parte = f"[p. {bloco[0][0]}]\n{especie} ({campos['nome_comum']}) - {campos['categoria']} - continuação da ficha\n{parte}"
        resultado.append(
            {
                "texto": parte.strip(),
                "especie": especie,
                **campos,
                "pagina_inicio": ini,
                "pagina_fim": fim,
                "tipo": tipo,  # "ficha" ou "texto"
                "fonte": fonte_id,  # "lv2018-v4": de qual livro veio (as páginas se repetem entre volumes)
                "fonte_curta": FONTES[fonte_id].curta,  # o que vai na citação
                "grupo": FONTES[fonte_id].grupo,
            }
        )
    return resultado


def cortar_por_ficha(linhas: list[tuple[str, str]], fonte_id: str) -> list[dict] | None:
    fim_fichas = next((i for i, (_, l) in enumerate(linhas) if FIM_DAS_FICHAS.match(l)), len(linhas))
    linhas = linhas[:fim_fichas]  # bibliografia fica de fora
    marcas = [i for i, (_, l) in enumerate(linhas) if MARCADOR.search(l)]
    if len(marcas) < 5:
        return None

    # Começo de cada ficha. Acima do marcador vêm "Ordem:", os autores e, antes deles, o nome
    # científico. Partimos da linha "Ordem:" e subimos até a primeira linha com cara de nome
    # científico (os autores, "Nome Sobrenome, ...", não casam com o padrão).
    fichas = []  # (linha do nome, linha "Ordem:", espécie)
    for m in marcas:
        ordem = next((j for j in range(m - 1, max(m - 10, -1), -1) if linhas[j][1].startswith("Ordem:")), m)
        inicio, especie = ordem, ""
        for j in range(ordem - 1, max(ordem - 20, -1), -1):
            achou = NOME_CIENTIFICO.match(linhas[j][1])
            if achou and ":" not in linhas[j][1]:
                inicio, especie = j, achou.group(1)
                break
        fichas.append((inicio, ordem, especie))

    pedacos = bloco_em_pedacos(linhas[: fichas[0][0]], "", "texto", fonte_id)  # introdução do volume
    for k, (inicio, ordem, especie) in enumerate(fichas):
        fim = fichas[k + 1][0] if k + 1 < len(fichas) else len(linhas)
        # Os autores (entre o nome e "Ordem:") saem do texto: não ajudam a responder e
        # "poluem" o embedding. Vão para um metadado, para dar o crédito na citação.
        autores = " ".join(l for _, l in linhas[inicio + 1 : ordem])
        bloco = [linhas[inicio]] + linhas[ordem:fim]
        for pd in bloco_em_pedacos(bloco, especie, "ficha", fonte_id):
            pd["autores"] = autores
            pedacos.append(pd)
    return pedacos


def cortar(fonte_id: str, modo: str) -> None:
    entrada = paginas_json(fonte_id)
    if not entrada.exists():
        print(f"[{fonte_id}] {entrada} não existe; rode o carregar antes. Pulando.")
        return
    paginas = json.loads(entrada.read_text(encoding="utf-8"))
    linhas = linhas_com_pagina(paginas)

    pedacos = cortar_por_ficha(linhas, fonte_id) if modo == "ficha" else None
    if pedacos is None:
        if modo == "ficha":
            print(f"[{fonte_id}] O marcador de ficha apareceu menos de 5 vezes; usando pedaços por tamanho.")
        pedacos = bloco_em_pedacos(linhas, "", "texto", fonte_id)

    for i, pd in enumerate(pedacos):
        pd["id"] = f"{fonte_id}-{i:04d}"
    pedacos_json(fonte_id).write_text(json.dumps(pedacos, ensure_ascii=False, indent=1), encoding="utf-8")

    fichas = [pd for pd in pedacos if pd["tipo"] == "ficha"]
    especies = sorted({pd["especie"] for pd in fichas if pd["especie"]})
    sem_nome = sum(1 for pd in fichas if not pd["especie"])
    tamanhos = sorted(len(pd["texto"]) for pd in pedacos)
    print(f"[{fonte_id}] {len(pedacos)} pedaços ({len(fichas)} de fichas, {len(especies)} espécies) -> {pedacos_json(fonte_id)}")
    print(f"  tamanho: mín {tamanhos[0]}, mediana {tamanhos[len(tamanhos) // 2]}, máx {tamanhos[-1]} caracteres")
    if sem_nome:
        print(f"  atenção: {sem_nome} pedaços de ficha sem nome científico identificado")
    print("  primeiras espécies:", ", ".join(especies[:6]))


def main() -> None:
    p = argparse.ArgumentParser(description="Corta paginas.json de cada fonte em pedaços -> pedacos.json")
    p.add_argument("--fonte", choices=list(FONTES), help="só esta fonte (padrão: todas)")
    p.add_argument("--modo", choices=["ficha", "tamanho"], default="ficha")
    args = p.parse_args()
    for fonte_id in [args.fonte] if args.fonte else FONTES:
        cortar(fonte_id, args.modo)


if __name__ == "__main__":
    main()
