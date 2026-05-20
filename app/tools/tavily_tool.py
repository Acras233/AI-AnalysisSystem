import os
import asyncio
import logging
from typing import Optional
from tavily import TavilyClient, AsyncTavilyClient
from dotenv import load_dotenv

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

logger = logging.getLogger(__name__)

_search_cache: dict[str, dict] = {}


async def tavily_search(query: str, max_results: int = 5) -> list[dict]:
    if query in _search_cache:
        logger.info(f"Cache hit for query: {query}")
        return _search_cache[query]

    try:
        client = AsyncTavilyClient(api_key=TAVILY_API_KEY)
        results = await client.search(
            query=query,
            max_results=max_results,
            search_depth="advanced",
            include_answer=True,
            include_raw_content=False,
        )
        formatted = []
        answer = results.get("answer", "")
        if answer:
            formatted.append({
                "title": "Tavily AI Summary",
                "url": "",
                "content": answer[:4000],
            })
        for r in results.get("results", []):
            formatted.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", "")[:4000],
            })
        _search_cache[query] = formatted
        return formatted
    except Exception as e:
        logger.error(f"Tavily search failed for '{query}': {e}")
        return []


async def parallel_search(tasks: list[str], max_results: int = 5) -> dict[str, list[dict]]:
    search_coros = [tavily_search(task, max_results) for task in tasks]
    results = await asyncio.gather(*search_coros, return_exceptions=True)
    output = {}
    for task, result in zip(tasks, results):
        if isinstance(result, Exception):
            logger.error(f"Search failed for '{task}': {result}")
            output[task] = []
        else:
            output[task] = result
    return output


def clear_cache():
    _search_cache.clear()
