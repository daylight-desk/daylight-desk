"""30-day rolling pressure index. Measures recorded official evidence, not intent or truth.

formula_version: rolling_30d_v1
index(direction, domain, as_of) = min(100, round(sum(magnitude(e) * recency(age) for e in cell)))

v1 public pages show China→Taiwan and China→Japan only. Japan→China and
Taiwan→China remain dormant (unscored record internally; not rendered).
Events with score_eligible=false (e.g. G7 multilateral statements) never
enter the index.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Iterable

from collectors.schema import RECORD_DIRECTIONS, V1_DIRECTIONS
from collectors.timeutil import SITE_TZ_NAME

FORMULA_VERSION = "rolling_30d_v1"
WINDOW_DAYS = 30
TREND_DAYS = 90

DIRECTIONS = ("china_taiwan", "china_japan", "japan_china", "taiwan_china")
DOMAINS = ("military", "economic", "opinion")

# Internal buckets. Displayed as observation levels, not alert/evacuation labels.
GRADE_MAG = {"normal": 0, "elevated": 4, "alert": 8}
GRADE_TO_OBS = {"normal": 1, "elevated": 2, "alert": 3}

# Military magnitude add-ons apply only when the number is quoted in a primary source.
AIRCRAFT_STEP = 10
SHIP_STEP = 5
COUNT_CAP = 4
CARRIER_OR_TERRITORIAL = 6
OUTLYING_ISLAND = 5

ECON_MAG = {
    "sanctions_export_control_ban": 12,
    "tariff_investigation": 8,
    "advisory_warning": 5,
    "default": 8,
}

OPINION_MAG = {
    "protest_demarche": 6,
    "official_statement": 3,
    "disinformation_attribution": 4,
    "default": 3,
}


def parse_day(value: str) -> date:
    return date.fromisoformat(value[:10])


def observation_level(index: float | None) -> int | None:
    """Map a 30-day index to observation level 1–4. None when the cell is not scored."""
    if index is None:
        return None
    if index <= 0:
        return 1
    if index < 15:
        return 2
    if index < 40:
        return 3
    return 4


def event_observation_level(event: dict) -> int:
    """Per-event observation level 1–3 from the internal grade; 4 when territorial/carrier tags apply."""
    level = GRADE_TO_OBS.get(event.get("grade") or "", 1)
    tags = set(event.get("tags") or [])
    if level >= 3 and ("carrier" in tags or "territorial_sea" in tags):
        return 4
    return level


def is_jcg_monthly_aggregate(event: dict) -> bool:
    """Month-total JCG tables are replaced by the daily series for scoring."""
    if event.get("direction") != "china_japan" or event.get("domain") != "military":
        return False
    assets = event.get("assets") or {}
    if (assets.get("days") or 0) >= 20:
        return True
    for src in event.get("sources") or []:
        url = src.get("url") or ""
        if "kaiho.mlit.go.jp" in url and "data_R" in url and (assets.get("ships") or 0) >= 50:
            return True
    return False


def is_score_eligible(event: dict) -> bool:
    if event.get("score_eligible") is False:
        return False
    if event.get("withdrawn"):
        return False
    if event.get("direction") in RECORD_DIRECTIONS:
        return False
    if is_jcg_monthly_aggregate(event):
        return False
    return True


def jcg_daily_magnitude(row: dict) -> float:
    mag = 0.0
    if row.get("contiguous_zone_ships"):
        mag += 1.0
    if row.get("territorial_sea_ships"):
        mag += 6.0
    return mag


def recency(age_days: int) -> float:
    if age_days <= 7:
        return 1.0
    if age_days <= 14:
        return 0.70
    if age_days <= 29:
        return 0.40
    return 0.0


def magnitude(event: dict) -> float:
    domain = event.get("domain")
    if domain == "military":
        mag = GRADE_MAG.get(event.get("grade") or "", 4)
        assets = event.get("assets") or {}
        aircraft = assets.get("aircraft") or 0
        ships = assets.get("ships") or 0
        mag += min(COUNT_CAP, (aircraft / AIRCRAFT_STEP) + (ships / SHIP_STEP))
        tags = set(event.get("tags") or [])
        if "carrier" in tags or "territorial_sea" in tags:
            mag += CARRIER_OR_TERRITORIAL
        if event.get("indicator") == "outlying_island_pressure_airspace":
            mag += OUTLYING_ISLAND
        return mag
    if domain == "economic":
        return ECON_MAG.get(event.get("action_kind") or "default", ECON_MAG["default"])
    if domain == "opinion":
        return OPINION_MAG.get(event.get("action_kind") or "default", OPINION_MAG["default"])
    return 0.0


def daily_contribution(event: dict) -> float:
    return magnitude(event)


def index_on(
    events: Iterable[dict],
    direction: str,
    domain: str,
    as_of: date,
    jcg_daily: list[dict] | None = None,
) -> float | None:
    if direction in RECORD_DIRECTIONS:
        return None
    total = 0.0
    start = as_of - timedelta(days=WINDOW_DAYS - 1)
    for event in events:
        if event.get("direction") != direction or event.get("domain") != domain:
            continue
        if not is_score_eligible(event):
            continue
        day = parse_day(event.get("occurred_at") or event.get("published_at"))
        if day < start or day > as_of:
            continue
        age = (as_of - day).days
        total += magnitude(event) * recency(age)
    if jcg_daily and direction == "china_japan" and domain == "military":
        for row in jcg_daily:
            if row.get("verified") is False:
                continue
            day = parse_day(row["date"])
            if day < start or day > as_of:
                continue
            total += jcg_daily_magnitude(row) * recency((as_of - day).days)
    return min(100.0, round(total, 1))


def build_scores(events: list[dict], as_of: date, jcg_daily: list[dict] | None = None) -> dict:
    jcg_by_day = {}
    for row in jcg_daily or []:
        jcg_by_day[row.get("date")] = row
    cells = []
    for direction in DIRECTIONS:
        for domain in DOMAINS:
            scored = direction not in RECORD_DIRECTIONS
            trend = []
            daily = []
            for i in range(TREND_DAYS - 1, -1, -1):
                day = as_of - timedelta(days=i)
                idx = index_on(events, direction, domain, day, jcg_daily=jcg_daily) if scored else None
                mag = 0.0
                count = 0
                for event in events:
                    if event.get("direction") != direction or event.get("domain") != domain:
                        continue
                    if event.get("withdrawn"):
                        continue
                    ed = parse_day(event.get("occurred_at") or event.get("published_at"))
                    if ed == day:
                        mag += daily_contribution(event)
                        count += 1
                if direction == "china_japan" and domain == "military":
                    row = jcg_by_day.get(day.isoformat())
                    if row:
                        mag += jcg_daily_magnitude(row)
                trend.append(
                    {
                        "date": day.isoformat(),
                        "index": idx,
                        "event_count": count,
                    }
                )
                daily.append({"date": day.isoformat(), "magnitude": round(mag, 1), "event_count": count})
            last_idx = trend[-1]["index"] if trend else (0 if scored else None)
            cells.append(
                {
                    "direction": direction,
                    "domain": domain,
                    "view": "index" if scored else "record",
                    "scored": scored,
                    "coverage": "ok" if scored else "insufficient",
                    "index": last_idx,
                    "observation_level": observation_level(last_idx) if scored else None,
                    "trend": trend,
                    "daily": daily,
                }
            )
    return {
        "schema_version": 1,
        "formula_version": FORMULA_VERSION,
        "scoring_policy": "record_view_v1",
        "as_of": as_of.isoformat(),
        "as_of_timezone": SITE_TZ_NAME,
        "timezone": SITE_TZ_NAME,
        "window_days": WINDOW_DAYS,
        "v1_directions": list(V1_DIRECTIONS),
        "record_directions": list(RECORD_DIRECTIONS),
        "jcg_daily": [
            {
                "date": row.get("date"),
                "contiguous_zone_ships": row.get("contiguous_zone_ships") or 0,
                "territorial_sea_ships": row.get("territorial_sea_ships") or 0,
            }
            for row in (jcg_daily or [])
            if row.get("verified") is not False
        ],
        "cells": cells,
        "disclaimer": (
            "The index measures recorded official evidence published by Japan, Taiwan "
            "or the United States. It does not measure intent, capability, or truth. "
            "v1 covers China→Japan and China→Taiwan only. Japan→China and Taiwan→China "
            "are out of v1 and are not shown."
        ),
    }
