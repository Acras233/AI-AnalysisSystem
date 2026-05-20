import os
import asyncio
import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)

FIRECRAWL_BASE_URL = os.getenv("FIRECRAWL_BASE_URL", "http://localhost:3002")
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
FIRECRAWL_TIMEOUT = int(os.getenv("FIRECRAWL_TIMEOUT", "30"))
FIRECRAWL_MAX_CONTENT_LENGTH = int(os.getenv("FIRECRAWL_MAX_CONTENT_LENGTH", "4000"))

_scrape_cache: dict[str, str] = {}


def _get_client() -> httpx.AsyncClient:
    transport = httpx.AsyncHTTPTransport(retries=2)
    return httpx.AsyncClient(
        timeout=httpx.Timeout(FIRECRAWL_TIMEOUT, connect=10.0),
        transport=transport,
    )


async def firecrawl_scrape(url: str, max_length: int = None) -> Optional[str]:
    if url in _scrape_cache:
        logger.info(f"Firecrawl cache hit: {url}")
        return _scrape_cache[url]

    max_len = max_length or FIRECRAWL_MAX_CONTENT_LENGTH

    headers = {"Content-Type": "application/json"}
    if FIRECRAWL_API_KEY:
        headers["Authorization"] = f"Bearer {FIRECRAWL_API_KEY}"

    payload = {
        "url": url,
        "formats": ["markdown"],
    }

    try:
        async with _get_client() as client:
            response = await client.post(
                f"{FIRECRAWL_BASE_URL}/v2/scrape",
                json=payload,
                headers=headers,
            )

            if response.status_code == 200:
                data = response.json()
                if data.get("success") and data.get("data"):
                    markdown = data["data"].get("markdown", "")
                    if markdown:
                        markdown = _clean_markdown(markdown)
                        if len(markdown) > max_len:
                            markdown = markdown[:max_len] + "\n\n...(内容已截断)"
                        _scrape_cache[url] = markdown
                        logger.info(f"Firecrawl scraped: {url} ({len(markdown)} chars)")
                        return markdown
                logger.warning(f"Firecrawl returned empty content for: {url}")
                return None
            else:
                logger.warning(f"Firecrawl HTTP {response.status_code} for {url}: {response.text[:200]}")
                return None

    except httpx.TimeoutException:
        logger.warning(f"Firecrawl timeout for: {url}")
        return None
    except httpx.ConnectError:
        logger.error(f"Firecrawl service unavailable at {FIRECRAWL_BASE_URL}")
        return None
    except Exception as e:
        logger.error(f"Firecrawl scrape error for {url}: {e}")
        return None


async def firecrawl_scrape_batch(urls: list[str], max_length: int = None) -> dict[str, str]:
    tasks = [firecrawl_scrape(url, max_length) for url in urls]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    output = {}
    for url, result in zip(urls, results):
        if isinstance(result, Exception):
            logger.error(f"Firecrawl batch error for {url}: {result}")
            output[url] = ""
        elif result is not None:
            output[url] = result
        else:
            output[url] = ""

    return output


def _clean_markdown(md: str) -> str:
    if not md:
        return ""
    lines = md.split("\n")
    cleaned = []
    prev_empty = False
    for line in lines:
        is_empty = line.strip() == ""
        if is_empty and prev_empty:
            continue
        cleaned.append(line)
        prev_empty = is_empty
    return "\n".join(cleaned).strip()


def clear_cache():
    _scrape_cache.clear()
