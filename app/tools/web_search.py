"""
Web search tool – performs a simple web search via DuckDuckGo Instant Answer API.
No API key needed.
"""

import httpx

from app.tools.registry import registry


@registry.register(
    name="web_search",
    description="Search the web for information on a topic. Returns a brief summary "
                "from DuckDuckGo instant answers. Use this when you need factual "
                "information, definitions, or current knowledge.",
    parameters={"query": "The search query string"},
)
def web_search(query: str) -> str:
    try:
        resp = httpx.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
            timeout=10,
        )
        data = resp.json()

        # Try Abstract first, then RelatedTopics
        if data.get("AbstractText"):
            return f"{data['AbstractSource']}: {data['AbstractText']}"

        topics = data.get("RelatedTopics", [])
        if topics:
            summaries = []
            for t in topics[:3]:
                if isinstance(t, dict) and "Text" in t:
                    summaries.append(t["Text"])
            if summaries:
                return "\n".join(summaries)

        return "No results found. Try rephrasing the query."
    except Exception as exc:
        return f"Search error: {exc}"
