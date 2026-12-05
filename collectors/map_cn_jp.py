"""Map inbox China→Japan seed rows onto the Pressure Monitor event schema.

Inbox rows are not already in our schema (summary_ja / source_url / date).
Quotations from those rows are machine drafts of the source, not sentence-checked
verbatim extracts. They are labelled machine_draft.
"""

from __future__ import annotations

import re

from collectors.schema import (
    ISLANDS_EN,
    ISLANDS_JA,
    ISLANDS_NEUTRAL,
    ISLANDS_ZH,
    MASTER_LANG,
    TEXT_ORIGIN,
    is_china_position_url,
    is_primary_url,
)
from collectors.timeutil import attach_source_zones, rewrite_timestamp

DIR_MAP = {"CN→JP": "china_japan", "china_japan": "china_japan"}

# Daily territorial-sea slices of the November JCG monthly PDF already published
# as a month aggregate. Do not publish these three again.
JCG_TERRITORIAL_DUPES = {
    ("2026-11-09", "https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_11.pdf"),
    ("2026-11-26", "https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_11.pdf"),
    ("2026-11-27", "https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_11.pdf"),
}

MACHINE_DRAFT = {
    "ja": "machine_draft",
    "en": "machine_draft",
    "zh-Hant": "machine_draft",
}

NONE = {"status": "none"}
_OLD_CJK_TRIPLE = re.compile(r"尖閣諸島／[^／]+／釣魚臺列嶼")
_EN_FORMS = (
    ISLANDS_EN,
    "Senkaku Islands / Diaoyudao Islands / Diaoyutai Islands",
    "Diaoyutai Islands",
    "Diaoyudao Islands",
)


def _rewrite_cjk(text: str, name: str) -> str:
    return _OLD_CJK_TRIPLE.sub(name, text or "")


def _rewrite_en_first(text: str) -> str:
    out = text or ""
    out = out.replace("Isl" + "ets", "Islands")
    for form in _EN_FORMS:
        out = out.replace(form, ISLANDS_EN)
    return out


def _has_en_islands(text: str) -> bool:
    blob = _rewrite_en_first(text)
    return any(form in blob for form in _EN_FORMS) or ISLANDS_EN in blob


def _neutral_en(text: str) -> str:
    out = _rewrite_en_first(text)
    for form in (ISLANDS_EN, *_EN_FORMS):
        out = out.replace(f"the {form}", "the islands").replace(form, "the islands")
    return out


def looks_like_inbox(item: dict) -> bool:
    return isinstance(item, dict) and "summary_ja" in item and "source_url" in item and "date" in item


def existing_primary_keys(events: list[dict]) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    for event in events:
        day = event.get("occurred_at") or ""
        for src in event.get("sources") or []:
            url = src.get("url") or ""
            if src.get("role") == "primary" and url:
                keys.add((day, url))
    return keys


def is_duplicate(mapped: dict, existing_keys: set[tuple[str, str]]) -> bool:
    day = mapped.get("occurred_at") or ""
    url = mapped.get("url") or ""
    if (day, url) in JCG_TERRITORIAL_DUPES:
        return True
    if (day, url) in existing_keys:
        return True
    return False


def _action_kind(domain: str, text: str) -> str | None:
    blob = text or ""
    if domain == "economic":
        if any(k in blob for k in ("反ダンピング", "anti-dumping", "反傾銷")):
            return "tariff_investigation"
        if any(k in blob for k in ("輸出管理", "export control", "出口管制", "禁運")):
            return "sanctions_export_control_ban"
        return "default"
    if domain == "opinion":
        if any(k in blob for k in ("抗議", "申し入れ", "protest", "嚴正")):
            return "protest_demarche"
        return "official_statement"
    return None


def _military_grade(text: str) -> tuple[str, list[str]]:
    tags: list[str] = []
    if any(k in (text or "") for k in ("領海", "territorial")):
        tags.append("territorial_sea")
        return "alert", tags
    if "空母" in (text or "") or "遼寧" in (text or "") or "carrier" in (text or "").lower():
        tags.append("carrier")
        return "alert", tags
    return "elevated", tags


def map_event(raw: dict) -> dict:
    direction = DIR_MAP.get(raw.get("direction") or "", "")
    domain = raw.get("domain") or ""
    occurred = raw.get("date") or ""
    url = raw.get("source_url") or ""
    ja = _rewrite_cjk(raw.get("summary_ja") or "", ISLANDS_JA)
    en = _rewrite_en_first(raw.get("summary_en") or ja)
    zh = _rewrite_cjk(raw.get("summary_zh_hant") or ja, ISLANDS_ZH).replace(ISLANDS_JA, ISLANDS_ZH)
    org = raw.get("source_org") or ""
    source_type = raw.get("source_type") or ""
    china = source_type == "中方自述" or is_china_position_url(url)
    published = occurred
    if raw.get("report_dates"):
        published = (raw.get("report_dates") or [occurred])[0] or occurred

    title = {"ja": ja, "en": en, "zh-Hant": zh}
    summary = {
        "ja": ja.replace(ISLANDS_JA, ISLANDS_NEUTRAL["ja"]),
        "en": _neutral_en(en) if _has_en_islands(en) else en,
        "zh-Hant": zh.replace(ISLANDS_ZH, ISLANDS_NEUTRAL["zh-Hant"]),
    }
    perspectives = {
        "japan": dict(NONE),
        "taiwan": dict(NONE),
        "united_states": dict(NONE),
        "china_stated_position": {**NONE, "label": "China's own stated position"},
    }
    sources: list[dict] = []

    if china:
        src = {
            "country": "china",
            "publisher": org or "China government",
            "url": url,
            "published_at": published,
            "quote": ja,
            "role": "china_stated_position",
            "label": "China's own stated position",
            "quote_origin": "machine_draft",
            "quote_lang": "source",
        }
        sources.append(src)
        perspectives["china_stated_position"] = {
            "status": "found",
            "publisher": org or "China government",
            "url": url,
            "published_at": published,
            "quote": ja,
            "label": "China's own stated position",
            "note": "China's own stated position. Not a Japan, Taiwan or US primary source.",
        }
        score_eligible = domain in ("economic", "opinion")
        allow_china = True
    else:
        country = "japan" if "go.jp" in url or is_primary_url(url) else "japan"
        src = {
            "country": country if country in ("japan", "taiwan", "united_states") else "japan",
            "publisher": org or "Japan government",
            "url": url,
            "published_at": published,
            "quote": ja,
            "role": "primary",
            "quote_origin": "machine_draft",
            "quote_lang": "ja",
        }
        sources.append(src)
        perspectives["japan"] = {
            "status": "found",
            "publisher": org or "Japan government",
            "url": url,
            "published_at": published,
            "quote": ja,
        }
        score_eligible = True
        allow_china = False

    event: dict = {
        "id": raw.get("id"),
        "occurred_at": occurred,
        "published_at": published,
        "disclosed_at": published,
        "direction": direction,
        "domain": domain,
        "title": title,
        "summary": summary,
        "master_lang": MASTER_LANG,
        "title_origin": dict(MACHINE_DRAFT),
        "summary_origin": dict(MACHINE_DRAFT),
        "needs_human_review": True,
        "draft_note": "machine draft, needs human review",
        "assets": {},
        "sources": sources,
        "perspectives": perspectives,
        "secondary_sources": [],
        "additional_source_urls": list(raw.get("additional_source_urls") or []),
        "report_dates": list(raw.get("report_dates") or []),
        "url": url,
        "verified": bool(raw.get("verified")),
        "checked_at": rewrite_timestamp(raw.get("checked_at") or "") or raw.get("checked_at"),
        "notes": raw.get("notes") or "",
        "dimension": raw.get("dimension"),
        "inbox_source_type": source_type,
        "score_eligible": score_eligible,
        "allow_china_position_record": allow_china,
        "date_basis": "official_publication",
    }
    if domain == "military":
        grade, tags = _military_grade(ja)
        event["grade"] = grade
        event["tags"] = tags
        event["indicator"] = "coast_guard_activity" if "kaiho.mlit.go.jp" in url else "naval_deployment"
        if "無人" in ja or "機" in ja:
            event["indicator"] = "adiz_activity" if "kaiho" not in url else event["indicator"]
    else:
        kind = _action_kind(domain, ja)
        if kind:
            event["action_kind"] = kind
    return attach_source_zones(event)
