"""Site-facing and build clocks: IANA Europe/Zurich (CET/CEST).

Event calendar dates from sources are not converted. They keep the source's
date and, where shown, an explicit source-zone label (JST / UTC+8 / ET).
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone as dt_timezone
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

SITE_TZ_NAME = "Europe/Zurich"
SITE_TZ = ZoneInfo(SITE_TZ_NAME)
ZURICH_OFFSETS = ("+01:00", "+02:00")
ZURICH_RFC_OFFSETS = ("+0100", "+0200")

SOURCE_ZONE_LABEL = {
    "japan": "JST",
    "taiwan": "UTC+8",
    "united_states": "ET",
    "china": "UTC+8",
}
ALLOWED_SOURCE_ZONES = frozenset(SOURCE_ZONE_LABEL.values())

BUILD_OUTPUT_PATHS = (
    "data/events.json",
    "data/scores.json",
    "data/health.json",
    "data/sources.json",
    "data/alerts.json",
    "data/weekly.json",
    "data/daily_checks.json",
    "data/economic_updates.json",
    "data/latest_retrievals.json",
    "data/home_updates.json",
    "feed.xml",
    "feed-en.xml",
    "feed-zh-Hant.xml",
    "weekly.xml",
    "weekly-en.xml",
    "weekly-zh-Hant.xml",
)

TIMESTAMP_KEYS = frozenset(
    {
        "updated_at",
        "added_at",
        "queued_at",
        "checked_at",
        "collector_success_at",
        "fetched_at",
        "lastBuildDate",
    }
)
ZONE_NAME_KEYS = frozenset({"timezone", "as_of_timezone"})
SOURCE_ZONE_KEYS = frozenset({"occurred_at_zone", "published_at_zone"})
UTC_EVIDENCE_KEYS = frozenset({"fetched_at_utc"})
# Authored or quoted prose may repeat a source's own zone label.
PROSE_KEYS = frozenset(
    {
        "quote",
        "title",
        "summary",
        "notes",
        "description",
        "disclaimer",
        "draft_note",
        "note",
    }
)

# Wall-clock values labelled with the JST source-zone suffix (fixed offset, no IANA name).
_SOURCE_LABELED = re.compile(
    r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?::(\d{2}))? JST$"
)
_SOURCE_FIXED = dt_timezone(timedelta(hours=9))
_ZULU = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
_OFFSET = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?[+-]\d{2}:\d{2}$")
_ISO_ANY = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")
_SOURCE_PUBDATE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?: \((JST|UTC\+8|ET)\))?$"
)

SEED_STAMP = "2026-12-05T00:00:00+01:00"


def now() -> datetime:
    return datetime.now(SITE_TZ)


def now_iso() -> str:
    return now().replace(microsecond=0).isoformat()


def now_rfc2822() -> str:
    return format_datetime(now())


def today() -> date:
    return now().date()


def to_iso(dt: datetime) -> str:
    return dt.astimezone(SITE_TZ).replace(microsecond=0).isoformat()


def is_zurich_iso(value: str) -> bool:
    text = (value or "").strip()
    return bool(_OFFSET.fullmatch(text)) and text[-6:] in ZURICH_OFFSETS


def is_zurich_rfc(value: str) -> bool:
    text = (value or "").rstrip()
    return any(text.endswith(off) for off in ZURICH_RFC_OFFSETS)


def rewrite_timestamp(value: str) -> str:
    """Turn a Zulu or offset stamp, or a JST-labelled wall clock, into Europe/Zurich ISO-8601."""
    if not value or not isinstance(value, str):
        return value
    text = value.strip()
    if _OFFSET.match(text):
        dt = datetime.fromisoformat(text)
        return to_iso(dt)
    if _ZULU.match(text):
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return to_iso(dt)
    match = _SOURCE_LABELED.match(text)
    if match:
        second = match.group(3) or "00"
        naive = datetime.fromisoformat(f"{match.group(1)}T{match.group(2)}:{second}")
        return to_iso(naive.replace(tzinfo=_SOURCE_FIXED))
    return value


def rewrite_obj_timestamps(obj):
    if isinstance(obj, dict):
        return {
            key: rewrite_timestamp(val) if key in TIMESTAMP_KEYS and isinstance(val, str) else rewrite_obj_timestamps(val)
            for key, val in obj.items()
        }
    if isinstance(obj, list):
        return [rewrite_obj_timestamps(item) for item in obj]
    return obj


def rewrite_json_file(path: Path) -> None:
    raw = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(rewrite_obj_timestamps(raw), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def zone_for_country(country: str | None) -> str:
    return SOURCE_ZONE_LABEL.get(country or "", "")


def zone_for_event(event: dict) -> str:
    for src in event.get("sources") or []:
        if src.get("role") == "primary":
            label = zone_for_country(src.get("country"))
            if label:
                return label
    for src in event.get("sources") or []:
        label = zone_for_country(src.get("country"))
        if label:
            return label
    return ""


def attach_source_zones(event: dict) -> dict:
    zone = zone_for_event(event)
    if zone:
        event.setdefault("occurred_at_zone", zone)
        event.setdefault("published_at_zone", zone)
    for src in event.get("sources") or []:
        label = zone_for_country(src.get("country")) or zone
        if label and src.get("published_at"):
            src.setdefault("published_at_zone", label)
    for key, persp in (event.get("perspectives") or {}).items():
        if not isinstance(persp, dict) or not persp.get("published_at"):
            continue
        country = "china" if key == "china_stated_position" else key
        label = zone_for_country(country) or zone
        if label:
            persp.setdefault("published_at_zone", label)
    return event


def source_date_label(day: str | None, zone: str | None) -> str:
    if not day:
        return ""
    return f"{day} ({zone})" if zone else day


def _check_scalar(key: str, val: str, loc: str, hits: list[str]) -> None:
    if key in ZONE_NAME_KEYS and val != SITE_TZ_NAME:
        hits.append(f"{loc}: {key} must be {SITE_TZ_NAME}")
        return
    if key in SOURCE_ZONE_KEYS and val not in ALLOWED_SOURCE_ZONES:
        hits.append(f"{loc}: {key} is not an allowed source-zone label")
        return
    if key in TIMESTAMP_KEYS:
        if not (is_zurich_iso(val) or is_zurich_rfc(val)):
            hits.append(f"{loc}: {key} must use Europe/Zurich offset")
        return
    if key in PROSE_KEYS or key in UTC_EVIDENCE_KEYS or key.endswith("_utc"):
        return
    iso = _ISO_ANY.search(val)
    if iso and not (is_zurich_iso(iso.group(0)) or is_zurich_rfc(val)):
        hits.append(f"{loc}: generated timestamp is not Europe/Zurich")


def _walk(obj, loc: str, hits: list[str]) -> None:
    if isinstance(obj, dict):
        for key, val in obj.items():
            here = f"{loc}.{key}"
            if isinstance(val, str):
                _check_scalar(key, val, here, hits)
            elif key in PROSE_KEYS:
                continue
            else:
                _walk(val, here, hits)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _walk(item, f"{loc}[{i}]", hits)


def _check_feed(path: Path, rel: str, hits: list[str]) -> None:
    tree = ET.parse(path)
    channel = tree.getroot().find("channel")
    if channel is None:
        hits.append(f"{rel}: missing channel")
        return
    built = (channel.findtext("lastBuildDate") or "").strip()
    if not is_zurich_rfc(built):
        hits.append(f"{rel}: lastBuildDate must use Europe/Zurich offset")
    for i, item in enumerate(channel.findall("item")):
        pub = (item.findtext("pubDate") or "").strip()
        if pub and not _SOURCE_PUBDATE.match(pub) and not is_zurich_rfc(pub):
            hits.append(f"{rel} item[{i}]: pubDate must be a source date with zone label or a Zurich offset")


def assert_build_clocks(root: Path) -> None:
    """Generated timestamps must be Europe/Zurich, or source dates with a source-zone label."""
    hits: list[str] = []
    for rel in BUILD_OUTPUT_PATHS:
        path = root / rel
        if not path.exists():
            hits.append(f"{rel}: missing")
            continue
        if rel.endswith(".xml"):
            _check_feed(path, rel, hits)
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if rel in {"data/events.json", "data/scores.json", "data/health.json", "data/alerts.json", "data/weekly.json"} and payload.get("as_of_timezone") != SITE_TZ_NAME:
            hits.append(f"{rel}: as_of_timezone must be present and Europe/Zurich")
        if rel == "data/daily_checks.json" and payload.get("timezone") != SITE_TZ_NAME:
            hits.append(f"{rel}: daily check calendar must be Europe/Zurich")
        _walk(payload, rel, hits)
    if hits:
        raise SystemExit(
            "Generated timestamps must use Europe/Zurich (+01:00/+02:00) "
            "or a source-event date with an explicit source-zone label:\n"
            + "\n".join(hits)
        )
