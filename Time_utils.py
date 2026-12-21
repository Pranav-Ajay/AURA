



import calendar
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def get_now() -> datetime:
    return datetime.now(IST)


def get_current_time() -> str:
    return get_now().strftime("%H:%M:%S")


def get_day_of_week() -> str:
    return get_now().strftime("%A")


def get_current_date() -> str:
    return get_now().strftime("%Y-%m-%d")


def get_date_with_time() -> str:
    return get_now().strftime("%Y-%m-%d %H:%M:%S")


def is_time_before_or_equal(current_time: str, set_time: str) -> bool:
    current = datetime.strptime(current_time, "%H:%M:%S")
    target = datetime.strptime(set_time, "%H:%M:%S")
    return current <= target


def add_one_month(dt: datetime) -> datetime:
    month = dt.month + 1 if dt.month < 12 else 1
    year = dt.year + 1 if dt.month == 12 else dt.year
    day = min(dt.day, calendar.monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day)


def add_one_year(dt: datetime) -> datetime:
    try:
        return dt.replace(year=dt.year + 1)
    except ValueError:
        return dt.replace(year=dt.year + 1, day=28)


def get_temporal_context(now: datetime | None = None) -> dict:
    """
    Dynamically calculates relative time references on call.
    """
    now = now or get_now()
    hour = now.hour
    keywords = []

    if hour in range(0, 4):
        day = "Midnight"
        keywords.append("Midnight")
    elif hour in range(4, 8):
        day = "Early_morning"
        keywords.append("Early_morning")
    elif hour in range(8, 12):
        day = "Morning"
        keywords.append("Morning")
    elif hour in range(12, 16):
        day = "Afternoon"
        keywords.extend(["Noon", "Afternoon"])
    elif hour in range(16, 18):
        day = "Evening"
        keywords.append("Evening")
    elif hour in range(18, 20):
        day = "Dusk"
        keywords.append("Dusk")
    else:
        day = "Tonight"
        keywords.extend(["night", "tonight"])

    return {
        "now": now,
        "tomorrow": now + timedelta(days=1),
        "next_day": now + timedelta(days=1),
        "day_after_tomorrow": now + timedelta(days=2),
        "next_week": now + timedelta(weeks=1),
        "fortnight": now + timedelta(weeks=2),
        "next_month": add_one_month(now),
        "next_year": add_one_year(now),
        "day_period": day,
        "keywords": keywords,
    }