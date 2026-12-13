# MkDocs Guide Agent — RAG + LangGraph + Gemini

An agent that helps people use [MkDocs](https://github.com/mkdocs/mkdocs). It has two tools:

- **`search_mkdocs_docs(query)`** — RAG over the MkDocs user guides (`docs/user-guide/*.md`)
- **`get_time(timezone)`** — the current date and time

The LLM (Gemini) decides for every question whether to search the docs, check the time, do both, or answer directly.

**Stack:** Gemini API (free tier, Google AI Studio) for embeddings and the chat model · Chroma as the vector DB · LangGraph for the agent.

```
mkdocs user guides ──► clean ──► chunk by headings ──► Gemini embeddings ──► Chroma (cosine)
                                                                                  ▲
user question ──► LangGraph agent (Gemini) ──► search_mkdocs_docs ────────────────┘
                                          └──► get_time
```

| File | What it does |
|---|---|
| `ingest.py` | loads, **cleans** and **chunks** the user guides → `data/chunks.json` (deliverables 1, 2) |
| `vectorstore.py` | **embeds** the chunks with Gemini and stores them in **Chroma** (deliverables 3, 4) |
| `agent.py` | the two tools and the **LangGraph agent** (deliverable 6) |
| `run_samples.py` | runs the sample questions → `results/` (deliverables 5, 6, 7) |

---

## 1. Chunking method: heading-based (structure-aware) chunking

The documents are split **at their Markdown headings**, so each chunk is one documentation section:

1. Every heading (`#` … `######`) starts a new chunk. Headings inside code blocks are ignored.
2. Each chunk starts with its **heading path (breadcrumb)**, e.g. `Configuration > Project information > copyright`, and this breadcrumb is embedded together with the text.
3. Sections longer than **350 words** are split at **paragraph boundaries** into pieces of ≤ 350 words, with a **1-paragraph overlap** between consecutive pieces. A fenced code block is never cut in half.
4. Sections with fewer than 8 words (empty headings) are dropped.

**Result:** 101 chunks from 8 files (`README.md` of the folder is only a link list and is skipped) — median 95 words, max 360 words; only 10 chunks come from splitting long sections.

**Why this method:**
- The user guides are **already organised by topic through their headings**. In `configuration.md` every setting (`site_name`, `nav`, `copyright`, `theme`, …) is its own `###` section, so heading-based chunks give **one chunk per setting** — a question about `copyright` retrieves exactly the `copyright` section.
- **Fixed-size chunking** (e.g. every 500 characters) would cut a setting in half or glue two unrelated settings together, which makes both retrieval and the answer worse.
- **The breadcrumb gives context to short sections.** The `copyright` section is only one sentence ("Set the copyright information…"); without the breadcrumb the embedding would not know it is an `mkdocs.yml` option in the *Project information* group.
- **The size cap** keeps every chunk focused on one idea and small enough that 4 retrieved chunks fit comfortably in the LLM prompt; the embedding model accepts at most 2,048 tokens per text.
- **Paragraph boundaries + overlap**: a long section (e.g. `markdown_extensions`) is split where the text naturally breaks, and the repeated paragraph keeps the context between the two pieces.
- **Code blocks are kept whole** because they are often the answer (the `nav:` example, the `theme:` example).

## 2. Chunk cleaning

Cleaning runs **only on the prose**: fenced code blocks and `inline code` are never modified.

| What | Example | Action | Why |
|---|---|---|---|
| Inline / reference / shortcut links | `[Theme Developer Guide][dev]`, `[nav](configuration.md#nav)` | keep the link text, drop the target | the URL adds tokens with no meaning and pulls the embedding towards URL fragments |
| Reference-link definitions | `[pymkd]: https://python-markdown.github.io/` | removed | pure URLs |
| Bare autolinks | `<https://keycode.info/>` | removed | pure URLs |
| HTML tags | the theme-screenshot carousel `<div class="carousel-item">`, `<img …>`, `<button>` | tags removed (outside code) | layout markup, not documentation; HTML **inside code examples** (e.g. the `<title>` template example) is kept because it is content |
| Admonition / note markers | `!!! note "Title"`, and the `> NOTE:` quote blocks these docs use | marker → plain text (`Note: Title`), quote `> ` prefix removed | the symbols carry no meaning; the note's text is kept |
| Heading attribute lists | `## Title { #anchor }` | removed | anchor ids are noise |
| Horizontal rules, extra blank lines | `---` | removed / collapsed | whitespace and separators only |

Example (`configuration.md`, setting `custom_dir`) — before:

```markdown
> A directory containing a custom theme. ...
>
> See [Customizing Your Theme][theme_dir] for details if you would like to tweak an
> existing theme.
```

after:

```markdown
A directory containing a custom theme. ...

See Customizing Your Theme for details if you would like to tweak an
existing theme.
```

**Why clean at all:** the embedding should represent the *meaning* of a section. Markup, URLs and layout HTML are tokens that dilute that meaning, make unrelated chunks look similar (many chunks share the same URLs), and waste prompt tokens when the chunk is given to the LLM.

## 3. Embedding model: `gemini-embedding-001`

- Google's current text embedding model, used through the **Gemini API free tier** (API key from Google AI Studio).
- Strong results for retrieval in English **and on code** — the docs mix English with YAML/shell examples.
- **Task types:** chunks are embedded with `RETRIEVAL_DOCUMENT` and questions with `RETRIEVAL_QUERY`. A short question and a long documentation paragraph look different; the model embeds each for its role so they land close together when they match.
- **768 dimensions** instead of the full 3,072: the model is trained with *Matryoshka representation learning*, so the first 768 dimensions keep nearly the same retrieval quality while the vectors are 4× smaller.

## 4. Vector DB: Chroma, cosine distance

- **Chroma** (`chromadb.PersistentClient`) — runs locally inside Python with no server, saves the index to `data/chroma/`, and stores metadata (`source` file, `section` breadcrumb) next to every vector, which the agent uses to cite its source. For 101 chunks a local DB is the simplest correct choice.
- **Distance metric: cosine** (`metadata={"hnsw:space": "cosine"}`), i.e. distance = 1 − cosine similarity, so **lower = more similar**.
  - For text embeddings the **direction** of the vector encodes the meaning; its **length** says little about the topic, so cosine (angle) is the standard metric.
  - The 768-dimensional (truncated) Gemini vectors are not unit-length; cosine compares directions so it is unaffected (dot product would be biased by vector length; Euclidean distance would also mix in length).
- Search uses Chroma's HNSW index (approximate nearest neighbours) and returns the **top 4** chunks.

## 5. Sample questions and the context returned by the vector DB

Full output, with the text of every returned chunk: **[`results/retrieval_samples.md`](results/retrieval_samples.md)**.

| Question | Top-4 chunks returned (cosine distance) |
|---|---|
| How do I add a page to the navigation? | 1. `writing-your-docs.md` › Configure Pages and Navigation (0.286) · 2. `configuration.md` › nav (0.306) · 3. `writing-your-docs.md` › Configure Pages and Navigation, part 2 (0.309) · 4. `configuration.md` › not_in_nav (0.356) |
| Give me the `copyright` line for my mkdocs.yml with the current year. | 1. `configuration.md` › Project information › **copyright** (0.275) · 2. `configuration.md` › Special YAML tags › Paths relative… (0.326) · 3. `configuration.md` › Configuration Inheritance (0.336) · 4. `choosing-your-theme.md` › Choosing your Theme (0.339) |
| How do I deploy my documentation to GitHub Pages? | 1. `deploying-your-docs.md` › GitHub Pages › Project Pages (0.209) · 2. › GitHub Pages (0.223) · 3. › Organization and User Pages (0.244) · 4. › Custom Domains (0.265) |
| How can I switch my site to the readthedocs theme? | 1. `choosing-your-theme.md` › readthedocs (0.242) · 2. › Choosing your Theme (0.259) · 3. › readthedocs, part 2 (0.292) · 4. `deploying-your-docs.md` › Read the Docs (0.304) |

In every case the **first** chunk is the section that answers the question. The "time only" and "no tool" questions don't use the vector DB, so the agent never searches for them (see 7).

## 6. The agent (LangGraph)

![agent graph](results/agent_graph.png)

```mermaid
graph TD;
	__start__([__start__]) --> agent;
	agent -.-> __end__([__end__]);
	agent -.-> tools;
	tools --> agent;
```

- **State:** `MessagesState` — the list of messages (question, LLM replies, tool calls, tool results).
- **`agent` node:** the Gemini chat model (`gemini-3.5-flash-lite`, temperature 0) with both tools bound (`bind_tools`) and a system prompt that says when to use each tool. It either answers, or asks for one or more tool calls.
- **Conditional edge (`tools_condition`):** if the last message contains tool calls → go to `tools`; otherwise → `END`.
- **`tools` node (`ToolNode`):** the harness runs the requested tools and adds their results to the state, then control goes **back to `agent`**, which reads the results and answers (or calls another tool). This loop is what makes it an agent rather than a fixed pipeline.

## 7. Agent traces

Full traces, including what each tool returned: **[`results/agent_traces.md`](results/agent_traces.md)**.

| Needs | Question | Tool calls (arguments) | Final answer (short) |
|---|---|---|---|
| Docs only | How do I add a page to the navigation? | `search_mkdocs_docs({"query": "navigation page mkdocs.yml"})` | Add the page under the `nav` setting in `mkdocs.yml` (example `nav:` list, nested sections); without `nav` all pages are added automatically. Source: writing-your-docs.md |
| Time only | What's today's date? | `get_time({"timezone": "UTC"})` | Today's date is Sunday, 13 December 2026. |
| Both tools | Give me the `copyright` line for my mkdocs.yml with the current year. | `get_time({"timezone": "UTC"})` → `search_mkdocs_docs({"query": "copyright"})` | `copyright: Copyright &copy; 2026` — Source: configuration.md |
| No tool | Hi, what can you help me with? | *(none — answered directly)* | Introduces itself as the MkDocs guide and lists what it can help with. |
| Docs only | How do I deploy my documentation to GitHub Pages? | `search_mkdocs_docs({"query": "deploy GitHub Pages"})` | `mkdocs gh-deploy` for project pages; `--config-file … --remote-branch master` for user/organisation pages. |
| Docs only | How can I switch my site to the readthedocs theme? | `search_mkdocs_docs({"query": "readthedocs theme"})` | Set `theme: name: readthedocs` in `mkdocs.yml`. |

The agent chose the right tools for all four required cases: docs only, time only, **both** (it took the year from `get_time` and the setting from the docs), and **no tool** for the greeting.

---

## How to run

```bash
git clone --depth 1 https://github.com/mkdocs/mkdocs.git mkdocs_src   # the documents
python -m venv .venv && source .venv/bin/activate                     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then put your free key from https://aistudio.google.com/apikey in .env

python ingest.py              # clean + chunk            -> data/chunks.json
python vectorstore.py         # embed + store in Chroma  -> data/chroma/
python agent.py "How do I add a page to the navigation?"   # ask one question
python run_samples.py         # sample questions         -> results/
```

The chat model can be changed with `GEMINI_CHAT_MODEL` in `.env` (default `gemini-3.5-flash-lite`).
