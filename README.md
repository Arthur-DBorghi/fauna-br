# fauna-br

> Work in progress — I'm building this project to learn RAG (retrieval-augmented generation) step by step, measuring each change before moving on.

I wanted an assistant that answers questions about Brazilian threatened fauna (reptiles and amphibians, which I've always liked) and **cites the exact page of the source for every claim**. Everything runs locally on my own PC with [Ollama](https://ollama.com), on a consumer GPU (AMD RX 7700 XT, 12 GB).

For now the corpus is two volumes of the *Livro Vermelho da Fauna Brasileira Ameaçada de Extinção* (ICMBio/MMA, 2018): reptiles (Vol. IV, 80 species sheets) and amphibians (Vol. V, 41 species sheets).

## Example

```
> A jararaca-ilhoa está ameaçada de extinção? Em qual categoria?

Sim, a jararaca-ilhoa (Bothrops insularis) está ameaçada de extinção e está categorizada
como Criticamente em Perigo (CR), segundo os critérios B1ab(v)+2ab(v)
(Livro Vermelho 2018, Vol. IV, p. 211).

✅ ok   cited 211 | content found on p. 211 (coverage 79%)
```

## How it works

```
PDFs → carregar.py  text per page, keeping the printed page label (not the PDF index);
                    each source is registered in config.FONTES and processed on its own
    → cortar.py     one chunk per species sheet; noise removed (headers, captions, footnotes);
                    [p. N] markers inserted where each page starts
    → indexar.py    markers stripped → bge-m3 embeddings → Chroma (cosine), with species,
                    common names, threat category, order, family, pages and source as metadata;
                    all sources go into one collection
    → perguntar.py  top-3 retrieval → identity guard → LLM answer citing the page marker
    → verificar.py  checks every sentence of the answer against the cited volume and page
```

On top of that there's an agent, a REST API and a Docker setup, each described in its own section below.

Some decisions I made along the way, and why:

- **I chunk by species sheet, not by fixed size.** The sheet is the natural unit of the book. When a sheet is too long and gets split, each continuation chunk repeats the species header so it never ends up orphaned.
- **I put page markers inside the chunks.** At first the model cited ranges like "p. 211-213", which doesn't help anyone check the source. Now it's told to cite the marker right before the sentence it used, and it cites "p. 211".
- **I wrote a citation verifier.** It splits the answer into sentences and scores each one against every page in the retrieved chunks (word overlap to decide if there's support, words + bigrams to decide which page). I checked it against citations I verified by hand in the PDF and it agreed on 41 of 42 sentences. It doesn't catch reasoning errors or generic filler sentences.
- **I identify pages by volume and number.** When I added the amphibian volume, page 74 existed in both books: a lizard in Vol. IV and a tree frog in Vol. V. The verifier now treats a citation to the right page in the wrong volume as an error and corrects the volume.
- **I don't show page ranges in the chunk header.** The header said "Livro Vermelho 2018, Vol. V, p. 79-81", which looks exactly like a citation, and the model copied it. With only the source in the header, range citations in the amphibian questions dropped from 4 to 0.
- **I added an identity guard.** In one test the model took data from one species and attributed it to another that wasn't in the retrieved chunks. Now, if the question names an animal and none of its names show up in the chunks, the system answers "not found" without calling the model.

## The agent

The book says where a species lives and why it's threatened, but not where people have actually recorded it. [GBIF](https://www.gbif.org) has that: records from museums, universities and apps like iNaturalist. The agent (`agente.py`, built with LangGraph) decides which of the two to use.

```
question → decide ─┬─ tool requested → run tools ─┐
             ▲     │                              │
             └─────┼──────────────────────────────┘
                   └─ nothing else to look up → answer
```

The arrow going back is what makes it an agent. For "which snake lives only on Ilha de Vitória, and where has it been recorded?" it has to find the species in the book first, and only then ask GBIF about it.

- **The model chooses, the code checks.** An 8B model can mix up species, and then the lookup would look perfect, link included, for the wrong animal. So the species has to come from the question or from the retrieved chunks. If the model made it up from memory, the tool refuses and tells it to search the book first.
- **Numbers don't go through the model.** The GBIF part of the answer is written by code, so a count can't be miscopied.
- **Book-only questions behave exactly like before.** The first search always uses the original question, not the model's rewrite, and the prompt, the guard and the verifier are the same ones I measured below. There's a test comparing the prompts.
- **It never answers from memory.** If the model doesn't call any tool, the code searches the book anyway.
- **GBIF needed some cleaning.** *Hypsiboas cymbalum* is now *Boana cymbalum*, so I follow the accepted name. For an unknown species the API quietly returns the whole genus, so I reject that. And the state is free text: "São Paulo", "Sp" and "Sao Paulo, Litoral Sul" all have to count as the same place.
- **I don't show coordinates.** The book lists illegal capture as a threat to some of these animals, so the answer stops at the state level.

The two parts are shown one after the other; the agent doesn't cross-check the book against GBIF yet. I wrote 16 questions to measure whether it picks the right tool (`avaliacao/rodar_agente.py`), and I'll add the results here once I run them on my GPU.

## The API

`uv run uvicorn fauna.api:app`, then open http://127.0.0.1:8000/docs.

| Endpoint | What it does |
|---|---|
| `POST /perguntar` | Asks the agent, or only the book with `"modo": "rag"`. Returns the answer, the sources, the verdict for each sentence and every step the agent took |
| `GET /especies/{nome}/registros` | GBIF records for a species, by scientific or common name. No model involved |
| `GET /saude` | Whether the index, Ollama and the models are ready, and what's missing |

## Docker

```powershell
# needs the chunks from fauna.cortar in dados/processados/, and Ollama open
docker compose build
docker compose run --rm api python -m fauna.indexar
docker compose up
```

The container runs only the API and uses the Ollama that's already open on my PC. Docker on Windows can't hand my AMD card to a container, so the model would run on the CPU in there. There's an optional `ollama` profile in `compose.yaml` for anyone who prefers everything in containers. The port is only open to the PC itself, because the API has no login.

## Evaluation

I wrote 41 questions (31 about reptiles, 10 about amphibians, two of them mixing both volumes) in 8 types (direct, section, no name, number, comparison, general, list, out of scope) and checked the accepted pages by hand in the PDF. I run them with temperature 0 and a fixed seed, so two runs in a row give identical results — with temperature 0.2 the precision varied by about 8 points between runs, which made comparisons meaningless.

| Configuration | Correct chunk retrieved | Accepted page cited | Citation precision | Out-of-scope refused | Avg. time |
|---|---|---|---|---|---|
| qwen3:8b | 26/28 | 24/28 | 86% (36/42) | 3/3 | 9.4 s |
| qwen3:8b + thinking | 26/28 | 24/28 | 75% (27/36) | 3/3 | 23 s |
| qwen3:14b | 26/28 | 25/28 | 88% (45/51) | 3/3 | 31 s |
| qwen3:14b + thinking | 26/28 | 25/28 | 96% (65/68) | 3/3 | 88 s |

What I took from these numbers:

- Retrieval is the same in every configuration, so the differences come from generation.
- **Thinking mode made the 8B model worse at citing**, which surprised me. While reasoning it copied the page range from the chunk header and then cited ranges again. In one question it got stuck in a loop and produced about 2,000 tokens.
- The 14B model with thinking was the most precise, but 88 s per answer is too slow for a conversation. On my GPU the 14B model doesn't fit entirely in VRAM and spills into system RAM, which explains most of the slowdown.
- A 2-point difference (86% vs 88%) is within the noise of a 31-question set, so I don't read much into it.
- **I chose qwen3:8b without thinking as the default** — it's the best trade-off between speed and citation quality for now.

### Adding the amphibian volume (qwen3:8b, no thinking)

A new source brings chunks that compete with the old ones in the search, so I ran the reptile questions before and after.

| Run | Questions | Correct chunk retrieved | Accepted page cited | Citation precision | Range citations |
|---|---|---|---|---|---|
| Reptiles only (baseline) | 31 | 26/28 | 24/28 | 86% (36/42) | 1 |
| Reptiles, both volumes indexed | 30 | 26/28 | 25/28 | 82% (27/33) | 3 |
| Reptiles, both volumes, no range in header | 30 | 26/28 | **26/28** | **90% (35/39)** | 2 |
| Amphibians, both volumes, no range in header | 11 | 9/10 | 9/10 | 90% (9/10) | 0 |

- Retrieval for reptiles didn't get worse: amphibian chunks showed up in five reptile questions, always in third place.
- No citation came out with the wrong volume, including the two questions that mix a snake and a frog from the same island.
- One question still fails: "A perereca-de-alcatrazes está ameaçada?" retrieves the *jararaca*-de-alcatrazes twice and not the frog. The identity guard catches it and the system says "not found" instead of making something up, but it should find the answer. That's what I want hybrid search to fix.
- In another question the model listed a third species I had left out of the expected answer. I checked the PDF and the model was right, so I fixed the question.

The full per-question reports are in [`avaliacao/`](avaliacao/). Every run is appended to `historico.jsonl`, and `comparar.py` puts the configurations side by side.

## Run

```powershell
uv sync
ollama pull bge-m3
ollama pull qwen3:8b
# put the PDFs in dados/brutos/ (livro_vermelho_2018_vol4.pdf and _vol5.pdf)
uv run python -m fauna.carregar
uv run python -m fauna.cortar
uv run python -m fauna.indexar
uv run python -m fauna.perguntar --trechos "A jararaca-ilhoa está ameaçada?"

uv run python -m fauna.agente --passos "Onde a jararaca-ilhoa já foi registrada?"

# evaluation and tests
uv run python avaliacao/rodar.py --modelo qwen3:8b
uv run python avaliacao/rodar.py --so 30,32-41 --rotulo amphibians   # a subset, with a name for the run
uv run python avaliacao/comparar.py
uv run python avaliacao/velocidade.py --modelo qwen3:8b
uv run python avaliacao/rodar_agente.py
uv run pytest      # no GPU, internet or PDFs needed: Ollama and GBIF are simulated
```

## What's next

- [x] Basic RAG with page citations
- [x] Evaluation set, citation verifier, identity guard, model comparison
- [x] Second source: the amphibian volume, with citations by volume
- [ ] More sources: the 2015–2023 risk assessment and IBAMA regulations (keeping track of which ones are still in force)
- [ ] Hybrid search (keyword + vector) and reranking
- [ ] An agent with a tool for GBIF occurrence data (LangGraph): built, tool choice still to be measured
- [ ] Guardrails: prompt injection hidden in documents, refusing advice on handling venomous animals
- [x] FastAPI + Docker
- [ ] pgvector instead of Chroma, and CI

## Source and disclaimer

The source PDFs are not stored in this repository. Sources: ICMBio/MMA, *Livro Vermelho da Fauna Brasileira Ameaçada de Extinção*, Vol. IV – Répteis and Vol. V – Anfíbios, 2018.

Occurrence data: [GBIF.org](https://www.gbif.org), queried live; each answer names the largest datasets and links to the search.

The answers are informational only — not legal or veterinary advice.
