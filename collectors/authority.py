"""Source-authority score: the strongest accepted source sets the score. Echoes add nothing."""

from __future__ import annotations

from collectors.schema import is_china_position_url, is_primary_url

# Documented policy source_priority_v1 (see methodology.html / README).
TIER_POINTS = {
    "jp_tw_us_primary": 90,
    "china_stated_position": 0,  # never sufficient alone
    "media_thinktank": 50,
    "other": 30,
}

HIGH = 60
MEDIUM = 30


def classify_url(url: str, *, role: str = "primary") -> str:
    if role == "china_stated_position" or is_china_position_url(url):
        return "china_stated_position"
    if is_primary_url(url):
        return "jp_tw_us_primary"
    if role == "secondary":
        return "media_thinktank"
    return "other"


def score_sources(sources: list[dict]) -> tuple[int, str]:
    best = 0
    for src in sources:
        if src.get("role") == "china_stated_position":
            continue
        if src.get("country") not in ("japan", "taiwan", "united_states"):
            continue
        if not is_primary_url(src.get("url") or ""):
            continue
        best = max(best, TIER_POINTS["jp_tw_us_primary"])
    label = "high" if best >= HIGH else "medium" if best >= MEDIUM else "low"
    return best, label
