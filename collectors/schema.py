"""Canonical vocabulary. One published row is one actor/target/domain event, not one article."""

from __future__ import annotations

import hashlib
import re
from typing import Iterable

DIRECTIONS = ("china_taiwan", "china_japan", "japan_china", "taiwan_china")
# v1 public surface. japan_china and taiwan_china stay in DIRECTIONS for dormant collectors.
V1_DIRECTIONS = ("china_taiwan", "china_japan")
DOMAINS = ("military", "economic", "opinion")
SOURCE_COUNTRIES = ("japan", "taiwan", "united_states")
# Internal magnitude buckets only. UI shows observation levels 1–4, never alert/evacuation wording.
GRADES = ("normal", "elevated", "alert")
LANGUAGE_METADATA_FIELDS = frozenset({"master_lang", "title_origin", "summary_origin"})


def without_language_metadata(record: dict) -> dict:
    """Keep all event fields except the retired language-provenance metadata."""
    return {key: value for key, value in record.items() if key not in LANGUAGE_METADATA_FIELDS}

# Editorial byline. No Chinese-language name yet — zh-Hant uses the English form.
EDITORIAL = {
    "en": "Daylight Desk",
    "ja": "デイライト・デスク",
    "zh-Hant": "Daylight Desk",
}
COPYRIGHT_LINE = "© Daylight Desk"
CORRECTIONS_CONTACT = "daylight.editor@proton.me"

# Dormant in v1: not shown on public pages. Scoring still treats them as an unscored record.
RECORD_DIRECTIONS = ("japan_china", "taiwan_china")

# Language-specific names on the site. Map layers stay unlabeled.
# English first mention is alphabetical. Later English mentions: the islands.
# Quotes keep source wording.
ISLANDS_JA = "尖閣諸島"
ISLANDS_ZH = "釣魚臺列嶼"
ISLANDS_EN = "Diaoyutai / Senkaku Islands"
ISLANDS_NEUTRAL = {"ja": "当該諸島", "en": "the islands", "zh-Hant": "該島群"}

# China→Taiwan military starting taxonomy (owner's 11 indicators).
CT_MILITARY_INDICATORS = (
    "travel_advisories",
    "naval_deployment",
    "coast_guard_activity",
    "gps_interference",
    "adiz_activity",
    "notam",
    "forward_deployment",
    "maritime_militia",
    "roro_civilian_ship_requisition",
    "outlying_island_pressure_airspace",
    "subsea_cables",
)

# Named on the method page. Not scored and not shown as indicators in v1.
V1_NOT_YET_CALCULATED = ("freight", "semiconductors")

PRIMARY_HOST_HINTS = (
    "mnd.gov.tw",
    "mna.mnd.gov.tw",
    "cga.gov.tw",
    "mac.gov.tw",
    "ws.mac.gov.tw",
    "mofa.gov.tw",
    "moea.gov.tw",
    "service.mof.gov.tw",
    "mod.go.jp",
    "kaiho.mlit.go.jp",
    "mofa.go.jp",
    "meti.go.jp",
    "maff.go.jp",
    "customs.go.jp",
    "e-stat.go.jp",
    "state.gov",
    "defense.gov",
    "war.gov",
    "ustr.gov",
    "bis.doc.gov",
    "treasury.gov",
    "uscc.gov",
    "commerce.gov",
)

CHINA_POSITION_HOST_HINTS = (
    "mod.gov.cn",
    "eng.mod.gov.cn",
    "mfa.gov.cn",
    "fmprc.gov.cn",
    "gwytb.gov.cn",
    "ccg.gov.cn",
    "mofcom.gov.cn",
    "npc.gov.cn",
    "gov.cn",
    "china-embassy.gov.cn",
    "china-mission.gov.cn",
    "news.cn",
)


def event_id(*parts: str) -> str:
    raw = "|".join(parts)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


_FW = str.maketrans("０１２３４５６７８９", "0123456789")


def squash(text: str) -> str:
    return re.sub(r"\s+", "", (text or "").translate(_FW))


def numbers_in(obj) -> list[int]:
    found: list[int] = []
    if obj is None:
        return found
    if isinstance(obj, bool):
        return found
    if isinstance(obj, int):
        found.append(obj)
        return found
    if isinstance(obj, dict):
        for v in obj.values():
            found.extend(numbers_in(v))
        return found
    if isinstance(obj, (list, tuple)):
        for v in obj:
            found.extend(numbers_in(v))
        return found
    return found


def quote_contains_number(quotes: Iterable[str], n: int) -> bool:
    blob = squash("".join(quotes))
    return str(n) in blob


def is_primary_url(url: str) -> bool:
    host = (url or "").lower()
    return any(h in host for h in PRIMARY_HOST_HINTS)


def is_china_position_url(url: str) -> bool:
    host = (url or "").lower()
    return any(h in host for h in CHINA_POSITION_HOST_HINTS)
