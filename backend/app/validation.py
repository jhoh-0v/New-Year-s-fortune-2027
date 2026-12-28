"""입력 검증."""

import re
from datetime import date, datetime, time, timedelta, timezone

KST = timezone(timedelta(hours=9))
MIN_DATE = date(1901, 1, 1)

DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TIME_PATTERN = re.compile(r"([01][0-9]|2[0-3]):[0-5][0-9]")

DATE_MESSAGE = "생년월일을 다시 확인해 주세요."
TIME_MESSAGE = "태어난 시각을 다시 확인해 주세요."


class InvalidInput(Exception):
    def __init__(self, field: str | None, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def now_kst() -> datetime:
    return datetime.now(KST).replace(tzinfo=None)


def parse_birth(body: object, now: datetime) -> datetime:
    if not isinstance(body, dict):
        raise InvalidInput(None, "입력값을 다시 확인해 주세요.")

    raw_date = body.get("birthDate")
    if not isinstance(raw_date, str) or not DATE_PATTERN.fullmatch(raw_date):
        raise InvalidInput("birthDate", DATE_MESSAGE)
    try:
        birth_date = date.fromisoformat(raw_date)
    except ValueError:
        raise InvalidInput("birthDate", DATE_MESSAGE) from None
    if birth_date < MIN_DATE or birth_date > now.date():
        raise InvalidInput("birthDate", DATE_MESSAGE)

    raw_time = body.get("birthTime")
    if not isinstance(raw_time, str) or not TIME_PATTERN.fullmatch(raw_time):
        raise InvalidInput("birthTime", TIME_MESSAGE)

    birth = datetime.combine(birth_date, time.fromisoformat(raw_time))
    if birth > now:
        raise InvalidInput("birthTime", TIME_MESSAGE)
    return birth
