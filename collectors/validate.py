"""Publication gate: a row is not public unless a JP/TW/US primary source backs every number."""

from __future__ import annotations

from collectors.schema import (
    DIRECTIONS,
    DOMAINS,
    SOURCE_COUNTRIES,
    is_primary_url,
    numbers_in,
    quote_contains_number,
    squash,
)


class Reject(ValueError):
    pass


def validate_event(event: dict) -> None:
    for key in ("id", "occurred_at", "published_at", "direction", "domain", "title"):
        if not event.get(key):
            raise Reject(f"missing {key}")
    if event["direction"] not in DIRECTIONS:
        raise Reject(f"bad direction {event['direction']}")
    if event["domain"] not in DOMAINS:
        raise Reject(f"bad domain {event['domain']}")

    primaries = [
        s
        for s in event.get("sources") or []
        if s.get("role") == "primary"
        and s.get("country") in SOURCE_COUNTRIES
        and is_primary_url(s.get("url") or "")
        and s.get("published_at")
    ]
    china_rows = [
        s
        for s in event.get("sources") or []
        if s.get("role") == "china_stated_position" and s.get("url") and s.get("published_at")
    ]
    china_only = bool(event.get("allow_china_position_record")) and not primaries and china_rows
    if not primaries and not china_only:
        raise Reject("no JP/TW/US primary government source with URL and publication date")

    quotes = [s.get("quote") or "" for s in primaries]
    quotes += [s.get("quote") or "" for s in china_rows]
    quotes += [p.get("quote") or "" for p in (event.get("perspectives") or {}).values()]
    if not any(squash(q) for q in quotes):
        raise Reject("primary source has no verbatim quote")

    if primaries:
        for n in numbers_in(event.get("assets")):
            if n and not quote_contains_number(quotes, n):
                raise Reject(f"number {n} is not present in a primary-source quote")

    china = (event.get("perspectives") or {}).get("china_stated_position") or {}
    if china.get("status") == "found" and not china.get("label"):
        raise Reject("China counterpart must be labelled China's own stated position")
    if china_only and china.get("status") != "found":
        raise Reject("china-only prototype row must fill China's own stated position")
