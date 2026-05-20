import logging
import json
import asyncio
from app.services.llm_service import call_llm_json
from app.prompts.analysis_prompt import ANALYSIS_SYSTEM_PROMPT, ANALYSIS_USER_TEMPLATE
from app.tools.parser_tool import format_search_results

logger = logging.getLogger(__name__)


async def run_analysis(competitor_name: str, search_results: list[dict]) -> dict:
    logger.info(f"Analysis Agent: analyzing {competitor_name}")
    formatted_results = format_search_results(search_results)
    user_prompt = ANALYSIS_USER_TEMPLATE.format(
        competitor_name=competitor_name,
        search_results=formatted_results,
    )
    result = await call_llm_json(ANALYSIS_SYSTEM_PROMPT, user_prompt, temperature=0.3, max_tokens=8192)

    if "claims" not in result:
        logger.warning(f"Analysis output missing claims for {competitor_name}, creating fallback")
        result = {
            "competitor": competitor_name,
            "claims": [{
                "claim_id": f"c_{competitor_name}_001",
                "dimension": "综合",
                "statement": result.get("raw", "分析信息不足"),
                "evidence": [],
                "confidence": 0.3,
                "information_sufficiency": "low",
            }],
        }

    if not result.get("competitor"):
        result["competitor"] = competitor_name

    for i, claim in enumerate(result.get("claims", [])):
        if not claim.get("claim_id"):
            claim["claim_id"] = f"c_{competitor_name}_{i+1:03d}"

    logger.info(f"Analysis Agent: {len(result.get('claims', []))} claims for {competitor_name}")
    return result


def _match_competitor_to_query(comp: str, query: str) -> float:
    comp_lower = comp.lower()
    query_lower = query.lower()

    if comp_lower in query_lower:
        return 1.0

    comp_words = comp_lower.split()
    matched_words = sum(1 for w in comp_words if w in query_lower)
    if comp_words and matched_words == len(comp_words):
        return 0.9

    known_aliases = {
        "windsurf": ["codeium", "windsurf editor", "windsurf ai"],
        "cursor": ["cursor ai", "cursor editor", "cursor ide"],
        "github copilot": ["copilot", "github copilot x"],
        "cline": ["cline ai", "cline vs code"],
        "aider": ["aider ai", "aider coding"],
        "tabnine": ["tabnine ai"],
        "codeium": ["windsurf", "codeium ai"],
    }

    aliases = known_aliases.get(comp_lower, [])
    for alias in aliases:
        if alias in query_lower:
            return 0.8

    return 0.0


async def run_analysis_all(competitors: list[str], search_results: dict[str, list[dict]],
                           tasks: list[dict] = None) -> list[dict]:
    competitor_data: dict[str, list[dict]] = {}
    for comp in competitors:
        competitor_data[comp] = []

    query_to_comp = {}
    if tasks:
        for task in tasks:
            task_comp = task.get("competitor", "")
            task_queries = task.get("search_queries", [])
            for q in task_queries:
                if q not in query_to_comp:
                    query_to_comp[q] = task_comp

    for task_key, results in search_results.items():
        matched_comp = None

        if task_key in query_to_comp and query_to_comp[task_key]:
            matched_comp = query_to_comp[task_key]
            if matched_comp in competitor_data:
                competitor_data[matched_comp].extend(results)
                continue

        best_score = 0.0
        best_comp = None
        for comp in competitors:
            score = _match_competitor_to_query(comp, task_key)
            if score > best_score:
                best_score = score
                best_comp = comp

        if best_comp and best_score >= 0.5:
            competitor_data[best_comp].extend(results)
        else:
            for comp in competitors:
                competitor_data[comp].extend(results[:2])

    for comp in competitors:
        seen_urls = set()
        unique_results = []
        for r in competitor_data[comp]:
            url = r.get("url", "")
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            unique_results.append(r)
        competitor_data[comp] = unique_results

    analysis_coros = []
    for comp in competitors:
        data = competitor_data.get(comp, [])
        analysis_coros.append(run_analysis(comp, data))

    results = await asyncio.gather(*analysis_coros, return_exceptions=True)

    all_claims = []
    for comp, result in zip(competitors, results):
        if isinstance(result, Exception):
            logger.error(f"Analysis failed for {comp}: {result}")
            all_claims.append({
                "competitor": comp,
                "claims": [{
                    "claim_id": f"c_{comp}_err",
                    "dimension": "综合",
                    "statement": "分析过程中出现错误",
                    "evidence": [],
                    "confidence": 0.1,
                    "information_sufficiency": "low",
                }],
            })
        else:
            all_claims.append(result)

    return all_claims
