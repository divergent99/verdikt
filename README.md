<div align="center">

![Verdikt Banner](assets/Banner.jpg)

# Verdikt

**AI-powered M&A due diligence. 5 specialist agents. One verdict.**

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Plotly Dash](https://img.shields.io/badge/Plotly%20Dash-2.17-3D4CB7?style=flat-square&logo=plotly)](https://dash.plotly.com)
[![Groq](https://img.shields.io/badge/Groq-LPU%20Inference-F55036?style=flat-square)](https://groq.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-1C1C1C?style=flat-square)](https://www.trychroma.com)
[![LangChain](https://img.shields.io/badge/LangChain-RAG-1C3C3C?style=flat-square)](https://langchain.com)
[![Tavily](https://img.shields.io/badge/Tavily-Live%20News-0A0A0A?style=flat-square)](https://tavily.com)

*Upload your deal documents. Ask in plain English. Get a GO / CONDITIONAL GO / NO-GO verdict backed by 5 parallel AI agents in under 30 seconds.*

</div>

---

## What it does

Verdikt runs a council of 5 specialist AI agents in parallel against your uploaded deal documents — financial statements, NDAs, employment agreements, IP assignments. Each agent owns a dimension of the deal. A Senior Partner agent synthesizes all findings into a scored investment report.

| Agent | Focus |
|---|---|
| Financial Analyst | Revenue, EBITDA, margins, cash flow |
| Market Strategist | TAM, competitive moat, growth trajectory |
| Risk Officer | Legal, regulatory, documentation gaps |
| Ops Expert | Team, technology, scalability |
| Devil's Advocate | Counter-thesis, kill shots, deal-killers |

---

## Demo

![Verdikt Demo](assets/Demo.png)

---

## Stack

| Layer | Tech |
|---|---|
| Agent Orchestration | Parallel `ThreadPoolExecutor` — 5 agents + news fetch |
| LLM | Groq LPU · `llama-3.3-70b-versatile` |
| RAG | ChromaDB · `all-MiniLM-L6-v2` embeddings · LangChain splitter |
| Document Parsing | PyPDF · Docx2txt · OpenPyXL |
| News Intelligence | Tavily Search API (optional) |
| Frontend | Plotly Dash · Dash Bootstrap Components |

---

## Project Structure

```
verdikt/
├── app.py                      Entry point
├── .env                        API keys (gitignored)
├── .env.example                Key template
├── requirements.txt
└── src/
    └── verdikt/
        ├── config.py           Keys, clients, constants
        ├── rag.py              Document loading, ChromaDB, chunking
        ├── agents.py           LLM calls, agent prompts, pipeline, scoring
        ├── components.py       Dash UI builder functions
        ├── layout.py           CSS, app instance, app.layout
        └── callbacks.py        All @app.callback registrations
```

**Import chain — no circular dependencies:**
```
config ← rag ← agents ← components ← layout ← callbacks ← app.py
```

---

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd verdikt
python3.11 -m venv verdikt-env
source verdikt-env/bin/activate        # Windows: verdikt-env\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment variables

Copy `.env.example` to `.env` and fill in your keys:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Required. Get one free at [console.groq.com](https://console.groq.com) |
| `TAVILY_API_KEY` | Optional. Enables the Market News tab. Get one at [tavily.com](https://tavily.com) |

### 4. Run

```bash
python app.py
```

Open **http://localhost:8050**

---

## Usage

1. Enter a target company name — or leave blank and run on documents alone
2. Upload deal documents: financial statements, NDAs, employment agreements, IP assignments (PDF, DOCX, XLSX)
3. Click **Run Due Diligence**
4. Review the verdict strip and full report on **Tab 01**
5. Drill into individual agent findings on **Tab 03 — Council Breakdown**
6. Check live market news on **Tab 04 — Market News**
7. Ask follow-up questions on **Tab 02 — Talk to Docs**

---

## Notes

- ChromaDB persists to `.verdikt_chroma/` in the project root. Re-running with the same documents reuses the existing collection — no re-embedding cost.
- Analysis results are cached in-memory for the session. Same company + same documents = instant re-run.
- The pipeline runs in a background thread — the UI loader stays live throughout analysis.
- No data leaves your machine except LLM calls to Groq and optional news fetches to Tavily.

---

## License

MIT