"""공개 API."""

import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .chart import calculate_chart
from .schemas import FortuneResponse, Reading
from .validation import InvalidInput, now_kst, parse_birth

app = FastAPI(title="2027 신년운세 백엔드")

# AI 연동(4단계) 전까지 쓰는 README의 예시 값. 입력과 무관하게 같다.
SAMPLE_READING = Reading(
    overview="갑자일주인 분에게 정미년의 키워드는 표현이에요. 혼자 다듬어 온 생각을 주변에 조금씩 보여 주세요.",
    career="일이나 공부에서 배운 내용을 짧은 글로 정리해 보세요. 동료의 질문에서 다음 과제를 찾을 수 있어요.",
    wealth="새로운 일을 시작할 때는 필요한 비용을 먼저 적어 보세요.",
    relationships="가까운 사람에게 고마웠던 순간을 구체적으로 이야기해 보세요.",
    action="이번 주에 아이디어 하나를 세 문장으로 적어 친구에게 보내 보세요.",
)


@app.exception_handler(InvalidInput)
def handle_invalid_input(request: Request, exc: InvalidInput) -> JSONResponse:
    error = {"code": "INVALID_INPUT", "field": exc.field, "message": exc.message}
    return JSONResponse(status_code=400, content={"error": error})


@app.post("/api/v1/fortunes", response_model=FortuneResponse)
async def create_fortune(request: Request) -> FortuneResponse:
    try:
        body = json.loads(await request.body())
    except (ValueError, RecursionError):
        body = None
    birth = parse_birth(body, now_kst())
    return FortuneResponse(chart=calculate_chart(birth), reading=SAMPLE_READING)
