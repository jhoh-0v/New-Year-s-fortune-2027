"""만세력 계산. 사주 계산은 이 모듈에서만 한다."""

from datetime import datetime, timedelta

from lunar_python import Solar

from .schemas import Chart, Pillars

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEMS_KO = "갑을병정무기경신임계"
BRANCHES_KO = "자축인묘진사오미신유술해"

# lunar-python의 절입 시각은 중국 표준시(UTC+8) 기준이다. 입력은 한국 표준시(UTC+9)다.
CHINA_OFFSET_FROM_KST = timedelta(hours=-1)


def _eight_char(moment: datetime):
    solar = Solar.fromYmdHms(
        moment.year, moment.month, moment.day, moment.hour, moment.minute, 0
    )
    return solar.getLunar().getEightChar()


def _to_korean(ganji: str) -> str:
    return STEMS_KO[STEMS.index(ganji[0])] + BRANCHES_KO[BRANCHES.index(ganji[1])]


def _hour_pillar(day_ganji: str, hour: int) -> str:
    # 라이브러리는 23시대에 다음 날 일간을 쓰므로, 규격(해당 날짜의 일간)대로 직접 계산한다.
    branch = (hour + 1) // 2 % 12
    stem = (STEMS.index(day_ganji[0]) % 5 * 2 + branch) % 10
    return STEMS[stem] + BRANCHES[branch]


def calculate_chart(birth: datetime) -> Chart:
    """한국 표준시 출생 시각(timezone 없는 값)으로 네 기둥을 계산한다."""
    # 연주·월주는 절입 순간과 비교하므로 중국 시각으로, 일주·시주는 한국 시각 그대로 쓴다.
    by_solar_term = _eight_char(birth + CHINA_OFFSET_FROM_KST)
    day = _eight_char(birth).getDay()

    return Chart(
        targetYear=2027,
        targetGanji="정미",
        pillars=Pillars(
            year=_to_korean(by_solar_term.getYear()),
            month=_to_korean(by_solar_term.getMonth()),
            day=_to_korean(day),
            hour=_to_korean(_hour_pillar(day, birth.hour)),
        ),
    )
