import re
import logging

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def truncate_content(content: str, max_length: int = 2000) -> str:
    if len(content) <= max_length:
        return content
    return content[:max_length] + "..."


def is_markdown_content(content: str) -> bool:
    if not content:
        return False
    md_indicators = ["##", "###", "- ", "* ", "**", "| ", "---", "```"]
    count = sum(1 for ind in md_indicators if ind in content)
    return count >= 2


def format_search_results(results: list[dict]) -> str:
    if not results:
        return "未找到相关信息。"
    parts = []
    for i, r in enumerate(results, 1):
        title = r.get("title", "无标题")
        url = r.get("url", "")
        content = r.get("content", "")
        original_snippet = r.get("original_snippet", "")

        if is_markdown_content(content):
            content = truncate_content(content, 3500)
            parts.append(f"【来源{i}】{title}\n链接: {url}\n\n{content}")
        else:
            content = clean_text(content)
            content = truncate_content(content, 1500)
            parts.append(f"【来源{i}】{title}\n链接: {url}\n内容: {content}")

    return "\n\n---\n\n".join(parts)


def format_all_search_results(all_results: dict[str, list[dict]]) -> str:
    sections = []
    for task, results in all_results.items():
        sections.append(f"## 搜索任务: {task}\n{format_search_results(results)}")
    return "\n\n---\n\n".join(sections)
