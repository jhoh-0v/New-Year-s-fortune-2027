from datetime import datetime

import pytest

from app.chart import calculate_chart


def pillars(*args):
    return calculate_chart(datetime(*args)).pillars


def test_readme_example():
    p = pillars(2000, 1, 7, 12, 30)
    assert (p.year, p.month, p.day, p.hour) == ("기묘", "정축", "갑자", "경오")


# 2024년 입춘: 한국 시각 2월 4일 17:27
def test_year_and_month_change_at_lichun_in_kst():
    before, after = pillars(2024, 2, 4, 17, 26), pillars(2024, 2, 4, 17, 28)
    assert (before.year, before.month) == ("계묘", "을축")
    assert (after.year, after.month) == ("갑진", "병인")


# 2024년 경칩: 한국 시각 3월 5일 11:22
def test_month_changes_at_solar_term_in_kst():
    before, after = pillars(2024, 3, 5, 11, 21), pillars(2024, 3, 5, 11, 24)
    assert (before.year, before.month) == ("갑진", "병인")
    assert (after.year, after.month) == ("갑진", "정묘")


@pytest.mark.parametrize(
    "moment, day, hour",
    [
        ((2000, 1, 7, 22, 59), "갑자", "을해"),
        ((2000, 1, 7, 23, 0), "갑자", "갑자"),  # 일주는 그대로, 시주는 해당 날짜의 일간
        ((2000, 1, 7, 23, 59), "갑자", "갑자"),
        ((2000, 1, 8, 0, 0), "을축", "병자"),
        ((2000, 1, 8, 1, 0), "을축", "정축"),
    ],
)
def test_day_and_hour_boundaries(moment, day, hour):
    p = pillars(*moment)
    assert (p.day, p.hour) == (day, hour)
