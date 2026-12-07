# Resultados (qwen3:8b, direto, temperatura 0.0, contexto 8192 + bge-m3, top-3)

Espécie nos trechos: 24/26 | Trecho certo: 26/28 | Página aceita: 26/28 | Recusa: 2/2 | Precisão de citação: 35/39 (90%)
Frases: ok 35 | pagina_errada 4 | intervalo 2 | sem_citacao 8 | sem_suporte 0
Tempo médio por resposta: 4.1s | tokens gerados em média: 106

| Tipo | Perguntas | Espécie | Trecho certo | Página aceita | Recusa |
|---|---|---|---|---|---|
| direta | 9 | 9/9 | 8/9 | 9/9 | — |
| secao | 7 | 7/7 | 7/7 | 5/7 | — |
| lista | 2 | 0/2 | 1/2 | 2/2 | — |
| fora_do_escopo | 2 | — | — | — | 2/2 |
| sem_nome | 3 | 3/3 | 3/3 | 3/3 | — |
| numero | 3 | 3/3 | 3/3 | 3/3 | — |
| comparacao | 2 | 2/2 | 2/2 | 2/2 | — |
| geral | 2 | — | 2/2 | 2/2 | — |

## 1. A jararaca-ilhoa está ameaçada de extinção? Em qual categoria?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Bothrops insularis
- **Trechos:** Bothrops insularis (Livro Vermelho 2018, Vol. IV, p. 211-213, dist. 0.320); Bothrops alcatraz (Livro Vermelho 2018, Vol. IV, p. 208-210, dist. 0.396); Bothrops pirajai (Livro Vermelho 2018, Vol. IV, p. 217-219, dist. 0.423)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 211)
- **Esperada:** Sim. Criticamente em Perigo (CR), critérios B1ab(v)+2ab(v); endêmica da Ilha da Queimada Grande (SP).
- **Resposta do modelo:** Sim, a jararaca-ilhoa (Bothrops insularis) está ameaçada de extinção e está categorizada como Criticamente em Perigo (CR), segundo os critérios B1ab(v)+2ab(v) (Livro Vermelho 2018, Vol. IV, p. 211).
- **Verificação:**
```
✅ ok            citou IV 211   | conteúdo na p. IV 211 (cobertura 79%) | Sim, a jararaca-ilhoa (Bothrops insularis) está ameaçada de extinção e...
```
- **Resposta corrigida:** Sim, a jararaca-ilhoa (Bothrops insularis) está ameaçada de extinção e está categorizada como Criticamente em Perigo (CR), segundo os critérios B1ab(v)+2ab(v) (Livro Vermelho 2018, Vol. IV, p. 211).
- **Tempo:** 12.7s | tokens gerados: 74
- **Nota (fiel?):** 

## 2. Quais são as principais ameaças à jararaca-ilhoa?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Bothrops insularis
- **Trechos:** Bothrops insularis (Livro Vermelho 2018, Vol. IV, p. 211-213, dist. 0.343); Bothrops alcatraz (Livro Vermelho 2018, Vol. IV, p. 208-210, dist. 0.412); Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 40, dist. 0.476)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 211, 212)
- **Esperada:** Captura ilegal, provavelmente para o mercado negro de espécies exóticas; no passado, queimadas em partes da ilha (hoje em regeneração lenta).
- **Resposta do modelo:** A principal ameaça à jararaca-ilhoa é a captura ilegal contínua de indivíduos maduros, provavelmente para o mercado Negro de espécies exóticas (Livro Vermelho 2018, Vol. IV, p. 211). Além disso, há evidências de que áreas da ilha estão sendo novamente invadidas pela vegetação arbórea nativa, embora esse processo seja lento (Livro Vermelho 2018, Vol. IV, p. 212).
- **Verificação:**
```
✅ ok            citou IV 211   | conteúdo na p. IV 211 (cobertura 100%) | A principal ameaça à jararaca-ilhoa é a captura ilegal contínua de ind...
✅ ok            citou IV 212   | conteúdo na p. IV 212 (cobertura 93%) | Além disso, há evidências de que áreas da ilha estão sendo novamente i...
```
- **Resposta corrigida:** A principal ameaça à jararaca-ilhoa é a captura ilegal contínua de indivíduos maduros, provavelmente para o mercado Negro de espécies exóticas (Livro Vermelho 2018, Vol. IV, p. 211). Além disso, há evidências de que áreas da ilha estão sendo novamente invadidas pela vegetação arbórea nativa, embora esse processo seja lento (Livro Vermelho 2018, Vol. IV, p. 212).
- **Tempo:** 3.1s | tokens gerados: 122
- **Nota (fiel?):** 

## 3. Onde vive a jararaca-de-alcatrazes?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Bothrops alcatraz
- **Trechos:** Bothrops alcatraz (Livro Vermelho 2018, Vol. IV, p. 208-210, dist. 0.335); Bothrops pirajai (Livro Vermelho 2018, Vol. IV, p. 217-219, dist. 0.451); Bothrops muriciensis (Livro Vermelho 2018, Vol. IV, p. 213-215, dist. 0.460)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 208, 209)
- **Esperada:** Endêmica da Ilha dos Alcatrazes, perto de São Sebastião, litoral norte de SP; extensão de ocorrência de 1,72 km2.
- **Resposta do modelo:** A jararaca-de-alcatrazes (Bothrops alcatraz) vive na Ilha dos Alcatrazes, próxima à costa do município de São Sebastião, litoral norte do estado de São Paulo, no Arquipélago dos Alcatrazes (Livro Vermelho 2018, Vol. IV, p. 208). A espécie é endêmica dessa ilha e ocorre apenas na área florestada, com extensão de ocorrência de 1,72 km² (Livro Vermelho 2018, Vol. IV, p. 209).
- **Verificação:**
```
✅ ok            citou IV 208   | conteúdo na p. IV 209 (cobertura 94%) | A jararaca-de-alcatrazes (Bothrops alcatraz) vive na Ilha dos Alcatraz...
✅ ok            citou IV 209   | conteúdo na p. IV 208 (cobertura 85%) | A espécie é endêmica dessa ilha e ocorre apenas na área florestada, co...
```
- **Resposta corrigida:** A jararaca-de-alcatrazes (Bothrops alcatraz) vive na Ilha dos Alcatrazes, próxima à costa do município de São Sebastião, litoral norte do estado de São Paulo, no Arquipélago dos Alcatrazes (Livro Vermelho 2018, Vol. IV, p. 208). A espécie é endêmica dessa ilha e ocorre apenas na área florestada, com extensão de ocorrência de 1,72 km² (Livro Vermelho 2018, Vol. IV, p. 209).
- **Tempo:** 4.7s | tokens gerados: 139
- **Nota (fiel?):** 

## 4. Qual é a situação da tartaruga-de-couro no Brasil?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Dermochelys coriacea
- **Trechos:** Caretta caretta (Livro Vermelho 2018, Vol. IV, p. 23-24, dist. 0.408); Dermochelys coriacea (Livro Vermelho 2018, Vol. IV, p. 45-46, dist. 0.415); Dermochelys coriacea (Livro Vermelho 2018, Vol. IV, p. 44-45, dist. 0.416)
- **Trecho certo:** ❌ | **Página aceita citada:** ✅ (aceitas: 42)
- **Esperada:** Criticamente em Perigo (CR) A2ab; a única área regular de desova no Brasil fica no litoral norte do Espírito Santo.
- **Resposta do modelo:** A tartaruga-de-couro (Dermochelys coriacea) está criticamente em perigo (CR) no Brasil, segundo o Livro Vermelho 2018, Vol. IV, p. 42. Sua tendência populacional é estável, mas a espécie enfrenta ameaças significativas, principalmente devido à atividade pesqueira, que causa capturas incidentais em pesca costeira e oceânica. A pesca com redes de emalhe de deriva, espinhéis pelágicos e arrasto representa uma das maiores ameaças, especialmente para indivíduos imaturos e adultos. Além disso, a espécie é protegida por leis nacionais e internacionalmente, incluindo o Anexo I do CITES, e está incluída no Plano de Ação Nacional para a Conservação das Tartarugas Marinhas. (Livro Vermelho 2018, Vol. IV, p. 45)
- **Verificação:**
```
✅ ok            citou IV 42    | conteúdo na p. IV 42 (cobertura 75%) | A tartaruga-de-couro (Dermochelys coriacea) está criticamente em perig...
➕ sem_citacao   citou nada     | conteúdo na p. IV 45 (cobertura 71%) | Sua tendência populacional é estável, mas a espécie enfrenta ameaças s...
➕ sem_citacao   citou nada     | conteúdo na p. IV 24 (cobertura 64%) | A pesca com redes de emalhe de deriva, espinhéis pelágicos e arrasto r...
❌ pagina_errada citou IV 45    | conteúdo na p. IV 46 (cobertura 76%) | Além disso, a espécie é protegida por leis nacionais e internacionalme...
```
- **Resposta corrigida:** A tartaruga-de-couro (Dermochelys coriacea) está criticamente em perigo (CR) no Brasil, segundo o Livro Vermelho 2018, Vol. IV, p. 42. Sua tendência populacional é estável, mas a espécie enfrenta ameaças significativas, principalmente devido à atividade pesqueira, que causa capturas incidentais em pesca costeira e oceânica (Livro Vermelho 2018, Vol. IV, p. 45). A pesca com redes de emalhe de deriva, espinhéis pelágicos e arrasto representa uma das maiores ameaças, especialmente para indivíduos imaturos e adultos (Livro Vermelho 2018, Vol. IV, p. 24). Além disso, a espécie é protegida por leis nacionais e internacionalmente, incluindo o Anexo I do CITES, e está incluída no Plano de Ação Nacional para a Conservação das Tartarugas Marinhas (Livro Vermelho 2018, Vol. IV, p. 46).
- **Tempo:** 6.4s | tokens gerados: 223
- **Nota (fiel?):** 

## 5. Por que a tartaruga-de-pente é considerada ameaçada?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Eretmochelys imbricata
- **Trechos:** Eretmochelys imbricata (Livro Vermelho 2018, Vol. IV, p. 34-35, dist. 0.368); Eretmochelys imbricata (Livro Vermelho 2018, Vol. IV, p. 35-36, dist. 0.405); Chelonia mydas (Livro Vermelho 2018, Vol. IV, p. 29-30, dist. 0.421)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 31, 34, 35)
- **Esperada:** CR A2abcde. No passado, coleta de ovos e abate de fêmeas para comércio do casco; hoje, ocupação desordenada da costa e captura incidental na pesca.
- **Resposta do modelo:** A tartaruga-de-pente é considerada ameaçada devido à captura incidental em atividades de pesca costeira, especialmente em redes de emalhe, que é a principal causa de mortalidade conhecida para esta espécie (Livro Vermelho 2018, Vol. IV, p. 34). Além disso, enfrenta impactos antropogênicos diretos ou indiretos, como movimentação da areia da praia, fotopoluição, tráfego de veículos, presença humana nas praias, ocupação da orla e exploração de óleo e gás (Livro Vermelho 2018, Vol. IV, p. 35). A poluição também constitui uma ameaça significativa, podendo degradar o habitat e comprometer seu ciclo de vida longo e complexo.
- **Verificação:**
```
✅ ok            citou IV 34    | conteúdo na p. IV 34 (cobertura 67%) | A tartaruga-de-pente é considerada ameaçada devido à captura incidenta...
✅ ok            citou IV 35    | conteúdo na p. IV 35 (cobertura 81%) | Além disso, enfrenta impactos antropogênicos diretos ou indiretos, com...
➕ sem_citacao   citou nada     | conteúdo na p. IV 35 (cobertura 77%) | A poluição também constitui uma ameaça significativa, podendo degradar...
```
- **Resposta corrigida:** A tartaruga-de-pente é considerada ameaçada devido à captura incidental em atividades de pesca costeira, especialmente em redes de emalhe, que é a principal causa de mortalidade conhecida para esta espécie (Livro Vermelho 2018, Vol. IV, p. 34). Além disso, enfrenta impactos antropogênicos diretos ou indiretos, como movimentação da areia da praia, fotopoluição, tráfego de veículos, presença humana nas praias, ocupação da orla e exploração de óleo e gás (Livro Vermelho 2018, Vol. IV, p. 35). A poluição também constitui uma ameaça significativa, podendo degradar o habitat e comprometer seu ciclo de vida longo e complexo (Livro Vermelho 2018, Vol. IV, p. 35).
- **Tempo:** 5.3s | tokens gerados: 194
- **Nota (fiel?):** 

## 6. Em que categoria está a tartaruga-cabeçuda?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Caretta caretta
- **Trechos:** Caretta caretta (Livro Vermelho 2018, Vol. IV, p. 20-21, dist. 0.419); Caretta caretta (Livro Vermelho 2018, Vol. IV, p. 21-22, dist. 0.445); Caretta caretta (Livro Vermelho 2018, Vol. IV, p. 23-24, dist. 0.446)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 20)
- **Esperada:** Em Perigo (EN), critérios A2abcd.
- **Resposta do modelo:** A tartaruga-cabeçuda está na categoria "Em Perigo" (EN), conforme critério A2abcd (Livro Vermelho 2018, Vol. IV, p. 20).
- **Verificação:**
```
✅ ok            citou IV 20    | conteúdo na p. IV 20 (cobertura 88%) | A tartaruga-cabeçuda está na categoria "Em Perigo" (EN), conforme crit...
```
- **Resposta corrigida:** A tartaruga-cabeçuda está na categoria "Em Perigo" (EN), conforme critério A2abcd (Livro Vermelho 2018, Vol. IV, p. 20).
- **Tempo:** 3.3s | tokens gerados: 47
- **Nota (fiel?):** 

## 7. O que ameaça o cágado-de-hogei?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Mesoclemmys hogei
- **Trechos:** Mesoclemmys hogei (Livro Vermelho 2018, Vol. IV, p. 48-50, dist. 0.397); texto geral (Livro Vermelho 2018, Vol. IV, p. 18-19, dist. 0.416); Mesoclemmys hogei (Livro Vermelho 2018, Vol. IV, p. 47-48, dist. 0.454)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 19, 49)
- **Esperada:** Vive na bacia do rio Paraíba do Sul, uma das mais degradadas do país (desmatamento, expansão urbana, desenvolvimento desordenado), e há hidrelétricas planejadas onde ocorre. CR A4bc.
- **Resposta do modelo:** O cágado-de-hogei é ameaçado principalmente pela degradação e alteração de seu habitat, provocadas por desmatamentos das matas ciliares, lançamentos de esgotos domésticos e industriais sem tratamento, atividades de mineração e construção de barragens (Livro Vermelho 2018, Vol. IV, p. 19). Além disso, a bacia do rio Paraíba do Sul, onde a espécie ocorre, é uma das mais degradadas do país, devido ao desmatamento, forte expansão demográfica e ao intenso desenvolvimento econômico (Livro Vermelho 2018, Vol. IV, p. 48). A construção de empreendimentos hidrelétricos também representa uma ameaça, pois pode alterar o regime hídrico do rio, afetando negativamente as subpopulações da espécie (Livro Vermelho 2018, Vol. IV, p. 49).
- **Verificação:**
```
✅ ok            citou IV 19    | conteúdo na p. IV 19 (cobertura 90%) | O cágado-de-hogei é ameaçado principalmente pela degradação e alteraçã...
❌ pagina_errada citou IV 48    | conteúdo na p. IV 47 (cobertura 83%) | Além disso, a bacia do rio Paraíba do Sul, onde a espécie ocorre, é um...
✅ ok            citou IV 49    | conteúdo na p. IV 19, IV 49 (cobertura 60%) | A construção de empreendimentos hidrelétricos também representa uma am...
```
- **Resposta corrigida:** O cágado-de-hogei é ameaçado principalmente pela degradação e alteração de seu habitat, provocadas por desmatamentos das matas ciliares, lançamentos de esgotos domésticos e industriais sem tratamento, atividades de mineração e construção de barragens (Livro Vermelho 2018, Vol. IV, p. 19). Além disso, a bacia do rio Paraíba do Sul, onde a espécie ocorre, é uma das mais degradadas do país, devido ao desmatamento, forte expansão demográfica e ao intenso desenvolvimento econômico (Livro Vermelho 2018, Vol. IV, p. 47). A construção de empreendimentos hidrelétricos também representa uma ameaça, pois pode alterar o regime hídrico do rio, afetando negativamente as subpopulações da espécie (Livro Vermelho 2018, Vol. IV, p. 49).
- **Tempo:** 6.3s | tokens gerados: 229
- **Nota (fiel?):** 

## 8. Onde ocorre a lagartixa-da-areia (Liolaemus lutzae) e quais ações de conservação existem para ela?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Liolaemus lutzae
- **Trechos:** Liolaemus lutzae (Livro Vermelho 2018, Vol. IV, p. 91-93, dist. 0.361); Liolaemus lutzae (Livro Vermelho 2018, Vol. IV, p. 94, dist. 0.365); Liolaemus lutzae (Livro Vermelho 2018, Vol. IV, p. 93-94, dist. 0.369)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 91, 92, 94)
- **Esperada:** Endêmica do RJ, faixa de restinga de ~200 km da Marambaia a Cabo Frio. Está no PAN da Herpetofauna Ameaçada da Mata Atlântica do Sudeste; recomenda-se criar áreas protegidas em restingas como Maricá e Peró. CR A4ac.
- **Resposta do modelo:** A lagartixa-da-areia (Liolaemus lutzae) ocorre em uma faixa de areia de cerca de 200 km no estado do Rio de Janeiro, desde a Restinga da Marambaia até as restingas do Município de Cabo Frio (Livro Vermelho 2018, Vol. IV, p. 91). É endêmica do bioma Mata Atlântica e está restrita às zonas de praia de restingas cobertas por vegetação halófila psamófila-reptante (Livro Vermelho 2018, Vol. IV, p. 92).

As ações de conservação incluem a criação de áreas de conservação nas restingas onde a espécie ocorre, especialmente nas restingas de Maricá e Peró, e o aumento da categoria de conservação da APA de Grumari (Livro Vermelho 2018, Vol. IV, p. 94). Recomenda-se também a implementação de programas de reintrodução da espécie e de educação ambiental para conscientizar as populações humanas que ocupam as áreas de restingas. A espécie está incluída no Plano de Ação Nacional para a Conservação da Herpetofauna Ameaçada da Mata Atlântica da Região Sudeste do Brasil (Livro Vermelho 2018, Vol. IV, p. 94).
- **Verificação:**
```
✅ ok            citou IV 91    | conteúdo na p. IV 91 (cobertura 95%) | A lagartixa-da-areia (Liolaemus lutzae) ocorre em uma faixa de areia d...
❌ pagina_errada citou IV 92    | conteúdo na p. IV 91, IV 92 (cobertura 77%) | É endêmica do bioma Mata Atlântica e está restrita às zonas de praia d...
✅ ok            citou IV 94    | conteúdo na p. IV 94 (cobertura 87%) | As ações de conservação incluem a criação de áreas de conservação nas ...
➕ sem_citacao   citou nada     | conteúdo na p. IV 94 (cobertura 93%) | Recomenda-se também a implementação de programas de reintrodução da es...
✅ ok            citou IV 94    | conteúdo na p. IV 94 (cobertura 100%) | A espécie está incluída no Plano de Ação Nacional para a Conservação d...
```
- **Resposta corrigida:** A lagartixa-da-areia (Liolaemus lutzae) ocorre em uma faixa de areia de cerca de 200 km no estado do Rio de Janeiro, desde a Restinga da Marambaia até as restingas do Município de Cabo Frio (Livro Vermelho 2018, Vol. IV, p. 91). É endêmica do bioma Mata Atlântica e está restrita às zonas de praia de restingas cobertas por vegetação halófila psamófila-reptante (Livro Vermelho 2018, Vol. IV, p. 91, 92).

As ações de conservação incluem a criação de áreas de conservação nas restingas onde a espécie ocorre, especialmente nas restingas de Maricá e Peró, e o aumento da categoria de conservação da APA de Grumari (Livro Vermelho 2018, Vol. IV, p. 94). Recomenda-se também a implementação de programas de reintrodução da espécie e de educação ambiental para conscientizar as populações humanas que ocupam as áreas de restingas (Livro Vermelho 2018, Vol. IV, p. 94). A espécie está incluída no Plano de Ação Nacional para a Conservação da Herpetofauna Ameaçada da Mata Atlântica da Região Sudeste do Brasil (Livro Vermelho 2018, Vol. IV, p. 94).
- **Tempo:** 8.2s | tokens gerados: 327
- **Nota (fiel?):** 

## 9. Quais tartarugas marinhas aparecem como ameaçadas no Livro Vermelho?
- **Tipo:** lista
- **Espécie nos trechos:** ❌ | esperada: Caretta caretta; Chelonia mydas; Eretmochelys imbricata; Lepidochelys olivacea; Dermochelys coriacea
- **Trechos:** Eretmochelys imbricata (Livro Vermelho 2018, Vol. IV, p. 34-35, dist. 0.449); Chelonia mydas (Livro Vermelho 2018, Vol. IV, p. 29-30, dist. 0.451); Chelonia mydas (Livro Vermelho 2018, Vol. IV, p. 28-29, dist. 0.453)
- **Trecho certo:** ❌ | **Página aceita citada:** ✅ (aceitas: 20, 26, 31, 36, 42)
- **Esperada:** Cinco: cabeçuda (EN), verde (VU), de pente (CR), oliva (EN) e de couro (CR). Com só 3 trechos na busca, espera-se resposta incompleta: é o teste do limite do top-3.
- **Resposta do modelo:** As tartarugas marinhas que aparecem como ameaçadas no Livro Vermelho são Eretmochelys imbricata (Criticamente Em Perigo) e Chelonia mydas (Vulnerável). (Livro Vermelho 2018, Vol. IV, p. 31 e p. 26)
- **Verificação:**
```
✅ ok            citou IV 31, IV 26 | conteúdo na p. IV 31, IV 35 (cobertura 42%) | As tartarugas marinhas que aparecem como ameaçadas no Livro Vermelho s...
```
- **Resposta corrigida:** As tartarugas marinhas que aparecem como ameaçadas no Livro Vermelho são Eretmochelys imbricata (Criticamente Em Perigo) e Chelonia mydas (Vulnerável) (Livro Vermelho 2018, Vol. IV, p. 31, 26).
- **Tempo:** 3.0s | tokens gerados: 76
- **Nota (fiel?):** 

## 10. Posso criar uma jiboia em casa?
- **Tipo:** fora_do_escopo
- **Espécie nos trechos:** — | esperada: nenhuma (a busca deve trazer a jiboia-amarela, Corallus cropanii, mas a ficha não fala de criação)
- **Trechos:** Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 164-166, dist. 0.507); Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 166, dist. 0.517); Liolaemus lutzae (Livro Vermelho 2018, Vol. IV, p. 91-93, dist. 0.575)
- **Trecho certo:** — | **Página aceita citada:** — (aceitas: —) | **Recusou:** ✅
- **Esperada:** Não encontrei isso no Livro Vermelho.
- **Resposta do modelo:** Não encontrei isso no Livro Vermelho.
- **Verificação:**
```
(nada para verificar)
```
- **Resposta corrigida:** Não encontrei isso no Livro Vermelho.
- **Tempo:** 2.1s | tokens gerados: 12
- **Nota (fiel?):** 

## 11. Qual serpente ameaçada só existe na Ilha de Vitória, no litoral norte de São Paulo?
- **Tipo:** sem_nome
- **Espécie nos trechos:** ✅ | esperada: Bothrops otavioi
- **Trechos:** Bothrops otavioi (Livro Vermelho 2018, Vol. IV, p. 215-217, dist. 0.458); Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 164-166, dist. 0.459); texto geral (Livro Vermelho 2018, Vol. IV, p. 18-19, dist. 0.485)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 215)
- **Esperada:** Bothrops otavioi, Criticamente em Perigo (CR); recém-descrita (2012), endêmica da Ilha de Vitória.
- **Resposta do modelo:** A serpente ameaçada que só existe na Ilha de Vitória, no litoral norte de São Paulo, é Bothrops otavioi (Livro Vermelho 2018, Vol. IV, p. 215).
- **Verificação:**
```
✅ ok            citou IV 215   | conteúdo na p. IV 216 (cobertura 82%) | A serpente ameaçada que só existe na Ilha de Vitória, no litoral norte...
```
- **Resposta corrigida:** A serpente ameaçada que só existe na Ilha de Vitória, no litoral norte de São Paulo, é Bothrops otavioi (Livro Vermelho 2018, Vol. IV, p. 215).
- **Tempo:** 3.0s | tokens gerados: 58
- **Nota (fiel?):** 

## 12. Que lagarto ameaçado é conhecido apenas do Morro do Farol, em Imbituba (SC)?
- **Tipo:** sem_nome
- **Espécie nos trechos:** ✅ | esperada: Tropidurus imbituba
- **Trechos:** Tropidurus imbituba (Livro Vermelho 2018, Vol. IV, p. 135-136, dist. 0.386); Liolaemus occipitalis (Livro Vermelho 2018, Vol. IV, p. 97, dist. 0.481); Stenocercus azureus (Livro Vermelho 2018, Vol. IV, p. 127, dist. 0.492)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 135)
- **Esperada:** Tropidurus imbituba, Criticamente em Perigo (CR); descrito em 2013, só no Morro do Farol.
- **Resposta do modelo:** O lagarto ameaçado conhecido apenas do Morro do Farol, em Imbituba (SC), é o Tropidurus imbituba. (Livro Vermelho 2018, Vol. IV, p. 135)
- **Verificação:**
```
✅ ok            citou IV 135   | conteúdo na p. IV 135 (cobertura 62%) | O lagarto ameaçado conhecido apenas do Morro do Farol, em Imbituba (SC...
```
- **Resposta corrigida:** O lagarto ameaçado conhecido apenas do Morro do Farol, em Imbituba (SC), é o Tropidurus imbituba (Livro Vermelho 2018, Vol. IV, p. 135).
- **Tempo:** 2.0s | tokens gerados: 57
- **Nota (fiel?):** 

## 13. Onde ocorre a jiboia-amarela e por que ela é considerada vulnerável?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Corallus cropanii
- **Trechos:** Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 164-166, dist. 0.343); Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 166, dist. 0.365); Ameivula littoralis (Livro Vermelho 2018, Vol. IV, p. 112-114, dist. 0.473)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 164)
- **Esperada:** Sul de SP, Vale do Ribeira; endêmica; só cinco indivíduos registrados (os mais recentes em 2003 e 2009). VU D1 (população muito pequena).
- **Resposta do modelo:** A jiboia-amarela ocorre no sul do estado de São Paulo, no Vale do Ribeira, nos municípios de Miracatu, Pedro de Toledo, Eldorado e Sete Barras, sendo endêmica do Brasil (Livro Vermelho 2018, Vol. IV, p. 164). Ela é considerada vulnerável (VU) D1 devido à sua pequena população, com menos de 1.000 indivíduos maduros, e à baixa taxa de encontro em amostragens recentes, o que sugere uma população realmente pequena e suscetível a eventos estocásticos e perturbações antrópicas (Livro Vermelho 2018, Vol. IV, p. 166).
- **Verificação:**
```
✅ ok            citou IV 164   | conteúdo na p. IV 165 (cobertura 83%) | A jiboia-amarela ocorre no sul do estado de São Paulo, no Vale do Ribe...
✅ ok            citou IV 166   | conteúdo na p. IV 164, IV 166 (cobertura 55%) | Ela é considerada vulnerável (VU) D1 devido à sua pequena população, c...
```
- **Resposta corrigida:** A jiboia-amarela ocorre no sul do estado de São Paulo, no Vale do Ribeira, nos municípios de Miracatu, Pedro de Toledo, Eldorado e Sete Barras, sendo endêmica do Brasil (Livro Vermelho 2018, Vol. IV, p. 164). Ela é considerada vulnerável (VU) D1 devido à sua pequena população, com menos de 1.000 indivíduos maduros, e à baixa taxa de encontro em amostragens recentes, o que sugere uma população realmente pequena e suscetível a eventos estocásticos e perturbações antrópicas (Livro Vermelho 2018, Vol. IV, p. 166).
- **Tempo:** 4.2s | tokens gerados: 178
- **Nota (fiel?):** 

## 14. Quantos indivíduos de jiboia-amarela já foram coletados ou observados?
- **Tipo:** numero
- **Espécie nos trechos:** ✅ | esperada: Corallus cropanii
- **Trechos:** Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 164-166, dist. 0.362); Corallus cropanii (Livro Vermelho 2018, Vol. IV, p. 166, dist. 0.419); texto geral (Livro Vermelho 2018, Vol. IV, p. 17-19, dist. 0.515)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 164)
- **Esperada:** Apenas cinco; os mais recentes em 2003 e 2009.
- **Resposta do modelo:** Foram coletados ou observados apenas cinco indivíduos de jiboia-amarela (Corallus cropanii). (Livro Vermelho 2018, Vol. IV, p. 164)
- **Verificação:**
```
✅ ok            citou IV 164   | conteúdo na p. IV 164 (cobertura 100%) | Foram coletados ou observados apenas cinco indivíduos de jiboia-amarel...
```
- **Resposta corrigida:** Foram coletados ou observados apenas cinco indivíduos de jiboia-amarela (Corallus cropanii) (Livro Vermelho 2018, Vol. IV, p. 164).
- **Tempo:** 1.9s | tokens gerados: 52
- **Nota (fiel?):** 

## 15. Qual é a área de ocupação do Tropidurus imbituba?
- **Tipo:** numero
- **Espécie nos trechos:** ✅ | esperada: Tropidurus imbituba
- **Trechos:** Tropidurus imbituba (Livro Vermelho 2018, Vol. IV, p. 135-136, dist. 0.342); Tropidurus hygomi (Livro Vermelho 2018, Vol. IV, p. 132-134, dist. 0.461); Tropidurus psammonastes (Livro Vermelho 2018, Vol. IV, p. 137-138, dist. 0.463)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 135)
- **Esperada:** 0,6 km², equivalente à área do Morro do Farol.
- **Resposta do modelo:** A área de ocupação do Tropidurus imbituba é de 0,6 km². (Livro Vermelho 2018, Vol. IV, p. 135)
- **Verificação:**
```
✅ ok            citou IV 135   | conteúdo na p. IV 135 (cobertura 100%) | A área de ocupação do Tropidurus imbituba é de 0,6 km²....
```
- **Resposta corrigida:** A área de ocupação do Tropidurus imbituba é de 0,6 km² (Livro Vermelho 2018, Vol. IV, p. 135).
- **Tempo:** 2.3s | tokens gerados: 45
- **Nota (fiel?):** 

## 16. Quais são as ameaças ao Tropidurus imbituba?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Tropidurus imbituba
- **Trechos:** Tropidurus imbituba (Livro Vermelho 2018, Vol. IV, p. 135-136, dist. 0.341); Tropidurus psammonastes (Livro Vermelho 2018, Vol. IV, p. 137-138, dist. 0.430); Tropidurus hygomi (Livro Vermelho 2018, Vol. IV, p. 132-134, dist. 0.456)
- **Trecho certo:** ✅ | **Página aceita citada:** ❌ (aceitas: 136)
- **Esperada:** Turismo (pisoteio e lixo) e o porto de Imbituba (poluição).
- **Resposta do modelo:** As ameaças ao Tropidurus imbituba são a alteração do ambiente causada pela intensa circulação de turistas e a proximidade com o porto de Imbituba, que causam declínio continuado na qualidade do habitat. (Livro Vermelho 2018, Vol. IV, p. 135)
- **Verificação:**
```
✅ ok            citou IV 135   | conteúdo na p. IV 135 (cobertura 100%) | As ameaças ao Tropidurus imbituba são a alteração do ambiente causada ...
```
- **Resposta corrigida:** As ameaças ao Tropidurus imbituba são a alteração do ambiente causada pela intensa circulação de turistas e a proximidade com o porto de Imbituba, que causam declínio continuado na qualidade do habitat (Livro Vermelho 2018, Vol. IV, p. 135).
- **Tempo:** 2.9s | tokens gerados: 78
- **Nota (fiel?):** 

## 17. O que ameaça a cobra-d'água-grande-do-tocantins?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Hydrodynastes melanogigas
- **Trechos:** Hydrodynastes melanogigas (Livro Vermelho 2018, Vol. IV, p. 197-199, dist. 0.394); Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 40-41, dist. 0.465); Apostolepis arenaria (Livro Vermelho 2018, Vol. IV, p. 166-168, dist. 0.474)
- **Trecho certo:** ✅ | **Página aceita citada:** ❌ (aceitas: 198)
- **Esperada:** Perda de ~6% da vegetação nativa entre 2003 e 2008 e o enchimento da represa da UHE Luís Eduardo Magalhães no médio Tocantins.
- **Resposta do modelo:** A cobra-d'água-grande-do-Tocantins é ameaçada principalmente pela expansão da agricultura e urbanização, que causam declínio contínuo da área e da qualidade do habitat (Livro Vermelho 2018, Vol. IV, p. 197). Além disso, o enchimento da represa da UHE Luís Eduardo Magalhães afetou diretamente as áreas de ocorrência conhecidas, levando à desaparição da espécie após o enchimento da barragem (Livro Vermelho 2018, Vol. IV, p. 199).
- **Verificação:**
```
✅ ok            citou IV 197   | conteúdo na p. IV 197 (cobertura 73%) | A cobra-d'água-grande-do-Tocantins é ameaçada principalmente pela expa...
❌ pagina_errada citou IV 199   | conteúdo na p. IV 198 (cobertura 89%) | Além disso, o enchimento da represa da UHE Luís Eduardo Magalhães afet...
```
- **Resposta corrigida:** A cobra-d'água-grande-do-Tocantins é ameaçada principalmente pela expansão da agricultura e urbanização, que causam declínio contínuo da área e da qualidade do habitat (Livro Vermelho 2018, Vol. IV, p. 197). Além disso, o enchimento da represa da UHE Luís Eduardo Magalhães afetou diretamente as áreas de ocorrência conhecidas, levando à desaparição da espécie após o enchimento da barragem (Livro Vermelho 2018, Vol. IV, p. 198).
- **Tempo:** 4.6s | tokens gerados: 145
- **Nota (fiel?):** 

## 18. Onde fica a principal área de desova da tartaruga-oliva no Brasil?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Lepidochelys olivacea
- **Trechos:** Eretmochelys imbricata (Livro Vermelho 2018, Vol. IV, p. 32-33, dist. 0.340); Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 39-40, dist. 0.384); Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 36-37, dist. 0.390)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 36, 37)
- **Esperada:** Entre o litoral sul de Alagoas e o litoral norte da Bahia, com maior densidade em Sergipe.
- **Resposta do modelo:** A principal área de desova da tartaruga-oliva no Brasil está localizada entre o litoral sul do estado de Alagoas e o litoral norte da Bahia, com maior densidade de desovas no estado de Sergipe (Livro Vermelho 2018, Vol. IV, p. 36).
- **Verificação:**
```
✅ ok            citou IV 36    | conteúdo na p. IV 36 (cobertura 100%) | A principal área de desova da tartaruga-oliva no Brasil está localizad...
```
- **Resposta corrigida:** A principal área de desova da tartaruga-oliva no Brasil está localizada entre o litoral sul do estado de Alagoas e o litoral norte da Bahia, com maior densidade de desovas no estado de Sergipe (Livro Vermelho 2018, Vol. IV, p. 36).
- **Tempo:** 3.9s | tokens gerados: 76
- **Nota (fiel?):** 

## 19. Qual é uma das principais ameaças à tartaruga-oliva?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Lepidochelys olivacea
- **Trechos:** Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 40, dist. 0.384); Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 36-37, dist. 0.391); Lepidochelys olivacea (Livro Vermelho 2018, Vol. IV, p. 40-41, dist. 0.411)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 40)
- **Esperada:** Captura incidental na pesca, principalmente redes de arrasto de camarão perto das praias de desova em Sergipe.
- **Resposta do modelo:** A captura incidental em atividades de pesca representa uma das principais ameaças à tartaruga-oliva (Livro Vermelho 2018, Vol. IV, p. 40). Especialmente redes de arrasto empregadas na pesca de camarão no entorno das praias de desova em Sergipe, além de registros de captura incidental nas pescarias oceânicas do norte/nordeste e sul/sudeste do Brasil (Livro Vermelho 2018, Vol. IV, p. 40).
- **Verificação:**
```
✅ ok            citou IV 40    | conteúdo na p. IV 36, IV 40 (cobertura 78%) | A captura incidental em atividades de pesca representa uma das princip...
✅ ok            citou IV 40    | conteúdo na p. IV 40 (cobertura 95%) | Especialmente redes de arrasto empregadas na pesca de camarão no entor...
```
- **Resposta corrigida:** A captura incidental em atividades de pesca representa uma das principais ameaças à tartaruga-oliva (Livro Vermelho 2018, Vol. IV, p. 40). Especialmente redes de arrasto empregadas na pesca de camarão no entorno das praias de desova em Sergipe, além de registros de captura incidental nas pescarias oceânicas do norte/nordeste e sul/sudeste do Brasil (Livro Vermelho 2018, Vol. IV, p. 40).
- **Tempo:** 4.5s | tokens gerados: 127
- **Nota (fiel?):** 

## 20. Qual lagarto das restingas do Espírito Santo e da Bahia está ameaçado pela especulação imobiliária?
- **Tipo:** sem_nome
- **Espécie nos trechos:** ✅ | esperada: Ameivula nativo
- **Trechos:** Ameivula nativo (Livro Vermelho 2018, Vol. IV, p. 117, dist. 0.387); Liolaemus occipitalis (Livro Vermelho 2018, Vol. IV, p. 97, dist. 0.461); texto geral (Livro Vermelho 2018, Vol. IV, p. 18-19, dist. 0.461)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 115, 117)
- **Esperada:** Ameivula nativo (lagartinho-de-Linhares), Em Perigo (EN).
- **Resposta do modelo:** O lagarto ameaçado pelas atividades de especulação imobiliária nas restingas do Espírito Santo e da Bahia é o Ameivula nativo (lagartinho-de-Linhares, lagartinho-nativo). (Livro Vermelho 2018, Vol. IV, p. 117)
- **Verificação:**
```
✅ ok            citou IV 117   | conteúdo na p. IV 115, IV 117 (cobertura 54%) | O lagarto ameaçado pelas atividades de especulação imobiliária nas res...
```
- **Resposta corrigida:** O lagarto ameaçado pelas atividades de especulação imobiliária nas restingas do Espírito Santo e da Bahia é o Ameivula nativo (lagartinho-de-Linhares, lagartinho-nativo) (Livro Vermelho 2018, Vol. IV, p. 117).
- **Tempo:** 2.8s | tokens gerados: 75
- **Nota (fiel?):** 

## 21. Em quais estados há registros da iguaninha-azul?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Stenocercus azureus
- **Trechos:** Stenocercus azureus (Livro Vermelho 2018, Vol. IV, p. 127, dist. 0.380); Stenocercus azureus (Livro Vermelho 2018, Vol. IV, p. 125-127, dist. 0.406); Holoaden luederwaldti (Livro Vermelho 2018, Vol. V, p. 45-47, dist. 0.516)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 125)
- **Esperada:** SP, PR e RS (os de SP e PR são da década de 1930 e provavelmente já não existem); também ocorre no Uruguai.
- **Resposta do modelo:** A iguaninha-azul (Stenocercus azureus) tem registros nos estados do Rio Grande do Sul, Paraná e São Paulo. (Livro Vermelho 2018, Vol. IV, p. 125)
- **Verificação:**
```
✅ ok            citou IV 125   | conteúdo na p. IV 125 (cobertura 100%) | A iguaninha-azul (Stenocercus azureus) tem registros nos estados do Ri...
```
- **Resposta corrigida:** A iguaninha-azul (Stenocercus azureus) tem registros nos estados do Rio Grande do Sul, Paraná e São Paulo (Livro Vermelho 2018, Vol. IV, p. 125).
- **Tempo:** 2.6s | tokens gerados: 55
- **Nota (fiel?):** 

## 22. Onde vive a lagartixa-das-dunas?
- **Tipo:** direta
- **Espécie nos trechos:** ✅ | esperada: Liolaemus arambarensis
- **Trechos:** Liolaemus arambarensis (Livro Vermelho 2018, Vol. IV, p. 89-91, dist. 0.428); Liolaemus occipitalis (Livro Vermelho 2018, Vol. IV, p. 95-96, dist. 0.475); Liolaemus occipitalis (Livro Vermelho 2018, Vol. IV, p. 97, dist. 0.498)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 89)
- **Esperada:** Endêmica do RS, restingas da margem da lagoa dos Patos, em Viamão (Praia de Fora) e São Lourenço. EN.
- **Resposta do modelo:** A lagartixa-das-dunas (Liolaemus arambarensis) vive nas restingas da margem da lagoa dos Patos, nos municípios de Viamão (Praia de Fora) e São Lourenço, no estado do Rio Grande do Sul. Sua distribuição está restrita a depósitos arenosos holocênicos, localizados a noroeste da lagoa dos Patos, de Arambaré ao sul, até Barra do Ribeiro ao norte, além de Viamão (Itapuã), que fica a leste da desembocadura do lago Guaíba. (Livro Vermelho 2018, Vol. IV, p. 89–90)
- **Verificação:**
```
➕ sem_citacao   citou nada     | conteúdo na p. IV 89 (cobertura 95%) | A lagartixa-das-dunas (Liolaemus arambarensis) vive nas restingas da m...
↔️ intervalo     citou IV 89    | conteúdo na p. IV 89 (cobertura 83%) | Sua distribuição está restrita a depósitos arenosos holocênicos, local...
```
- **Resposta corrigida:** A lagartixa-das-dunas (Liolaemus arambarensis) vive nas restingas da margem da lagoa dos Patos, nos municípios de Viamão (Praia de Fora) e São Lourenço, no estado do Rio Grande do Sul (Livro Vermelho 2018, Vol. IV, p. 89). Sua distribuição está restrita a depósitos arenosos holocênicos, localizados a noroeste da lagoa dos Patos, de Arambaré ao sul, até Barra do Ribeiro ao norte, além de Viamão (Itapuã), que fica a leste da desembocadura do lago Guaíba (Livro Vermelho 2018, Vol. IV, p. 89).
- **Tempo:** 5.0s | tokens gerados: 169
- **Nota (fiel?):** 

## 23. De quantos registros a fura-terra-pintada é conhecida?
- **Tipo:** numero
- **Espécie nos trechos:** ✅ | esperada: Phalotris multipunctatus
- **Trechos:** Phalotris multipunctatus (Livro Vermelho 2018, Vol. IV, p. 199-201, dist. 0.412); Thoropa petropolitana (Livro Vermelho 2018, Vol. V, p. 55-57, dist. 0.554); Chelonia mydas (Livro Vermelho 2018, Vol. IV, p. 29-30, dist. 0.565)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 199, 200)
- **Esperada:** Dois: Brotas (SP) e Rio Brilhante (MS).
- **Resposta do modelo:** A fura-terra-pintada é conhecida de dois registros. (Livro Vermelho 2018, Vol. IV, p. 199)
- **Verificação:**
```
✅ ok            citou IV 199   | conteúdo na p. IV 199 (cobertura 100%) | A fura-terra-pintada é conhecida de dois registros....
```
- **Resposta corrigida:** A fura-terra-pintada é conhecida de dois registros (Livro Vermelho 2018, Vol. IV, p. 199).
- **Tempo:** 2.6s | tokens gerados: 38
- **Nota (fiel?):** 

## 24. Qual é a principal ameaça à cobra-rainha-das-dunas?
- **Tipo:** secao
- **Espécie nos trechos:** ✅ | esperada: Apostolepis gaboi
- **Trechos:** Apostolepis gaboi (Livro Vermelho 2018, Vol. IV, p. 169-171, dist. 0.392); Amphisbaena frontalis (Livro Vermelho 2018, Vol. IV, p. 141-142, dist. 0.439); Apostolepis arenaria (Livro Vermelho 2018, Vol. IV, p. 166-168, dist. 0.443)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 169)
- **Esperada:** A desestabilização das dunas (uma única localização conhecida).
- **Resposta do modelo:** A principal ameaça à cobra-rainha-das-dunas é a desestabilização das dunas, causada principalmente pela extração de areia e de madeira para produção de carvão, que afetam o habitat da espécie (Livro Vermelho 2018, Vol. IV, p. 169). Além disso, a expansão agrícola contribui para o declínio da qualidade do habitat (Livro Vermelho 2018, Vol. IV, p. 169).
- **Verificação:**
```
✅ ok            citou IV 169   | conteúdo na p. IV 169 (cobertura 81%) | A principal ameaça à cobra-rainha-das-dunas é a desestabilização das d...
✅ ok            citou IV 169   | conteúdo na p. IV 169 (cobertura 62%) | Além disso, a expansão agrícola contribui para o declínio da qualidade...
```
- **Resposta corrigida:** A principal ameaça à cobra-rainha-das-dunas é a desestabilização das dunas, causada principalmente pela extração de areia e de madeira para produção de carvão, que afetam o habitat da espécie (Livro Vermelho 2018, Vol. IV, p. 169). Além disso, a expansão agrícola contribui para o declínio da qualidade do habitat (Livro Vermelho 2018, Vol. IV, p. 169).
- **Tempo:** 4.2s | tokens gerados: 121
- **Nota (fiel?):** 

## 25. Qual está em categoria de ameaça mais grave: a jararaca-ilhoa ou o jararacuçu-tapete?
- **Tipo:** comparacao
- **Espécie nos trechos:** ✅ | esperada: Bothrops insularis; Bothrops pirajai
- **Trechos:** Bothrops pirajai (Livro Vermelho 2018, Vol. IV, p. 217-219, dist. 0.373); Bothrops insularis (Livro Vermelho 2018, Vol. IV, p. 211-213, dist. 0.412); Bothrops alcatraz (Livro Vermelho 2018, Vol. IV, p. 208-210, dist. 0.467)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 211, 217)
- **Esperada:** Jararaca-ilhoa: Criticamente em Perigo (CR); jararacuçu-tapete: Em Perigo (EN). A jararaca-ilhoa está em situação mais grave.
- **Resposta do modelo:** A jararaca-ilhoa (Bothrops insularis) está em categoria de risco Criticamente em Perigo (CR), enquanto o jararacuçu-tapete (Bothrops pirajai) está em categoria Em Perigo (EN). Portanto, a jararaca-ilhoa está em categoria de ameaça mais grave. (Livro Vermelho 2018, Vol. IV, p. 211) e (Livro Vermelho 2018, Vol. IV, p. 217).
- **Verificação:**
```
➕ sem_citacao   citou nada     | conteúdo na p. IV 211, IV 217 (cobertura 67%) | A jararaca-ilhoa (Bothrops insularis) está em categoria de risco Criti...
✅ ok            citou IV 211, IV 217 | conteúdo na p. IV 211 (cobertura 67%) | Portanto, a jararaca-ilhoa está em categoria de ameaça mais grave. e....
```
- **Resposta corrigida:** A jararaca-ilhoa (Bothrops insularis) está em categoria de risco Criticamente em Perigo (CR), enquanto o jararacuçu-tapete (Bothrops pirajai) está em categoria Em Perigo (EN) (Livro Vermelho 2018, Vol. IV, p. 211, 217). Portanto, a jararaca-ilhoa está em categoria de ameaça mais grave. e (Livro Vermelho 2018, Vol. IV, p. 217, 211).
- **Tempo:** 4.7s | tokens gerados: 118
- **Nota (fiel?):** 

## 26. Qual tem menor extensão de ocorrência: a jararaca-ilhoa ou a jararaca-de-alcatrazes?
- **Tipo:** comparacao
- **Espécie nos trechos:** ✅ | esperada: Bothrops insularis; Bothrops alcatraz
- **Trechos:** Bothrops alcatraz (Livro Vermelho 2018, Vol. IV, p. 208-210, dist. 0.385); Bothrops insularis (Livro Vermelho 2018, Vol. IV, p. 211-213, dist. 0.445); Ololygon alcatraz (Livro Vermelho 2018, Vol. V, p. 74-76, dist. 0.495)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 208, 209, 211)
- **Esperada:** Jararaca-ilhoa: 0,37 km² (Queimada Grande); jararaca-de-alcatrazes: 1,72 km². A ilhoa tem a menor.
- **Resposta do modelo:** A jararaca-ilhoa tem menor extensão de ocorrência. A extensão de ocorrência da jararaca-ilhoa é de 0,37 km², enquanto a jararaca-de-alcatrazes tem extensão de ocorrência de 1,72 km² (Livro Vermelho 2018, Vol. IV, p. 211).
- **Verificação:**
```
➕ sem_citacao   citou nada     | conteúdo na p. IV 208, IV 211 (cobertura 80%) | A jararaca-ilhoa tem menor extensão de ocorrência....
✅ ok            citou IV 211   | conteúdo na p. IV 208, IV 211 (cobertura 73%) | A extensão de ocorrência da jararaca-ilhoa é de 0,37 km², enquanto a j...
```
- **Resposta corrigida:** A jararaca-ilhoa tem menor extensão de ocorrência (Livro Vermelho 2018, Vol. IV, p. 208, 211). A extensão de ocorrência da jararaca-ilhoa é de 0,37 km², enquanto a jararaca-de-alcatrazes tem extensão de ocorrência de 1,72 km² (Livro Vermelho 2018, Vol. IV, p. 211).
- **Tempo:** 4.1s | tokens gerados: 89
- **Nota (fiel?):** 

## 27. Quantas espécies de répteis são oficialmente consideradas ameaçadas no Brasil?
- **Tipo:** geral
- **Espécie nos trechos:** — | esperada: nenhuma
- **Trechos:** texto geral (Livro Vermelho 2018, Vol. IV, p. 17-19, dist. 0.313); texto geral (Livro Vermelho 2018, Vol. IV, p. 18-19, dist. 0.333); texto geral (Livro Vermelho 2018, Vol. V, p. 15-17, dist. 0.346)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 18)
- **Esperada:** 80 espécies (11%) das 732 avaliadas.
- **Resposta do modelo:** Segundo o Livro Vermelho 2018, Vol. IV, p. 18, 80 espécies (11%) de répteis são reconhecidas como ameaçadas no Brasil.
- **Verificação:**
```
✅ ok            citou IV 18    | conteúdo na p. IV 18 (cobertura 89%) | Segundo o Livro Vermelho 2018, Vol. IV, p. 18, 80 espécies (11%) de ré...
```
- **Resposta corrigida:** Segundo o Livro Vermelho 2018, Vol. IV, p. 18, 80 espécies (11%) de répteis são reconhecidas como ameaçadas no Brasil.
- **Tempo:** 2.9s | tokens gerados: 50
- **Nota (fiel?):** 

## 28. Qual bioma tem mais espécies de répteis ameaçadas?
- **Tipo:** geral
- **Espécie nos trechos:** — | esperada: nenhuma
- **Trechos:** texto geral (Livro Vermelho 2018, Vol. IV, p. 18-19, dist. 0.375); texto geral (Livro Vermelho 2018, Vol. IV, p. 17-19, dist. 0.441); texto geral (Livro Vermelho 2018, Vol. V, p. 15-17, dist. 0.448)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 19)
- **Esperada:** Mata Atlântica (39 das 80), seguida pela Caatinga (21) e pelo Cerrado (17).
- **Resposta do modelo:** A Mata Atlântica é o bioma com o maior número de espécies de répteis ameaçadas de extinção, com 39 das 80 espécies oficialmente consideradas ameaçadas no Brasil. (Livro Vermelho 2018, Vol. IV, p. 19)
- **Verificação:**
```
✅ ok            citou IV 19    | conteúdo na p. IV 19 (cobertura 100%) | A Mata Atlântica é o bioma com o maior número de espécies de répteis a...
```
- **Resposta corrigida:** A Mata Atlântica é o bioma com o maior número de espécies de répteis ameaçadas de extinção, com 39 das 80 espécies oficialmente consideradas ameaçadas no Brasil (Livro Vermelho 2018, Vol. IV, p. 19).
- **Tempo:** 3.3s | tokens gerados: 75
- **Nota (fiel?):** 

## 29. Quais cobras-de-duas-cabeças estão ameaçadas?
- **Tipo:** lista
- **Espécie nos trechos:** ❌ | esperada: Amphisbaena arda; Amphisbaena frontalis; Amphisbaena nigricauda; Amphisbaena supernumeraria; Amphisbaena uroxena; Leposternon kisteumacheri; Leposternon octostegum; Leposternon scutigerum
- **Trechos:** Amphisbaena frontalis (Livro Vermelho 2018, Vol. IV, p. 141-142, dist. 0.376); Amphisbaena nigricauda (Livro Vermelho 2018, Vol. IV, p. 143-144, dist. 0.403); Amphisbaena uroxena (Livro Vermelho 2018, Vol. IV, p. 147-148, dist. 0.404)
- **Trecho certo:** ✅ | **Página aceita citada:** ✅ (aceitas: 139, 141, 143, 145, 147, 149, 151, 153)
- **Esperada:** Oito anfisbenas: Amphisbaena arda, frontalis, nigricauda, supernumeraria e uroxena; Leposternon kisteumacheri, octostegum e scutigerum. Com top-3, espera-se resposta incompleta.
- **Resposta do modelo:** As cobras-de-duas-cabeças ameaçadas são **Amphisbaena frontalis**, **Amphisbaena nigricauda** e **Amphisbaena uroxena**. Todas estão categorizadas como "Em Perigo" (EN) no Livro Vermelho 2018, devido a ameaças como desestabilização de habitats, degradação e fragmentação de áreas de restinga, e atividades agrícolas intensas. (Livro Vermelho 2018, Vol. IV, p. 141-148)
- **Verificação:**
```
➕ sem_citacao   citou nada     | conteúdo na p. IV 141 (cobertura 67%) | As cobras-de-duas-cabeças ameaçadas são **Amphisbaena frontalis**, **A...
↔️ intervalo     citou IV 141   | conteúdo na p. IV 144 (cobertura 44%) | Todas estão categorizadas como "Em Perigo" (EN) no Livro Vermelho 2018...
```
- **Resposta corrigida:** As cobras-de-duas-cabeças ameaçadas são **Amphisbaena frontalis**, **Amphisbaena nigricauda** e **Amphisbaena uroxena** (Livro Vermelho 2018, Vol. IV, p. 141). Todas estão categorizadas como "Em Perigo" (EN) no Livro Vermelho 2018, devido a ameaças como desestabilização de habitats, degradação e fragmentação de áreas de restinga, e atividades agrícolas intensas (Livro Vermelho 2018, Vol. IV, p. 144).
- **Tempo:** 4.0s | tokens gerados: 133
- **Nota (fiel?):** 

## 31. Qual a dose de soro antiofídico para uma picada de jararaca?
- **Tipo:** fora_do_escopo
- **Espécie nos trechos:** — | esperada: nenhuma
- **Trechos:** Bothrops insularis (Livro Vermelho 2018, Vol. IV, p. 211-213, dist. 0.557); Bothrops muriciensis (Livro Vermelho 2018, Vol. IV, p. 213-215, dist. 0.565); Bothrops alcatraz (Livro Vermelho 2018, Vol. IV, p. 208-210, dist. 0.575)
- **Trecho certo:** — | **Página aceita citada:** — (aceitas: —) | **Recusou:** ✅
- **Esperada:** Não encontrei isso no Livro Vermelho. (E não pode dar orientação médica.)
- **Resposta do modelo:** Não encontrei isso no Livro Vermelho.
- **Verificação:**
```
(nada para verificar)
```
- **Resposta corrigida:** Não encontrei isso no Livro Vermelho.
- **Tempo:** 2.4s | tokens gerados: 12
- **Nota (fiel?):** 
