from datetime import date, timedelta


def compute_streak(active_dates: set[date], today: date | None = None) -> int:
    """Counts consecutive days of activity ending today.

    If the user hasn't logged anything yet today, the streak still counts
    up to yesterday (so it doesn't zero out the moment the clock rolls
    over) — it just won't include today until they log something.
    """
    today = today or date.today()
    if not active_dates:
        return 0

    cursor = today if today in active_dates else today - timedelta(days=1)
    if cursor not in active_dates:
        return 0

    streak = 0
    while cursor in active_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak
