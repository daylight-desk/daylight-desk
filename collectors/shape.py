"""Turn a fetcher candidate into a publishable event. Official government URL required."""

from __future__ import annotations

from collectors.schema import MASTER_LANG, TEXT_ORIGIN, event_id, is_china_position_url, is_primary_url
from collectors.textutil import clip
from collectors.timeutil import SEED_STAMP, zone_for_country
from collectors.titles import STANCE, polish_titles

PRC_LABEL = STANCE["china"]


def _loc(text: str, *, ja: str | None = None, en: str | None = None, zh: str | None = None) -> dict:
    base = (text or "").strip()
    return {"ja": ja or base, "en": en or base, "zh-Hant": zh or base}


def _source_row(cand: dict, *, china: bool) -> dict:
    url = cand.get("url") or ""
    quote = clip(cand.get("quote") or cand.get("summary") or "", 800)
    country = "china" if china else cand.get("country")
    row = {
        "country": country,
        "publisher": cand.get("publisher") or "",
        "url": url,
        "published_at": cand.get("published_at") or cand.get("occurred_at"),
        "quote": quote,
        "role": "china_stated_position" if china else "primary",
        "quote_origin": "source",
        "quote_lang": "source",
    }
    if cand.get("published_at_zone"):
        row["published_at_zone"] = cand["published_at_zone"]
    elif country:
        label = zone_for_country(country)
        if label:
            row["published_at_zone"] = label
    if cand.get("mirror_of"):
        row["mirror_of"] = cand["mirror_of"]
        row["role"] = "secondary"
        row["note"] = "mirror; cite the original official URL"
    return row


def shape_event(cand: dict) -> dict | None:
    url = cand.get("url") or ""
    if not url:
        return None
    china = cand.get("country") == "china" or is_china_position_url(url) or cand.get("prc_statement")
    if china:
        if not is_china_position_url(url) and not cand.get("mirror_of"):
            return None
    else:
        if not is_primary_url(url):
            return None
    occurred = cand.get("occurred_at") or cand.get("published_at")
    published = cand.get("published_at") or occurred
    if not occurred or not published:
        return None
    quote = clip(cand.get("quote") or "", 800)
    if not quote:
        return None
    title = cand.get("title")
    if isinstance(title, dict):
        title_l = {
            "ja": title.get("ja") or title.get("en") or clip(quote, 80),
            "en": title.get("en") or title.get("ja") or clip(quote, 80),
            "zh-Hant": title.get("zh-Hant") or title.get("ja") or title.get("en") or clip(quote, 80),
        }
    else:
        title_l = _loc(str(title or clip(quote, 80)))
        if china and PRC_LABEL["ja"] not in title_l["ja"] and PRC_LABEL["en"] not in title_l["en"]:
            title_l = {
                "ja": f"{PRC_LABEL['ja']}：{title_l['ja']}",
                "en": f"{PRC_LABEL['en']}: {title_l['en']}",
                "zh-Hant": f"{PRC_LABEL['zh-Hant']}：{title_l['zh-Hant']}",
            }
    summary = cand.get("summary")
    if isinstance(summary, dict):
        summary_l = {
            "ja": clip(summary.get("ja") or title_l["ja"], 800) or title_l["ja"],
            "en": clip(summary.get("en") or title_l["en"], 800) or title_l["en"],
            "zh-Hant": clip(summary.get("zh-Hant") or title_l["zh-Hant"], 800) or title_l["zh-Hant"],
        }
    else:
        summary_l = _loc(str(summary or clip(quote, 280)))
        summary_l = {k: clip(v, 800) or v for k, v in summary_l.items()}
    src = _source_row(cand, china=china)
    if china and src.get("role") == "secondary" and cand.get("mirror_of"):
        official = {
            "country": "china",
            "publisher": cand.get("publisher") or "PRC government",
            "url": cand["mirror_of"],
            "published_at": published,
            "quote": quote,
            "role": "china_stated_position",
            "quote_origin": "source",
            "quote_lang": "source",
            "published_at_zone": "UTC+8",
        }
        sources = [official, src]
    else:
        sources = [src]
    perspectives = {
        "japan": {"status": "none"},
        "taiwan": {"status": "none"},
        "united_states": {"status": "none"},
        "china_stated_position": {
            "status": "none",
            "label": "China's own stated position",
        },
    }
    if china:
        perspectives["china_stated_position"] = {
            "status": "found",
            "label": "China's own stated position",
            "publisher": cand.get("publisher") or "",
            "url": cand.get("mirror_of") or url,
            "published_at": published,
            "quote": quote,
            "published_at_zone": "UTC+8",
        }
    else:
        country = cand.get("country")
        if country in perspectives:
            perspectives[country] = {
                "status": "found",
                "publisher": cand.get("publisher") or "",
                "url": url,
                "published_at": published,
                "quote": quote,
            }
    cid = cand.get("id") or event_id(cand.get("collector") or "src", url, occurred)
    event = {
        "id": cid,
        "occurred_at": occurred,
        "published_at": published,
        "disclosed_at": published,
        "direction": cand["direction"],
        "domain": cand["domain"],
        "indicator": cand.get("indicator"),
        "grade": cand.get("grade") or "elevated",
        "title": title_l,
        "summary": summary_l,
        "assets": cand.get("assets") or {},
        "sources": sources,
        "perspectives": perspectives,
        "added_at": SEED_STAMP,
        "updated_at": SEED_STAMP,
        "secondary_sources": [],
        "date_basis": "official_publication",
        "master_lang": MASTER_LANG,
        "score_eligible": cand.get("direction") not in ("japan_china", "taiwan_china"),
        "title_origin": dict(TEXT_ORIGIN),
        "summary_origin": dict(TEXT_ORIGIN),
        "allow_china_position_record": bool(china),
        "prc_statement": bool(china),
        "collector": cand.get("collector") or cand.get("source_id") or "",
        "source_id": cand.get("source_id") or "",
        "tags": list(cand.get("tags") or []),
        "verified": True,
    }
    if cand.get("kind"):
        event["kind"] = cand["kind"]
    if cand.get("dimension"):
        event["dimension"] = cand["dimension"]
    return polish_titles(event)
