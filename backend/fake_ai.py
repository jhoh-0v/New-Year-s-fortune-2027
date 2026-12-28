"""AI 서버가 준비되기 전에 쓰는 가짜 서버.

python -m uvicorn fake_ai:app --port 8000
FAKE_AI_MODE: ok(기본) | insufficient | invalid | down | slow
"""

import asyncio
import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="가짜 AI 서버")


@app.post("/internal/v1/readings")
async def create_reading(chart: dict):
    mode = os.getenv("FAKE_AI_MODE", "ok")
    if mode == "insufficient":
        error = {"code": "INSUFFICIENT_EVIDENCE", "field": None, "message": "자료 부족"}
        return JSONResponse(status_code=503, content={"error": error})
    if mode == "invalid":
        return {"overview": "필드가 빠진 응답"}
    if mode == "down":
        return JSONResponse(status_code=500, content={})
    if mode == "slow":
        await asyncio.sleep(35)

    day = chart["pillars"]["day"]
    return {
        "overview": f"[가짜 풀이] {day}일주의 {chart['targetYear']}년 총운입니다.",
        "career": "[가짜 풀이] 일·학업운입니다.",
        "wealth": "[가짜 풀이] 재물운입니다.",
        "relationships": "[가짜 풀이] 관계운입니다.",
        "action": "[가짜 풀이] 실천 제안입니다.",
    }
