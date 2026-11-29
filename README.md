# LangChain Multi-Agent Research System

A multi-agent research workflow built with LangChain and Python that searches the web for a given topic, scrapes full article content from a top source, drafts a structured research report, and runs a critic review pass.

## Pipeline Architecture

`run_research_pipeline(topic)` in `src/pipelines/pipeline.py` executes four sequential stages using components from `src/agents/agents.py` and `src/tools/tools.py`, storing outputs in a shared `state` dictionary:

1. **Search Agent (`build_search_agent`)** — Defined in `src/agents/agents.py`; queries Tavily via `web_search` (`src/tools/tools.py`) to gather titles, URLs, and snippets for the target topic.
2. **Reader Agent (`build_reader_agent`)** — Defined in `src/agents/agents.py`; reviews the search results, selects the most relevant URL, and extracts readable text using `scrap_url` (`src/tools/tools.py`, using `trafilatura`, `readability` + `BeautifulSoup`, and full-page fallback).
3. **Writer Chain (`writer_chain`)** — Defined in `src/agents/agents.py`; synthesizes the search results and scraped page content into a cohesive report on the topic.
4. **Critic Chain (`critic_chain`)** — Defined in `src/agents/agents.py`; evaluates the generated report and produces review feedback.

## Project Structure

```text
langchain-multi-agent-research-system/
├── app.py                   # Optional Streamlit UI (`streamlit run app.py`)
├── requirements.txt         # Project dependencies
├── .env.example             # Example environment variable template
├── .env                     # API keys (do not commit to version control)
└── src/
    ├── agents/
    │   └── agents.py        # `build_search_agent`, `build_reader_agent`, `writer_chain`, `critic_chain`
    ├── tools/
    │   └── tools.py         # `web_search` and `scrap_url` tools + Tavily/env setup
    └── pipelines/
        └── pipeline.py      # `run_research_pipeline(topic)` orchestrator
```

## Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd langchain-multi-agent-research-system
```

### 2. Create and Activate a Virtual Environment

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

Upgrade `pip` and install the project dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

If you plan to run the optional Streamlit interface (`app.py`), also install `streamlit`:

```bash
pip install streamlit
```

### 4. Configure Environment Variables

Create a `.env` file in the project root directory and add your API keys:

```env
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key
```

> Keep `.env` out of Git by ensuring `.env` is listed in your `.gitignore` file.

### 5. Verify Setup

Run a quick check from the project root to confirm imports and environment variables load cleanly:

```bash
python -c "import dotenv, langchain, tavily, trafilatura, bs4, readability; dotenv.load_dotenv(); print('Setup OK')"
```

## Usage

### Run the Pipeline (`src/pipelines/pipeline.py`)

```bash
python -m src.pipelines.pipeline
```

Or import and call `run_research_pipeline(topic)` from another script or Streamlit app:

```python
from src.pipelines.pipeline import run_research_pipeline

state = run_research_pipeline("AI agent trends in 2026")
print(state["report"])
```

### Run via Streamlit UI (`app.py`)

```bash
streamlit run app.py
```

## Pipeline Output (`state` Keys)

| Key | Produced By | Description |
| --- | --- | --- |
| `search_results` | `build_search_agent` (`src/agents/agents.py`) | Top search result titles, URLs, and snippets |
| `scraped_content` | `build_reader_agent` (`src/agents/agents.py`) | Extracted article text from the selected URL |
| `report` | `writer_chain` (`src/agents/agents.py`) | Drafted research report |
| `feedback` | `critic_chain` (`src/agents/agents.py`) | Critic evaluation and improvement notes |

## Troubleshooting

* **`TypeError: 'StructuredTool' object is not callable`** — Functions decorated with `@tool` in `src/tools/tools.py` (such as `scrap_url`) must be called via `.invoke({"url": "..."})` or passed to an agent/model's `tools` list rather than called directly as `scrap_url("...")`.
* **Missing API keys or auth errors** — Confirm `.env` exists in the project root and defines valid `GOOGLE_API_KEY` and `TAVILY_API_KEY` values before running scripts.
* **Blocked or empty scrapes** — Some sites block automated requests or render content dynamically with JavaScript; `scrap_url` falls back across multiple extraction passes and returns an error/status message when a page cannot be fetched or parsed.
