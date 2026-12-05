"""JP-08 MAFF pages on PRC import restrictions affecting Japan. Change-detect HTML."""

from __future__ import annotations

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import AS_OF, clip, extract_main_text, parse_reiwa, strip_html

SOURCE_ID = "JP-08"
URLS = (
    "https://www.maff.go.jp/j/export/e_info/hukushima_kakukokukensa.html",
    "https://www.maff.go.jp/j/shokusan/hq/i-4/china_suisan.html",
)


def run() -> tuple[list[dict], dict]:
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
        published = parse_reiwa(text) or parse_reiwa(full) or AS_OF.isoformat()
        quote = clip(text, 500)
        candidates.append(
            {
                "id": event_id("maff", url, published),
                "source_id": SOURCE_ID,
                "url": url,
                "direction": "china_japan",
                "domain": "economic",
                "grade": "elevated",
                "occurred_at": published,
                "published_at": published,
                "quote": quote,
                "title": {
                    "ja": f"農水省：対華の輸入規制ページ（{published}、日本側の公式立場）",
                    "en": f"Japan MAFF: PRC import-restriction page ({published}, Japan statement)",
                    "zh-Hant": f"日本農林水產省：對華輸入規制頁（{published}、日方表態）",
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
