"""Atomic static export. Approved queue + seed → events.json, scores, RSS, health, sources."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from collectors.authority import score_sources
from collectors.digest import build_notices, build_weekly, week_end_rfc
from collectors.httputil import dump_json
from collectors.queue import APPROVED, _load
from collectors.schema import COPYRIGHT_LINE, CORRECTIONS_CONTACT, EDITORIAL, MASTER_LANG, V1_DIRECTIONS
from collectors.score import FORMULA_VERSION, build_scores, event_observation_level
from collectors.timeutil import (
    SITE_TZ_NAME,
    assert_build_clocks,
    attach_source_zones,
    now_iso,
    now_rfc2822,
    rewrite_obj_timestamps,
    source_date_label,
)
from collectors.titles import FEED_LANGS, polish_titles, short_title
from collectors.validate import Reject, validate_event

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
AS_OF_DEFAULT = date(2026, 12, 5)


def load_approved() -> list[dict]:
    items = []
    seed = DATA / "seed_events.json"
    if seed.exists():
        items.extend(json.loads(seed.read_text(encoding="utf-8")).get("events", []))
    items.extend(_load(APPROVED).get("items", []))
    # Prefer canonical event records over raw queue candidates.
    by_id = {}
    for item in items:
        if item.get("status") == "pending":
            continue
        eid = item.get("id")
        if eid:
            by_id[eid] = item
    return list(by_id.values())


def publish(*, as_of: date | None = None, collector_notes: list[dict] | None = None) -> dict:
    as_of = as_of or AS_OF_DEFAULT
    accepted = []
    rejected = []
    for event in load_approved():
        try:
            validate_event(event)
        except Reject as exc:
            rejected.append({"id": event.get("id"), "reason": str(exc)})
            continue
        score, label = score_sources(event.get("sources") or [])
        event = dict(event)
        event["confidence_score"] = score
        event["confidence"] = label
        event.setdefault("master_lang", MASTER_LANG)
        event["observation_level"] = event_observation_level(event)
        event = attach_source_zones(rewrite_obj_timestamps(event))
        event.pop("draft_note", None)
        event.pop("needs_human_review", None)
        event = polish_titles(event)
        accepted.append(event)

    accepted.sort(key=lambda e: (e.get("occurred_at") or "", e.get("id") or ""), reverse=True)
    dates = [e.get("occurred_at") for e in accepted if e.get("occurred_at")]
    payload = {
        "schema_version": 1,
        "master_lang": MASTER_LANG,
        "publisher": dict(EDITORIAL),
        "copyright": COPYRIGHT_LINE,
        "confidence_policy": "source_priority_v1",
        "formula_version": FORMULA_VERSION,
        "scoring_policy": "record_view_v1",
        "v1_directions": list(V1_DIRECTIONS),
        "timezone": SITE_TZ_NAME,
        "updated_at": now_iso(),
        "as_of": as_of.isoformat(),
        "as_of_timezone": SITE_TZ_NAME,
        "total": len(accepted),
        "date_range": {
            "start": min(dates) if dates else None,
            "end": max(dates) if dates else None,
        },
        "disclaimer": (
            "Every published event cites an official government URL. Japan, Taiwan and "
            "United States records are primary evidence. PRC government texts are labelled "
            "China's own stated position (PRC statement) and are not treated as verified facts. "
            "Numbers appear in a verbatim quote from that source. The index measures "
            "recorded official evidence, not intent or truth. v1 covers China→Japan and "
            "China→Taiwan only. Government data keeps each source's own terms "
            "(for example PDL1.0 for Japan Joint Staff and Japan Coast Guard)."
        ),
        "events": accepted,
        "aliases": {},
    }
    dump_json(DATA / "events.json", payload)
    _write_events_csv(accepted)
    _write_sources_json(accepted)
    jcg_path = DATA / "jcg_daily.json"
    jcg_daily = None
    if jcg_path.exists():
        jcg_daily = json.loads(jcg_path.read_text(encoding="utf-8")).get("daily")
    scores = build_scores(accepted, as_of, jcg_daily=jcg_daily)
    dump_json(DATA / "scores.json", scores)
    public_events = [e for e in accepted if e.get("direction") in V1_DIRECTIONS]
    notices = build_notices(public_events, scores, as_of)
    weekly = build_weekly(public_events, as_of)
    dump_json(DATA / "alerts.json", notices)
    dump_json(DATA / "weekly.json", weekly)
    _write_rss(public_events)
    _write_weekly_rss(weekly)
    dump_json(
        DATA / "health.json",
        {
            "schema_version": 1,
            "timezone": SITE_TZ_NAME,
            "collector_success_at": now_iso(),
            "as_of": as_of.isoformat(),
            "as_of_timezone": SITE_TZ_NAME,
            "published_events": len(accepted),
            "v1_published_events": len([e for e in accepted if e.get("direction") in V1_DIRECTIONS]),
            "rejected_at_publish": rejected,
            "collector_notes": collector_notes or [],
        },
    )
    if not (DATA / "sources.json").exists():
        raise SystemExit("data/sources.json is missing")
    assert_build_clocks(ROOT)
    return {"published": len(accepted), "rejected": rejected}


def _write_events_csv(events: list[dict]) -> None:
    path = DATA / "events.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "id",
                "occurred_at",
                "published_at",
                "direction",
                "domain",
                "title_ja",
                "official_url",
                "source_country",
                "source_role",
                "prc_statement",
                "dimension",
            ]
        )
        for event in events:
            src = (event.get("sources") or [{}])[0]
            writer.writerow(
                [
                    event.get("id") or "",
                    event.get("occurred_at") or "",
                    event.get("published_at") or "",
                    event.get("direction") or "",
                    event.get("domain") or "",
                    (event.get("title") or {}).get("ja") or "",
                    src.get("url") or "",
                    src.get("country") or "",
                    src.get("role") or "",
                    "yes" if event.get("prc_statement") or event.get("allow_china_position_record") else "",
                    event.get("dimension") or "",
                ]
            )


def _write_sources_json(events: list[dict]) -> None:
    from collectors.catalog import SOURCES

    rows = []
    for spec in SOURCES:
        n = sum(1 for e in events if e.get("source_id") == spec["id"] or e.get("collector") == spec["collector"])
        rows.append(
            {
                "id": spec["id"],
                "collector": spec["collector"],
                "name": spec["name"],
                "url": spec["url"],
                "group": spec["country"] if spec["country"] != "china" else "china_stated_position",
                "sector": spec["sector"],
                "type": "official",
                "role": spec["role"],
                "stance": spec.get("stance"),
                "terms": spec.get("terms"),
                "published_events": n,
            }
        )
    dump_json(
        DATA / "sources.json",
        {
            "schema_version": 1,
            "publisher": dict(EDITORIAL),
            "copyright": COPYRIGHT_LINE,
            "updated_at": now_iso(),
            "timezone": SITE_TZ_NAME,
            "total": len(rows),
            "groups": {
                "taiwan": sum(1 for r in rows if r["group"] == "taiwan"),
                "japan": sum(1 for r in rows if r["group"] == "japan"),
                "china_stated_position": sum(1 for r in rows if r["group"] == "china_stated_position"),
            },
            "sources": rows,
            "downloads": {
                "events_json": "data/events.json",
                "events_csv": "data/events.csv",
                "scores_json": "data/scores.json",
                "sources_status": "data/sources_status.json",
            },
        },
    )


FEED_CHANNEL = {
    "ja": {
        "events_title": f"圧力モニター（{EDITORIAL['ja']}）",
        "weekly_title": f"圧力モニター 週次要約（{EDITORIAL['ja']}）",
        "events_desc": (
            f"編集：{EDITORIAL['ja']}。第1版は中→日と中→台のみ。"
            f"日本・台湾・米国政府の一次公表に基づく観測記録。通知は本サイトとRSSのみ。"
            f"訂正：{CORRECTIONS_CONTACT}"
        ),
        "weekly_desc": (
            f"編集：{EDITORIAL['ja']}。週次要約。RSSを自分でメールに変換できる。"
            f"本サイトはメールを送らない。訂正：{CORRECTIONS_CONTACT}"
        ),
        "events_file": "feed.xml",
        "weekly_file": "weekly.xml",
    },
    "zh-Hant": {
        "events_title": f"壓力監測（{EDITORIAL['zh-Hant']}）",
        "weekly_title": f"壓力監測 每週摘要（{EDITORIAL['zh-Hant']}）",
        "events_desc": (
            f"編輯：{EDITORIAL['zh-Hant']}。第1版僅涵蓋中→日與中→臺。"
            f"依據日本、臺灣與美國政府一次公布的觀測紀錄。通知僅在本站與RSS。"
            f"更正：{CORRECTIONS_CONTACT}"
        ),
        "weekly_desc": (
            f"編輯：{EDITORIAL['zh-Hant']}。每週摘要。可自行將RSS轉成郵件。"
            f"本站不寄送郵件。更正：{CORRECTIONS_CONTACT}"
        ),
        "events_file": "feed-zh-Hant.xml",
        "weekly_file": "weekly-zh-Hant.xml",
    },
    "en": {
        "events_title": f"Pressure Monitor ({EDITORIAL['en']})",
        "weekly_title": f"Pressure Monitor weekly summary ({EDITORIAL['en']})",
        "events_desc": (
            f"Edited by {EDITORIAL['en']}. Version 1 covers China→Japan and China→Taiwan only. "
            f"A record of official publications by the governments of Japan, Taiwan and the United States. "
            f"Notices appear only on this site and in RSS. Corrections: {CORRECTIONS_CONTACT}"
        ),
        "weekly_desc": (
            f"Edited by {EDITORIAL['en']}. Weekly summary. You can turn the RSS feed into email yourself. "
            f"This site does not send email. Corrections: {CORRECTIONS_CONTACT}"
        ),
        "events_file": "feed-en.xml",
        "weekly_file": "weekly-en.xml",
    },
}

DIR_CAT = {
    "china_taiwan": {"ja": "中 → 台", "en": "China → Taiwan", "zh-Hant": "中 → 臺"},
    "china_japan": {"ja": "中 → 日", "en": "China → Japan", "zh-Hant": "中 → 日"},
}
DOM_CAT = {
    "military": {"ja": "軍事", "en": "Military", "zh-Hant": "軍事"},
    "economic": {"ja": "経済", "en": "Economic", "zh-Hant": "經濟"},
    "opinion": {"ja": "世論／情報", "en": "Opinion / information", "zh-Hant": "輿論／資訊"},
}


def _rss_wrap(title: str, link: str, description: str, items: list[str], language: str) -> str:
    body = "\n".join(items)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{escape(title)}</title>
    <link>{escape(link)}</link>
    <description>{escape(description)}</description>
    <copyright>{escape(COPYRIGHT_LINE)}</copyright>
    <language>{escape(language)}</language>
    <lastBuildDate>{escape(now_rfc2822())}</lastBuildDate>
{body}
  </channel>
</rss>
"""


def _event_link(event: dict) -> str:
    for src in event.get("sources") or []:
        if src.get("role") == "primary" and src.get("url"):
            return src.get("url") or ""
    for src in event.get("sources") or []:
        if src.get("role") == "china_stated_position" and src.get("url"):
            return src.get("url") or ""
    return ""


def _write_rss(events: list[dict]) -> None:
    for lang in FEED_LANGS:
        meta = FEED_CHANNEL[lang]
        items = []
        for event in events:
            title = short_title(event, lang)
            summary = escape((event.get("summary") or {}).get(lang) or (event.get("title") or {}).get(lang) or "")
            pub = source_date_label(event.get("occurred_at") or "", event.get("occurred_at_zone") or "")
            direction = DIR_CAT.get(event.get("direction") or "", {}).get(lang) or event.get("direction") or ""
            domain = DOM_CAT.get(event.get("domain") or "", {}).get(lang) or event.get("domain") or ""
            items.append(
                f"""    <item>
      <title>{escape(title)}</title>
      <link>{escape(_event_link(event))}</link>
      <guid isPermaLink="false">pressure-monitor:{escape(event.get('id') or '')}</guid>
      <pubDate>{escape(pub)}</pubDate>
      <category>{escape(direction)}</category>
      <category>{escape(domain)}</category>
      <description>{summary}</description>
    </item>"""
            )
        xml = _rss_wrap(meta["events_title"], "./", meta["events_desc"], items, lang)
        (ROOT / meta["events_file"]).write_text(xml, encoding="utf-8")


def _write_weekly_rss(weekly: dict) -> None:
    for lang in FEED_LANGS:
        meta = FEED_CHANNEL[lang]
        items = []
        for week in weekly.get("weeks") or []:
            title = (week.get("title") or {}).get(lang) or week.get("id")
            summary = escape((week.get("summary") or {}).get(lang) or "")
            end = date.fromisoformat(week["end"])
            items.append(
                f"""    <item>
      <title>{escape(title)}</title>
      <link>./weekly.html#{escape(week.get('id') or '')}</link>
      <guid isPermaLink="false">pressure-monitor-week:{escape(week.get('id') or '')}</guid>
      <pubDate>{escape(week_end_rfc(end))}</pubDate>
      <description>{summary}</description>
    </item>"""
            )
        xml = _rss_wrap(meta["weekly_title"], "./weekly.html", meta["weekly_desc"], items, lang)
        (ROOT / meta["weekly_file"]).write_text(xml, encoding="utf-8")
