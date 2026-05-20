import logging
from app.tools.tavily_tool import parallel_search
from app.tools.firecrawl_tool import firecrawl_scrape_batch
from app.tools.parser_tool import format_all_search_results

logger = logging.getLogger(__name__)


async def run_search(tasks: list[str], use_firecrawl: bool = True) -> dict[str, list[dict]]:
    logger.info(f"Search Agent: executing {len(tasks)} search tasks in parallel")
    results = await parallel_search(tasks, max_results=5)
    total_results = sum(len(v) for v in results.values())
    logger.info(f"Search Agent: found {total_results} total results across {len(tasks)} tasks")

    if use_firecrawl and total_results > 0:
        results = await _enrich_with_firecrawl(results)

    return results


async def _enrich_with_firecrawl(search_results: dict[str, list[dict]]) -> dict[str, list[dict]]:
    all_urls = []
    url_to_location = {}

    for task_key, items in search_results.items():
        for idx, item in enumerate(items):
            url = item.get("url", "")
            if url and url.startswith("http"):
                all_urls.append(url)
                url_to_location[url] = (task_key, idx)

    if not all_urls:
        logger.info("Search Agent: no valid URLs found for Firecrawl enrichment")
        return search_results

    unique_urls = list(dict.fromkeys(all_urls))
    logger.info(f"Search Agent: Firecrawl enriching {len(unique_urls)} unique URLs")

    firecrawl_results = await firecrawl_scrape_batch(unique_urls, max_length=4000)

    enriched_count = 0
    for url, markdown in firecrawl_results.items():
        if not markdown:
            continue
        location = url_to_location.get(url)
        if location:
            task_key, idx = location
            original_content = search_results[task_key][idx].get("content", "")
            search_results[task_key][idx]["content"] = markdown
            search_results[task_key][idx]["original_snippet"] = original_content
            enriched_count += 1

    logger.info(f"Search Agent: Firecrawl enriched {enriched_count}/{len(unique_urls)} URLs with Markdown content")
    return search_results


def format_search_data(search_results: dict[str, list[dict]]) -> str:
    return format_all_search_results(search_results)
