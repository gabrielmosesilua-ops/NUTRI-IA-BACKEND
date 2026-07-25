from datetime import date, timedelta

from app.services.streak_service import compute_streak


def test_empty_set_returns_zero():
    assert compute_streak(set(), today=date(2026, 7, 20)) == 0


def test_single_day_today_counts_as_one():
    today = date(2026, 7, 20)
    assert compute_streak({today}, today=today) == 1


def test_consecutive_days_ending_today():
    today = date(2026, 7, 20)
    dates = {today, today - timedelta(days=1), today - timedelta(days=2)}
    assert compute_streak(dates, today=today) == 3


def test_streak_stays_alive_if_yesterday_logged_but_not_today_yet():
    today = date(2026, 7, 20)
    dates = {today - timedelta(days=1), today - timedelta(days=2)}
    assert compute_streak(dates, today=today) == 2


def test_streak_breaks_on_gap():
    today = date(2026, 7, 20)
    dates = {today, today - timedelta(days=2)}  # missing yesterday
    assert compute_streak(dates, today=today) == 1


def test_streak_zero_if_last_activity_was_two_days_ago():
    today = date(2026, 7, 20)
    dates = {today - timedelta(days=2)}
    assert compute_streak(dates, today=today) == 0
