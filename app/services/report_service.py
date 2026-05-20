import os
import re
import logging
import markdown
from datetime import datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape

logger = logging.getLogger(__name__)

TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "outputs", "reports")

os.makedirs(OUTPUTS_DIR, exist_ok=True)

jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(["html"]),
)


def _preprocess_markdown(md_text: str) -> str:
    if not md_text:
        return ""

    lines = md_text.split("\n")
    processed = []
    in_table = False
    table_empty_col_count = None

    for i, line in enumerate(lines):
        stripped = line.strip()

        is_table_separator = bool(re.match(r"^\|[\s\-:]+\|[\s\-:|]*$", stripped))
        is_table_row = stripped.startswith("|") and stripped.endswith("|")

        if is_table_row and not is_table_separator:
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            empty_count = sum(1 for c in cells if not c)
            if empty_count == len(cells) and len(cells) > 0:
                in_table = False
                table_empty_col_count = None
                continue

            if cells and all(not c for c in cells[1:]):
                content = cells[0].strip()
                if content.startswith(">"):
                    content = content.lstrip(">").strip()
                if content.startswith("##") or content.startswith("#"):
                    processed.append("")
                    processed.append(content)
                    in_table = False
                    table_empty_col_count = None
                    continue
                if content.startswith("-") or content.startswith("*"):
                    processed.append("")
                    processed.append(content)
                    in_table = False
                    table_empty_col_count = None
                    continue
                if len(content) > 8 or content.endswith(("。", "，", "：", "；", "！", "？", ".", ":", ";", "分", "级", "项")):
                    processed.append("")
                    processed.append(content)
                    in_table = False
                    table_empty_col_count = None
                    continue

        if is_table_separator:
            next_non_empty = ""
            for j in range(i + 1, len(lines)):
                ns = lines[j].strip()
                if ns:
                    next_non_empty = ns
                    break
            next_is_data_row = False
            if next_non_empty.startswith("|") and next_non_empty.endswith("|"):
                next_cells = [c.strip() for c in next_non_empty.split("|")[1:-1]]
                next_has_heading = any(c.startswith("#") for c in next_cells if c)
                next_has_list = any(c.startswith("- ") or c.startswith("* ") for c in next_cells if c)
                next_has_blockquote = any(c.startswith(">") for c in next_cells if c)
                next_single_content = sum(1 for c in next_cells if c) == 1 and len(next_cells) > 1 and all(not c for c in next_cells[1:])
                if not next_has_heading and not next_has_list and not next_single_content:
                    next_is_data_row = True

            if in_table and not next_is_data_row:
                in_table = False
                processed.append("")
                processed.append("---")
                processed.append("")
                continue

            if not in_table and not next_is_data_row:
                processed.append("")
                processed.append("---")
                processed.append("")
                continue

            in_table = True
            processed.append(line)
            continue

        if is_table_row and in_table:
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            non_empty = [c for c in cells if c]
            if len(non_empty) == 0:
                in_table = False
                continue

            has_blockquote = any(c.startswith(">") for c in cells if c)
            has_heading = any(c.startswith("#") for c in cells if c)
            has_list = any(c.startswith("- ") or c.startswith("* ") for c in cells if c)
            has_hr = any(c.strip() == "---" for c in cells if c)
            single_content = len(non_empty) == 1 and len(cells) > 1 and all(not c for c in cells[1:])

            if has_heading or has_list or has_hr:
                in_table = False
                for c in cells:
                    c = c.strip()
                    if c.startswith(">"):
                        c = c.lstrip(">").strip()
                    if c and c != "---":
                        processed.append("")
                        processed.append(c)
                continue

            if single_content and has_blockquote:
                in_table = False
                content = non_empty[0].lstrip(">").strip()
                if content:
                    processed.append("")
                    processed.append(content)
                continue

            if single_content and not has_blockquote:
                in_table = False
                content = non_empty[0].strip()
                if len(content) > 8 or content.endswith(("。", "，", "：", "；", "！", "？", ".", ",", "分", "级", "项")):
                    processed.append("")
                    processed.append(content)
                    continue

            if has_blockquote:
                for j, c in enumerate(cells):
                    if c.startswith(">"):
                        cells[j] = c.lstrip(">").strip()
                line = "| " + " | ".join(cells) + " |"

            processed.append(line)
            continue

        if in_table and not is_table_row and stripped:
            if stripped.startswith("#") or stripped.startswith("- ") or stripped.startswith("* "):
                in_table = False
                processed.append("")
                processed.append(line)
                continue

        if not is_table_row and in_table and not stripped:
            in_table = False

        if stripped.startswith("> ") or stripped.startswith(">>"):
            line = line.replace("> ", "", 1)
            stripped = line.strip()
            if stripped.startswith(">"):
                line = line.replace("> ", "", 1)

        processed.append(line)

    result = "\n".join(processed)

    result = re.sub(r"\n{4,}", "\n\n\n", result)

    return result


def markdown_to_html(md_text: str) -> str:
    if not md_text:
        return ""
    preprocessed = _preprocess_markdown(md_text)
    return markdown.markdown(
        preprocessed,
        extensions=["tables", "fenced_code", "nl2br"],
        output_format="html",
    )


def generate_report_html(
    report_markdown: str,
    competitors: list[str],
    user_input: str,
    workflow_steps: list[dict],
) -> str:
    try:
        template = jinja_env.get_template("report.html")
    except Exception:
        template = _get_fallback_template()

    report_html = markdown_to_html(report_markdown)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return template.render(
        title=f"竞品分析报告 - {' vs '.join(competitors)}",
        user_input=user_input,
        competitors=competitors,
        report_content=report_html,
        workflow_steps=workflow_steps,
        timestamp=timestamp,
    )


def save_report(html_content: str, user_input: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = re.sub(r"[^\w\u4e00-\u9fff]", "_", user_input)[:30]
    filename = f"report_{safe_name}_{timestamp}.html"
    filepath = os.path.join(OUTPUTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
    logger.info(f"Report saved to: {filepath}")
    return filepath


def _get_fallback_template():
    from jinja2 import Template
    return Template("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ title }}</title>
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 900px; margin: 0 auto; padding: 40px 20px; color: #333; line-height: 1.8; }
h1 { color: #1a1a2e; border-bottom: 3px solid #e94560; padding-bottom: 10px; }
h2 { color: #16213e; margin-top: 30px; }
h3 { color: #0f3460; }
.meta { color: #666; font-size: 14px; margin-bottom: 30px; }
.workflow { background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; }
.workflow-step { display: inline-block; background: #e94560; color: white; padding: 6px 16px; border-radius: 20px; margin: 4px; font-size: 14px; }
.workflow-arrow { display: inline-block; margin: 0 4px; color: #999; }
</style>
</head>
<body>
<h1>{{ title }}</h1>
<div class="meta">分析需求：{{ user_input }} | 生成时间：{{ timestamp }}</div>
<div class="workflow">
<strong>Agent 执行流程：</strong><br>
{% for step in workflow_steps %}
<span class="workflow-step">{{ step.name }}</span>
{% if not loop.last %}<span class="workflow-arrow">→</span>{% endif %}
{% endfor %}
</div>
<div class="report-content">{{ report_content | safe }}</div>
</body>
</html>""")
