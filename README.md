# LangChain Multi-Agent Research System

A Python research assistant that coordinates specialized LangChain components to search the web, read a selected source, write a report, and critique the result. It can be run from the terminal or through a Streamlit interface.

## How It Works

The system runs four stages in sequence:

1. **Search agent** — Uses Tavily to find up to five relevant sources and returns their titles, URLs, and snippets.
2. **Reader agent** — Chooses a useful URL from the search results and calls the scraper to extract its main text.
3. **Writer chain** — Gives the collected search and article content to the selected language model and produces a structured report with an introduction, key findings, conclusion, and sources.
4. **Critic chain** — Reviews the draft, assigns a score, and lists strengths and improvements.

```mermaid
flowchart LR
    User([Research topic]) --> Entry

    subgraph Entry[Entry points]
        CLI[Terminal<br/>main.py]
        UI[Streamlit UI<br/>app.py]
    end

    Entry --> Pipeline

    subgraph Pipeline[Sequential research pipeline]
        Search[1. Search agent]
        Reader[2. Reader agent]
        Writer[3. Writer chain]
        Critic[4. Critic chain]

        Search -->|search_results| Reader
        Reader -->|scraped_content| Writer
        Writer -->|report| Critic
    end

    Search <-->|web_search| Tavily[Tavily Search API]
    Reader <-->|scrap_url| Scraper[Web extraction<br/>Trafilatura → Readability → Beautiful Soup]

    subgraph Models[Language model selection]
        Selector{build_llm}
        Ollama[Ollama<br/>OLLAMA_MODEL]
        Gemini[Google Gemini<br/>GOOGLE_API_KEY]
        OpenAI[OpenAI<br/>OPENAI_API_KEY]

        Selector -->|first priority| Ollama
        Selector -->|second priority| Gemini
        Selector -->|third priority| OpenAI
    end

    Models -. powers .-> Search
    Models -. powers .-> Reader
    Models -. powers .-> Writer
    Models -. powers .-> Critic

    Critic --> Result[(Pipeline state)]
    Result --> Report[Research report]
    Result --> Feedback[Critic feedback]
    Result --> Evidence[Search results and scraped content]
```

This is a sequential multi-agent workflow: each stage adds a value to a shared state dictionary before the next stage runs. It does not execute agents concurrently.

## Project Structure

```text
.
├── app.py                       # Streamlit interface
├── main.py                      # Simple terminal entry point and default topic
├── pyproject.toml               # Project metadata and dependencies
├── uv.lock                      # Reproducible dependency lock file for uv
├── requirments.txt              # Legacy pip dependency list (filename is misspelled)
├── sample.env                   # Environment-file placeholder
├── multi-agent.excalidraw       # Editable architecture diagram
└── src/
    ├── agents/agents.py         # Search/reader agents and writer/critic chains
    ├── pipelines/pipeline.py    # Terminal pipeline orchestration
    └── tools/tools.py           # Tavily search and multi-strategy URL scraper
```

## Requirements

- Python 3.11 or newer
- A configured model provider: [Google Gemini](https://aistudio.google.com/app/apikey), [OpenAI](https://platform.openai.com/api-keys), or a local [Ollama](https://ollama.com/) model
- A [Tavily API key](https://app.tavily.com/) for web search
- Internet access for the model, search, and scraping requests

`build_llm()` in `src/agents/agents.py` selects the first enabled provider. In the current code, Gemini is commented out, so OpenAI is selected when `OPENAI_API_KEY` is set; otherwise the application uses the local model named by `OLLAMA_MODEL`.

## Setup

### Option A: uv (recommended)

Install [uv](https://docs.astral.sh/uv/), clone the repository, and synchronize the locked environment:

```bash
git clone <repository-url>
cd langchain-multi-agent-research-system
uv sync
```

Run subsequent commands with `uv run`, for example `uv run python main.py`.

### Option B: pip and a virtual environment

```bash
git clone <repository-url>
cd langchain-multi-agent-research-system
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Installing from `pyproject.toml` with `pip install -e .` is preferred. The repository also contains `requirments.txt` for compatibility, but its filename intentionally reflects the current misspelling in the project.

### Configure API keys

Create `.env` in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key

# Optional OpenAI provider
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini

# Local fallback when no enabled cloud provider is configured
OLLAMA_MODEL=llama3.2
```

The application loads this file automatically with `python-dotenv`. `.env` is ignored by Git; never commit real credentials.

To use the local fallback, install and start Ollama, download the model named in `.env`, and leave `GOOGLE_API_KEY` empty:

```bash
ollama pull llama3.2
ollama serve
```

With the current Gemini block commented, OpenAI takes precedence over Ollama. If Gemini is re-enabled, the order is Gemini → OpenAI → Ollama. Tavily remains required for web search with every model provider.

## Running the Project

### Terminal

`main.py` contains the topic used by the terminal example. Edit its `topic` value, then run:

```bash
uv run python main.py
```

If you installed with pip and activated the virtual environment, use `python main.py` instead. Progress and all four results are printed to the terminal.

You can also call the pipeline from Python:

```python
from src.pipelines.pipeline import run_research_pipeline

result = run_research_pipeline("How AI is changing software engineering")
print(result["report"])
print(result["feedback"])
```

### Streamlit interface

```bash
uv run streamlit run app.py
```

Enter a topic and select **Run Research**. The interface shows live stage updates and provides separate tabs for the report, critic feedback, search results, and scraped content. The report can be downloaded as Markdown.

## Pipeline Result

`run_research_pipeline(topic)` returns a dictionary with these keys:

- `search_results` — Tavily result titles, URLs, and snippets selected by the search agent.
- `scraped_content` — Up to 5,000 characters extracted from the page selected by the reader agent.
- `report` — The writer chain's structured research report.
- `feedback` — The critic chain's score, strengths, suggested improvements, and verdict.

The Streamlit implementation creates the same four values while displaying progress in the UI.

## Scraping Strategy

The `scrap_url` tool fetches a page with a browser-like user agent and tries three extraction methods:

1. `trafilatura` for article-oriented extraction;
2. `readability-lxml` plus Beautiful Soup;
3. cleaned full-page text as a fallback.

Scripts, navigation, headers, footers, forms, and other common page furniture are removed where possible. Extracted text is truncated to 5,000 characters to keep the model context manageable.

## Limitations

- The reader agent deep-reads one selected page; other sources are represented by their search snippets.
- Some websites block automated requests or require JavaScript, authentication, or cookie consent, so extraction may fail or return limited text.
- The critic provides model-generated feedback; it does not independently fact-check every claim.
- Search and model calls may consume Tavily and Google API quota.
- Generated research should be reviewed before it is used for important decisions or published.

## Troubleshooting

### Missing API key or authentication error

Confirm that `.env` is in the repository root, contains both keys, and has no quotes or trailing spaces around their values. Restart Streamlit after changing environment variables.

### Gemini model not found

The model name is configured in `src/agents/agents.py`. Change `model="gemini-3.6-flash"` to a Gemini model available for your account and region, or remove `GOOGLE_API_KEY` and configure `OLLAMA_MODEL` to use the local fallback.

### Ollama connection error

Confirm Ollama is running with `ollama serve`, and confirm the configured model appears in `ollama list`. The value of `OLLAMA_MODEL` must match the local model name exactly.

### OpenAI authentication or model error

Confirm `OPENAI_API_KEY` is valid and that your account can access the model named by `OPENAI_MODEL`. If `OPENAI_MODEL` is omitted, the application uses `gpt-4.1-mini`.

### `StructuredTool` is not callable

Functions decorated with `@tool`, such as `web_search` and `scrap_url`, are LangChain tools. Pass them to an agent or invoke one directly with a mapping:

```python
scrap_url.invoke({"url": "https://example.com"})
```

### Empty or blocked scrape

Try another source. The scraper already falls back across three extraction methods, but it cannot reliably read pages protected by bot detection or content rendered only by client-side JavaScript.

### Import errors

Run commands from the project root and reinstall dependencies with `uv sync` or `python -m pip install -e .`.

## License

See [LICENSE](LICENSE) for the project's license terms.
