import os
import re

import requests
import trafilatura
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain.tools import tool
from readability import Document
from tavily import TavilyClient

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


# web_search function is a tool that searches the web for recent and reliable information on a given topic. It returns titles, URLs, and snippets of the top search results.
@tool
def web_search(query:str) -> str:
    """
    Search the web for recent and reliable information on a topic . Returns Titles , URLs and snippets.
    """
    response = tavily_client.search(query=query, max_results=5)
    
    output = []

    for r in response['results']:
        output.append(
            f"Title: {r['title']}\n URL: {r['url']}\n Snippet: {r['content'][:300]}\n"
        )
    
    return "\n----\n".join(output)



# scrap_url function is a tool that scrapes and extracts clean readable content from a given URL. It uses multiple extraction strategies for better reliability, including trafilatura, readability, and a fallback full page extraction method. The function handles various exceptions such as timeouts and HTTP errors, returning appropriate messages in case of failure.
@tool
def scrap_url(url:str) -> str:
    """
    Scrape and extract clean readable content from a URL.
    Uses multiple extraction strategies for better reliability.
    """
    
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
    }
    
    try:
        # ── Fetch page ─────────────────────────────────────
        response = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        html = response.text

        # ──────────────────────────────────────────────────
        # Strategy 1 → trafilatura (BEST for articles/blogs)
        # ──────────────────────────────────────────────────
        extracted = trafilatura.extract(
            html,
            include_comments=False,
            include_tables=False
        )

        if extracted and len(extracted.strip()) > 200:
            cleaned = re.sub(r'\s+', ' ', extracted)
            return cleaned[:5000]

        # ──────────────────────────────────────────────────
        # Strategy 2 → readability
        # ──────────────────────────────────────────────────
        doc = Document(html)
        clean_html = doc.summary()

        soup = BeautifulSoup(clean_html, "html.parser")

        for tag in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form"
        ]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)

        if text and len(text.strip()) > 200:
            cleaned = re.sub(r'\s+', ' ', text)
            return cleaned[:5000]

        # ──────────────────────────────────────────────────
        # Strategy 3 → fallback full page extraction
        # ──────────────────────────────────────────────────
        soup = BeautifulSoup(html, "html.parser")

        for tag in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form"
        ]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)

        cleaned = re.sub(r'\s+', ' ', text)

        if cleaned:
            return cleaned[:5000]

        return "Could not extract meaningful content from the page."

    except requests.exceptions.Timeout:
        return "Request timed out while scraping the URL."

    except requests.exceptions.HTTPError as e:
        return f"HTTP error occurred: {e!s}"

    except Exception as e:
        return f"Could not scrape URL: {e!s}"



