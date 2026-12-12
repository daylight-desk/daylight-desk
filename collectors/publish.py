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
from collectors.daily_checks import compile_checks, instant as check_instant, file_bytes as check_file, revalidate_retained, without_run_confirmation
from collectors.coverage_anchor import supported_day, create_replay
from collectors.runclock import capture_run_day
from collectors.schema import COPYRIGHT_LINE, CORRECTIONS_CONTACT, EDITORIAL, V1_DIRECTIONS, without_language_metadata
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


def load_approved(root=None) -> list[dict]:
    items = []
    seed = (root / 'data' if root is not None else DATA) / "seed_events.json"
    if seed.exists():
        items.extend(json.loads(seed.read_text(encoding="utf-8")).get("events", []))
    items.extend(_load(root / 'data/queue/approved.json' if root is not None else APPROVED).get("items", []))
    # Prefer canonical event records over raw queue candidates.
    by_id = {}
    for item in items:
        if item.get("status") == "pending":
            continue
        eid = item.get("id")
        if eid:
            by_id[eid] = item
    return list(by_id.values())


def publish(*, as_of: date | None = None, collector_notes: list[dict] | None = None, check_runs: Path | None = None, replay_output: Path | None = None, run_verifier=None, prepare_release=False, release_output=None) -> dict:
    if prepare_release and (as_of is not None or replay_output is not None):
        raise ValueError('release preparation cannot target a historical replay')
    if prepare_release:
        if release_output is None:
            raise ValueError('release preparation requires a fresh --release-output')
        from collectors.release_copy import create_release_copy
        target = create_release_copy(ROOT, release_output)
        result = _publish_to(target, target / 'data', as_of=supported_day(target), records=load_approved(target),
            collector_notes=collector_notes, check_runs=check_runs, historical_replay=False,
            run_verifier=run_verifier, prepare_release=True)
        return {**result, 'release_output': str(target)}
    if release_output is not None:
        raise ValueError('--release-output requires --prepare-release')
    if (ROOT / ".replay-only.json").exists():
        raise ValueError("replay output cannot be a formal baseline")
    if as_of is not None and replay_output is None:
        raise ValueError("historical replay requires a separate --replay-output")
    if as_of is None and replay_output is not None:
        raise ValueError("--replay-output requires --as-of")
    run_day = capture_run_day(as_of)
    if as_of is None:
        as_of = supported_day(ROOT)
        if as_of > run_day:
            raise ValueError("supported coverage is later than this run")
        return _publish_to(ROOT, DATA, as_of=as_of, records=load_approved(), collector_notes=collector_notes,
                           check_runs=check_runs, historical_replay=False, run_verifier=run_verifier, prepare_release=prepare_release)
    records = load_approved()
    target = create_replay(ROOT, replay_output, as_of)
    return _publish_to(target, target / "data", as_of=as_of, records=records, collector_notes=collector_notes,
                       check_runs=None, historical_replay=True, run_verifier=None)


def _publish_to(root, data, *, as_of, records, collector_notes, check_runs, historical_replay, run_verifier, prepare_release=False):
    input_root = ROOT if historical_replay else root
    from collectors.economic_updates import build_updates, write_updates
    source_updates = build_updates(input_root) if (input_root / 'content/economic_updates.json').exists() else None
    from collectors.latest_information import build_retrieval_index
    retrieval_index = build_retrieval_index(input_root, source_updates)
    from collectors.home_updates import build_home_updates
    if check_runs is not None and check_runs.resolve().is_relative_to(root.resolve()):
        raise ValueError("check evidence must remain outside the published tree")
    daily = compile_checks(check_runs, run_verifier=run_verifier)
    previous_daily = json.loads(check_file(data / "daily_checks.json")) if (data / "daily_checks.json").exists() else None
    if previous_daily:
        if previous_daily.get("timezone") != SITE_TZ_NAME or previous_daily.get("scope") != daily["scope"]:
            raise ValueError("previous daily scope or timezone mismatch")
        # Strip unsupported public confirmation first, as before. A primary
        # lookup then receives this fixed fact record and may fill only proof.
        retained = {record["record_id"]: revalidate_retained(without_run_confirmation(record), run_verifier) for record in previous_daily["records"]}
        retained.update({record["record_id"]: record for record in daily["records"]})
        if len(retained) > 4096:
            raise ValueError("daily history budget reached; no records were discarded")
        daily["records"] = sorted(retained.values(), key=lambda row: (check_instant(row.get("reviewed_at") or row["checked_at"] or row["observed_at"]), row["record_id"]))
    if len(json.dumps(daily, ensure_ascii=False, indent=2).encode("utf-8")) + 1 > 8 * 1024 * 1024:
        raise ValueError("daily output byte budget exceeded; no records were discarded")
    previous = json.loads((data / "events.json").read_text()) if (data / "events.json").exists() else {}
    prior_health = json.loads((data / "health.json").read_text()) if (data / "health.json").exists() else {}
    accepted = []
    rejected = []
    for event in records:
        try:
            validate_event(event)
        except Reject as exc:
            rejected.append({"id": event.get("id"), "reason": str(exc)})
            continue
        score, label = score_sources(event.get("sources") or [])
        event = dict(event)
        event["confidence_score"] = score
        event["confidence"] = label
        event["observation_level"] = event_observation_level(event)
        event = attach_source_zones(rewrite_obj_timestamps(event))
        event.pop("draft_note", None)
        event.pop("needs_human_review", None)
        event = polish_titles(event)
        accepted.append(without_language_metadata(event))

    accepted.sort(key=lambda e: (e.get("occurred_at") or "", e.get("id") or ""), reverse=True)
    content_unchanged = accepted == previous.get("events")
    content_stamp = previous.get("updated_at") if content_unchanged else now_iso()
    dates = [e.get("occurred_at") for e in accepted if e.get("occurred_at")]
    payload = {
        "schema_version": 1,
        "publisher": dict(EDITORIAL),
        "copyright": COPYRIGHT_LINE,
        "confidence_policy": "source_priority_v1",
        "formula_version": FORMULA_VERSION,
        "scoring_policy": "record_view_v1",
        "v1_directions": list(V1_DIRECTIONS),
        "timezone": SITE_TZ_NAME,
        "updated_at": content_stamp,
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
    # Validate before the first output write, using only accepted records.
    home_updates = build_home_updates(input_root, payload, source_updates)
    from collectors.publication import build_publication
    if prepare_release and rejected:
        raise ValueError('release preparation rejected invalid events')
    publication = build_publication(root, accepted, source_updates, home_updates, prepare_release=prepare_release)
    dump_json(data / "events.json", payload)
    _write_events_csv(accepted, data=data)
    _write_sources_json(accepted, content_stamp=content_stamp, data=data)
    jcg_path = data / "jcg_daily.json"
    jcg_daily = None
    if jcg_path.exists():
        jcg_daily = json.loads(jcg_path.read_text(encoding="utf-8")).get("daily")
    public_events = [e for e in accepted if e.get("direction") in V1_DIRECTIONS]
    if historical_replay:
        scores = build_scores(accepted, as_of, jcg_daily=jcg_daily)
        notices = build_notices(public_events, scores, as_of)
        weekly = build_weekly(public_events, as_of)
        dump_json(data / "scores.json", scores)
        dump_json(data / "alerts.json", notices)
        dump_json(data / "weekly.json", weekly)
        _write_rss(public_events, root=root)
        _write_weekly_rss(weekly, root=root)
    else:
        # A new clock date or a civil-only check does not establish global coverage.
        # Retain the supported index, trends, notices and weekly boundary verbatim.
        for name in ("scores.json", "alerts.json", "weekly.json"):
            if not (data / name).is_file():
                raise ValueError("supported coverage export missing: " + name)
        if not content_unchanged:
            _write_rss(public_events, root=root)
    dump_json(data / "daily_checks.json", daily)
    dump_json(data / "latest_retrievals.json", retrieval_index)
    dump_json(data / "home_updates.json", home_updates)
    dump_json(data / "publication.json", publication)
    if source_updates is not None:
        write_updates(data / "economic_updates.json", source_updates)
    dump_json(
        data / "health.json",
        {
            "schema_version": 1,
            "timezone": SITE_TZ_NAME,
            "collector_success_at": prior_health.get("collector_success_at"),
            "content_updated_at": content_stamp,
            "generated_at": now_iso(),
            "last_program_comparison_at": max((r["checked_at"] for r in daily["records"] if r.get("checked_at")), key=check_instant, default=None),
            "last_full_confirmation_at": max((r["confirmation"]["finished_at"] for r in daily["records"] if r.get("state") == "no_new_information" and r.get("confirmation", {}).get("status") == "verified" and len(r.get("confirmed_sources", [])) == 4), key=check_instant, default=None),
            "coverage_held": not historical_replay,
            "historical_replay": historical_replay,
            "as_of": as_of.isoformat(),
            "as_of_timezone": SITE_TZ_NAME,
            "published_events": len(accepted),
            "v1_published_events": len([e for e in accepted if e.get("direction") in V1_DIRECTIONS]),
            "rejected_at_publish": rejected,
            "collector_notes": collector_notes if collector_notes is not None else prior_health.get("collector_notes", []),
        },
    )
    if not (data / "sources.json").exists():
        raise SystemExit("data/sources.json is missing")
    assert_build_clocks(root)
    return {"published": len(accepted), "rejected": rejected}


def _write_events_csv(events: list[dict], *, data=None) -> None:
    data = data if data is not None else DATA
    path = data / "events.csv"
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


def _write_sources_json(events: list[dict], *, content_stamp=None, data=None) -> None:
    data = data if data is not None else DATA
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
        data / "sources.json",
        {
            "schema_version": 1,
            "publisher": dict(EDITORIAL),
            "copyright": COPYRIGHT_LINE,
            "updated_at": content_stamp or now_iso(),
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


def _write_rss(events: list[dict], *, root=None) -> None:
    root = root if root is not None else ROOT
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
        (root / meta["events_file"]).write_text(xml, encoding="utf-8")


def _write_weekly_rss(weekly: dict, *, root=None) -> None:
    root = root if root is not None else ROOT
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
        (root / meta["weekly_file"]).write_text(xml, encoding="utf-8")
