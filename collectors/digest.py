"""On-site notices and weekly summaries. No social posting, no outbound email."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
from email.utils import format_datetime

from collectors.schema import V1_DIRECTIONS
from collectors.score import parse_day
from collectors.timeutil import SITE_TZ, SITE_TZ_NAME, now_iso

NOTICE_WINDOW_DAYS = 7
WEEKLY_WEEKS = 8

DIR_LABEL = {
    "china_taiwan": {"ja": "中 → 台", "en": "China → Taiwan", "zh-Hant": "中 → 臺"},
    "china_japan": {"ja": "中 → 日", "en": "China → Japan", "zh-Hant": "中 → 日"},
}
DOM_LABEL = {
    "military": {"ja": "軍事", "en": "Military", "zh-Hant": "軍事"},
    "economic": {"ja": "経済", "en": "Economic", "zh-Hant": "經濟"},
    "opinion": {"ja": "世論／情報", "en": "Opinion / information", "zh-Hant": "輿論／資訊"},
}

CHANNELS = {
    "on_site": True,
    "rss": True,
    "social_posting": False,
    "email": False,
}


def T(ja: str, en: str, zh: str) -> dict:
    return {"ja": ja, "en": en, "zh-Hant": zh}


def iso_week_id(day: date) -> str:
    iso = day.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def week_bounds(day: date) -> tuple[date, date]:
    iso = day.isocalendar()
    start = date.fromisocalendar(iso.year, iso.week, 1)
    return start, start + timedelta(days=6)


def week_end_rfc(end: date) -> str:
    return format_datetime(datetime(end.year, end.month, end.day, 18, 0, 0, tzinfo=SITE_TZ))


def _cell_phrase(direction: str, domain: str, lang: str) -> str:
    return f"{DIR_LABEL[direction][lang]} · {DOM_LABEL[domain][lang]}"


def build_notices(events: list[dict], scores: dict, as_of: date) -> dict:
    items: list[dict] = []
    start = as_of - timedelta(days=NOTICE_WINDOW_DAYS - 1)
    for cell in scores.get("cells") or []:
        if cell.get("direction") not in V1_DIRECTIONS:
            continue
        level = cell.get("observation_level")
        if not level or level < 3:
            continue
        direction = cell["direction"]
        domain = cell["domain"]
        items.append(
            {
                "id": f"obs:{direction}:{domain}",
                "kind": "observation_level",
                "direction": direction,
                "domain": domain,
                "observation_level": level,
                "href": f"index.html?dir={direction}&dom={domain}",
                "title": T(
                    f"{_cell_phrase(direction, domain, 'ja')} · 観察レベル {level}／4（30日指数 {cell.get('index') if cell.get('index') is not None else 0}）",
                    f"{_cell_phrase(direction, domain, 'en')} · observation level {level}/4 (30-day index {cell.get('index') if cell.get('index') is not None else 0})",
                    f"{_cell_phrase(direction, domain, 'zh-Hant')} · 觀察等級 {level}／4（30日指數 {cell.get('index') if cell.get('index') is not None else 0}）",
                ),
                "summary": T(
                    "30日指数に基づく観察レベルです。避難や警報の意味はありません。",
                    "Observation level from the 30-day index. It is not an evacuation or warning.",
                    "此為30日指數的觀察等級，不是疏散或警報。",
                ),
            }
        )
    for row in scores.get("jcg_daily") or []:
        if not row.get("territorial_sea_ships"):
            continue
        day = parse_day(row["date"])
        if day < start or day > as_of:
            continue
        items.append(
            {
                "id": f"jcg-territorial:{row['date']}",
                "kind": "territorial_sea",
                "direction": "china_japan",
                "domain": "military",
                "date": row["date"],
                "ships": row.get("territorial_sea_ships") or 0,
                "href": "index.html?dir=china_japan&dom=military",
                "title": T(
                    f"海保の日次：領海（{row['date']}）",
                    f"JCG daily: territorial sea ({row['date']})",
                    f"海保日次：領海（{row['date']}）",
                ),
                "summary": T(
                    f"領海への入域 {row.get('territorial_sea_ships') or 0} 隻が記録された。",
                    f"{row.get('territorial_sea_ships') or 0} ship-times recorded inside territorial sea.",
                    f"記錄領海進入 {row.get('territorial_sea_ships') or 0} 艘次。",
                ),
            }
        )
    seen = set()
    unique = []
    for item in items:
        if item["id"] in seen:
            continue
        seen.add(item["id"])
        unique.append(item)
    return {
        "schema_version": 1,
        "timezone": SITE_TZ_NAME,
        "updated_at": now_iso(),
        "as_of": as_of.isoformat(),
        "as_of_timezone": SITE_TZ_NAME,
        "channels": dict(CHANNELS),
        "published_events": len(events),
        "items": unique,
    }


def _span_ja(start: date, end: date) -> str:
    if start.year == end.year:
        return f"{start.year}年{start.month}月{start.day}日〜{end.month}月{end.day}日"
    return f"{start.year}年{start.month}月{start.day}日〜{end.year}年{end.month}月{end.day}日"


_EN_MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def _span_en(start: date, end: date) -> str:
    if start.year == end.year:
        return f"{start.day} {_EN_MONTHS[start.month - 1]} – {end.day} {_EN_MONTHS[end.month - 1]} {end.year}"
    return (
        f"{start.day} {_EN_MONTHS[start.month - 1]} {start.year} – "
        f"{end.day} {_EN_MONTHS[end.month - 1]} {end.year}"
    )


def _week_title(week_id: str, start: date, end: date) -> dict:
    # week_id stays on the record for anchors; the visible title uses calendar dates only.
    return T(
        f"{_span_ja(start, end)}の週の要約",
        f"Weekly summary, {_span_en(start, end)}",
        f"{_span_ja(start, end)}的每週摘要",
    )


def _week_summary(total: int, counts: list[tuple[str, str, int]]) -> dict:
    if total == 0:
        return T(
            "この週に、検証済みの公式事象はありません。",
            "No verified official events in this week.",
            "本週沒有可核驗的官方事件。",
        )
    ja = [f"中→日と中→台の公表事象は{total}件。"]
    en = [f"{total} published events for China→Japan and China→Taiwan."]
    zh = [f"中→日與中→臺已公布事件共{total}則。"]
    for direction, domain, n in counts:
        if not n:
            continue
        ja.append(f"{_cell_phrase(direction, domain, 'ja')} {n}件。")
        en.append(f"{_cell_phrase(direction, domain, 'en')}: {n}.")
        zh.append(f"{_cell_phrase(direction, domain, 'zh-Hant')} {n}則。")
    return T("".join(ja), " ".join(en), "".join(zh))


def build_weekly(events: list[dict], as_of: date) -> dict:
    weeks = []
    iso = as_of.isocalendar()
    current_start = date.fromisocalendar(iso.year, iso.week, 1)
    public = [e for e in events if e.get("direction") in V1_DIRECTIONS]
    for i in range(WEEKLY_WEEKS):
        start = current_start - timedelta(days=7 * i)
        end = start + timedelta(days=6)
        week_id = iso_week_id(start)
        rows = []
        counter: Counter[tuple[str, str]] = Counter()
        for event in public:
            day = parse_day(event.get("occurred_at") or event.get("published_at") or "")
            if day < start or day > end or day > as_of:
                continue
            rows.append(event)
            counter[(event.get("direction") or "", event.get("domain") or "")] += 1
        counts = [
            (direction, domain, counter.get((direction, domain), 0))
            for direction in V1_DIRECTIONS
            for domain in ("military", "economic", "opinion")
        ]
        weeks.append(
            {
                "id": week_id,
                "week": week_id,
                "start": start.isoformat(),
                "end": end.isoformat(),
                "event_count": len(rows),
                "counts": [
                    {"direction": direction, "domain": domain, "n": n} for direction, domain, n in counts if n
                ],
                "event_ids": [e.get("id") for e in rows if e.get("id")],
                "title": _week_title(week_id, start, end),
                "summary": _week_summary(len(rows), counts),
            }
        )
    return {
        "schema_version": 1,
        "timezone": SITE_TZ_NAME,
        "updated_at": now_iso(),
        "as_of": as_of.isoformat(),
        "as_of_timezone": SITE_TZ_NAME,
        "channels": dict(CHANNELS),
        "weeks": weeks,
    }
