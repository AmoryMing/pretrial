"""预审 PreTrial -- FastAPI 主程序"""

import asyncio
import json
import threading
import queue

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sse_starlette.sse import EventSourceResponse

from database import init_db, save_trial, list_trials, get_trial
from engine import run_all_roles, analyze_assumptions, generate_checklist

app = FastAPI(title="预审 PreTrial")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.post("/api/trial/stream")
async def trial_stream(request: Request):
    """SSE 流式预审：角色逐个返回 → 假设拆解 → 验证清单"""
    form = await request.form()
    product_desc = form.get("product_desc", "")
    target_user = form.get("target_user", "")
    problem = form.get("problem", "")

    if not all([product_desc, target_user, problem]):
        return JSONResponse({"error": "请填写所有字段"}, status_code=400)

    async def event_generator():
        # Phase 1: 5 角色并行质证，逐个推送
        result_queue = queue.Queue()
        all_results = []

        def _run_roles():
            for r in run_all_roles(product_desc, target_user, problem):
                result_queue.put(r)
            result_queue.put(None)  # sentinel

        t = threading.Thread(target=_run_roles, daemon=True)
        t.start()

        while True:
            # 非阻塞轮询
            try:
                item = result_queue.get(timeout=0.3)
            except queue.Empty:
                continue
            if item is None:
                break
            all_results.append(item)
            yield {
                "event": "role",
                "data": json.dumps(item, ensure_ascii=False),
            }

        # Phase 2: 假设拆解
        yield {"event": "status", "data": json.dumps({"msg": "正在拆解产品假设..."}, ensure_ascii=False)}

        assumptions = await asyncio.to_thread(
            analyze_assumptions, product_desc, target_user, problem, all_results
        )
        yield {
            "event": "assumptions",
            "data": json.dumps(assumptions, ensure_ascii=False),
        }

        # Phase 3: 验证清单
        yield {"event": "status", "data": json.dumps({"msg": "正在生成验证清单..."}, ensure_ascii=False)}

        checklist = await asyncio.to_thread(generate_checklist, assumptions)
        yield {
            "event": "checklist",
            "data": json.dumps(checklist, ensure_ascii=False),
        }

        # Phase 4: 存储
        trial_id = await save_trial(
            product_desc, target_user, problem,
            all_results, assumptions, checklist
        )
        yield {
            "event": "done",
            "data": json.dumps({"trial_id": trial_id}, ensure_ascii=False),
        }

    return EventSourceResponse(event_generator())


@app.get("/api/trials")
async def api_list_trials():
    trials = await list_trials()
    return JSONResponse(trials)


@app.get("/api/trial/{trial_id}")
async def api_get_trial(trial_id: int):
    trial = await get_trial(trial_id)
    if trial is None:
        return JSONResponse({"error": "未找到"}, status_code=404)
    return JSONResponse(trial)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=37300, reload=True)
