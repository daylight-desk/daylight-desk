"""JP-08 MAFF pages on PRC import restrictions affecting Japan. Change-detect HTML."""

from __future__ import annotations

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, extract_main_text, in_window, parse_reiwa, strip_html
from collectors.runclock import resolve_run_day

SOURCE_ID = "JP-08"
URLS = (
    "https://www.maff.go.jp/j/export/e_info/hukushima_kakukokukensa.html",
    "https://www.maff.go.jp/j/shokusan/hq/i-4/china_suisan.html",
)


def run(*, as_of=None) -> tuple[list[dict], dict]:
    as_of = resolve_run_day(as_of)
    http = []
    notes = {
        "source": "japan_maff",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    candidates = []
    opened = 0
    for url in URLS:
        res = fetch(url, accept="text/html")
        http.append(evidence(res))
        if res.blocked:
            notes["blocked"] = True
        if not res.ok:
            continue
        opened += 1
        html = res.text()
        full = strip_html(html)
        if "中国" not in full and "中華人民共和国" not in full:
            continue
        text = extract_main_text(html) or full
        published = parse_reiwa(text)
        if published and not in_window(published, as_of=as_of):
            notes["date_excluded"] = notes.get("date_excluded", 0) + 1
            continue
        if not published:
            notes["missing_source_date"] = notes.get("missing_source_date", 0) + 1
        quote = clip(text, 500)
        candidates.append(
            {
                "id": event_id("maff", url, published) if published else event_id("maff", url, "undated", res.sha256),
                "source_date_status": "parsed" if published else "missing_source_date",
                "original_sha256": res.sha256,
                "source_id": SOURCE_ID,
                "url": url,
                "direction": "china_japan",
                "domain": "economic",
                "grade": "elevated",
                "occurred_at": published,
                "published_at": published,
                "quote": quote,
                "title": {
                    "ja": "農水省：対華の輸入規制ページ（日本側の公式立場）",
                    "en": "Japan MAFF: PRC import-restriction page (Japan statement)",
                    "zh-Hant": "日本農林水產省：對華輸入規制頁（日方表態）",
                },
                "publisher": "Ministry of Agriculture, Forestry and Fisheries of Japan",
                "country": "japan",
                "collector": "japan_maff",
                "assets": {},
            }
        )
        notes["parsed"] += 1
    if candidates:
        notes["status"] = "opened"
    elif opened:
        notes["status"] = "partial"
    else:
        notes["status"] = "blocked"
    return candidates, notes
