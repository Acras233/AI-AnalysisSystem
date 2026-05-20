import os
import json
import logging
import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from jinja2 import Environment, FileSystemLoader

from app.workflows.graph_workflow import run_workflow
from app.services.report_service import generate_report_html, save_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
OUTPUTS_DIR = os.path.join(PROJECT_DIR, "outputs", "reports")
FRONTEND_DIST_DIR = os.path.join(PROJECT_DIR, "frontend", "dist")
FRONTEND_ASSETS_DIR = os.path.join(FRONTEND_DIST_DIR, "assets")

os.makedirs(OUTPUTS_DIR, exist_ok=True)

jinja_env = Environment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=False)

app = FastAPI(title="AI 竞品分析系统", version="3.0.0")

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

if os.path.exists(FRONTEND_ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=FRONTEND_ASSETS_DIR), name="frontend_assets")


class AnalyzeRequest(BaseModel):
    query: str = ""
    product_name: str = ""
    product_description: str = ""
    target_users: str = ""
    core_features: str = ""
    mode: str = "auto"
    competitors: list[str] = []


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "AI Competitor Research Agent System", "version": "3.0.0"}


@app.post("/api/analyze")
async def analyze(request: AnalyzeRequest):
    event_queue: asyncio.Queue = asyncio.Queue()

    target_product = {
        "name": request.product_name or request.query,
        "description": request.product_description,
        "target_users": request.target_users,
        "core_features": request.core_features,
    }

    mode = request.mode if request.competitors else "auto"
    specified_competitors = request.competitors if request.competitors else None
    user_query = request.query or f"分析 {request.product_name} 的竞品"

    async def callback(event_type: str, step: str, message: str, detail: dict = None):
        await event_queue.put({
            "type": event_type,
            "step": step,
            "message": message,
            "detail": detail or {},
        })

    async def run_analysis():
        try:
            result = await run_workflow(
                user_query=user_query,
                target_product=target_product,
                mode=mode,
                specified_competitors=specified_competitors,
                callback=callback,
            )

            competitors = result.get("competitors", [])
            report_md = result.get("final_report", "报告生成失败")
            trace_map = result.get("trace_map", {})
            execution_logs = result.get("execution_logs", [])
            extracted_claims = result.get("extracted_claims", [])
            verification_results = result.get("verification_results", [])

            workflow_steps = [
                {"name": "Competitor Finder", "icon": "🔎", "key": "competitor_finder", "desc": "竞品发现"},
                {"name": "Planner Agent", "icon": "📋", "key": "planner", "desc": "任务规划"},
                {"name": "Search Agent", "icon": "🔍", "key": "search", "desc": "信息搜索"},
                {"name": "Analysis Agent", "icon": "📊", "key": "analysis", "desc": "竞品分析"},
                {"name": "Verifier Agent", "icon": "🛡️", "key": "verifier", "desc": "结果验证"},
                {"name": "Review Agent", "icon": "✅", "key": "review", "desc": "结果审核"},
                {"name": "Report Agent", "icon": "📝", "key": "report", "desc": "报告生成"},
            ]

            html_content = generate_report_html(
                report_markdown=report_md,
                competitors=competitors,
                user_input=user_query,
                workflow_steps=workflow_steps,
            )

            filepath = save_report(html_content, user_query)
            filename = os.path.basename(filepath)

            await event_queue.put({
                "type": "complete",
                "report_id": filename,
                "competitors": competitors,
                "competitors_str": " vs ".join(competitors),
                "trace_map": trace_map,
                "execution_logs": execution_logs,
                "claims": extracted_claims,
                "verification_results": verification_results,
            })
        except Exception as e:
            logger.error(f"Analysis error: {e}", exc_info=True)
            await event_queue.put({
                "type": "error",
                "message": str(e),
            })
        finally:
            await event_queue.put(None)

    asyncio.create_task(run_analysis())

    async def sse_generator():
        while True:
            event = await event_queue.get()
            if event is None:
                break
            data = json.dumps(event, ensure_ascii=False)
            yield f"data: {data}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/report/{filename}", response_class=HTMLResponse)
async def view_report(filename: str):
    filepath = os.path.join(OUTPUTS_DIR, filename)
    if not os.path.exists(filepath):
        return HTMLResponse("<h1>报告不存在</h1>", status_code=404)
    with open(filepath, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/reports")
async def list_reports():
    if not os.path.exists(OUTPUTS_DIR):
        return {"reports": []}
    reports = []
    for f in sorted(os.listdir(OUTPUTS_DIR), reverse=True):
        if f.endswith(".html"):
            reports.append({"filename": f, "url": f"/report/{f}"})
    return {"reports": reports[:20]}


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    index_path = os.path.join(FRONTEND_DIST_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    template = jinja_env.get_template("index.html")
    return template.render()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
