"""Public error codes. Provider response bodies and inputs never go to the caller."""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    field: None = None
    message: str


class ErrorBody(BaseModel):
    error: ErrorDetail


class ServiceError(Exception):
    def __init__(self, code: str, *, retry_after: int | None = None):
        super().__init__(code)
        self.code = code
        self.retry_after = retry_after


ERRORS = {
    "INVALID_INPUT": (400, "대상 연도와 사주 네 기둥을 확인해 주세요."),
    "FORBIDDEN": (403, "내부 API 접근 권한을 확인해 주세요."),
    "RATE_LIMITED": (429, "요청이 많습니다. 잠시 후 다시 시도해 주세요."),
    "INVALID_AI_RESPONSE": (502, "풀이를 검증할 수 없습니다. 다시 시도해 주세요."),
    "INSUFFICIENT_EVIDENCE": (503, "현재 이 사주를 풀이할 자료가 부족합니다."),
    "AI_UNAVAILABLE": (503, "지금은 운세를 생성할 수 없습니다. 잠시 후 다시 시도해 주세요."),
    "AI_TIMEOUT": (504, "풀이 시간이 길어졌습니다. 다시 시도해 주세요."),
}


def documented_errors() -> dict:
    responses = {"4XX": {"model": ErrorBody, "description": "잘못된 요청"}}
    for status in sorted({value[0] for value in ERRORS.values()}):
        codes = [code for code, (http, _) in ERRORS.items() if http == status]
        responses[status] = {"model": ErrorBody, "description": " / ".join(codes)}
    return responses
