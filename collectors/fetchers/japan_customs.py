"""JP-09 Japan Customs trade-statistics announcement page (Shift_JIS)."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import AS_OF, clip, extract_main_text, parse_reiwa, strip_html

SOURCE_ID = "JP-09"
URL = "https://www.customs.go.jp/toukei/info/index.htm"
TABLE = "https://www.customs.go.jp/toukei/info/tsdl.htm"


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "japan_customs",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    res = fetch(URL, accept="text/html")
    http.append(evidence(res))
    table = fetch(TABLE, accept="text/html")
    http.append(evidence(table))
    if not res.ok:
        notes["blocked"] = bool(res.blocked)
        notes["status"] = "blocked"
        return [], notes
    html = res.text("shift_jis")
    full = strip_html(html)
    text = extract_main_text(html) or full
    published = parse_reiwa(text) or parse_reiwa(full) or AS_OF.isoformat()
    m = re.search(r"令和\s*[0-9０-９]+\s*年\s*[0-9０-９]+\s*月分", text) or re.search(r"令和\s*[0-9０-９]+\s*年\s*[0-9０-９]+\s*月分", full)
    month_label = m.group(0) if m else "貿易統計"
    quote = clip(text, 500)
    candidates = [
        {
            "id": event_id("customs_jp", URL, published),
            "source_id": SOURCE_ID,
            "url": URL,
            "direction": "china_japan",
            "domain": "economic",
            "grade": "normal",
            "occurred_at": published,
            "published_at": published,
            "quote": quote if "貿易" in quote or "統計" in quote else clip(text, 500),
            "title": {
                "ja": f"財務省貿易統計：{month_label}（日本側の公式立場）",
                "en": f"Japan Customs trade statistics: {month_label} (Japan statement)",
                "zh-Hant": f"日本財務省貿易統計：{month_label}（日方表態）",
            },
            "publisher": "Ministry of Finance / Japan Customs",
            "country": "japan",
            "collector": "japan_customs",
            "assets": {},
        }
    ]
    notes["parsed"] = 1
    notes["status"] = "opened" if table.ok or res.ok else "partial"
    if not table.ok:
        notes["status"] = "partial"
        notes["notes"] = "index opened; e-Stat table page not fetched"
    return candidates, notes
