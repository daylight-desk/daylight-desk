"""Capture one Swiss calendar day; explicit dates are for historical replay."""
from datetime import date, datetime, timezone
import re
from collectors.timeutil import SITE_TZ


def parse_run_day(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(value)


def utc_now():
    return datetime.now(timezone.utc)


def capture_run_day(as_of=None, *, started_at=None):
    started_at = started_at if started_at is not None else utc_now()
    if started_at.tzinfo is None or started_at.utcoffset() is None:
        raise ValueError("run start requires a timezone")
    today = started_at.astimezone(SITE_TZ).date()
    if as_of is not None and (type(as_of) is not date or as_of > today):
        raise ValueError("historical day must not be later than the Swiss run day")
    return as_of if as_of is not None else today


def resolve_run_day(as_of=None):
    # Entry points validate once; the captured day is then passed to all sources.
    if as_of is not None:
        if type(as_of) is not date:
            raise ValueError("expected a calendar date")
        return as_of
    return capture_run_day()
