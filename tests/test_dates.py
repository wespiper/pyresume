"""Unit tests for resume DateParser formats and date ranges."""
from datetime import date

from pyresume.utils.dates import DateParser


def test_year_only_and_iso_month_do_not_inherit_today_month_or_day():
    start, end = DateParser.extract_date_range("2020 - 2022")
    assert start == date(2020, 1, 1)
    assert end == date(2022, 1, 1)

    iso_start, iso_end = DateParser.extract_date_range("2024-05 - 2025-11")
    assert iso_start == date(2024, 5, 1)
    assert iso_end == date(2025, 11, 1)


def test_unicode_dashes_and_unspaced_ranges():
    today = date.today()
    start, end = DateParser.extract_date_range("Jan 2020\u2013Present")
    assert start == date(2020, 1, 1)
    assert end == today

    em_start, em_end = DateParser.extract_date_range("May 2021 \u2014 Aug 2023")
    assert em_start == date(2021, 5, 1)
    assert em_end == date(2023, 8, 1)

    sept_start, sept_end = DateParser.extract_date_range("Sept. 2019-2021")
    assert sept_start == date(2019, 9, 1)
    assert sept_end == date(2021, 1, 1)


def test_quarters_seasons_and_non_date_bullets():
    q_start, q_end = DateParser.extract_date_range("Q3 2021 - Q1 2023")
    assert q_start == date(2021, 7, 1)
    assert q_end == date(2023, 1, 1)

    s_start, s_end = DateParser.extract_date_range("Summer 2022 - Fall 2022")
    assert s_start == date(2022, 6, 1)
    assert s_end == date(2022, 9, 1)

    assert DateParser.extract_date_range("Led a team of 8 engineers") == (None, None)
