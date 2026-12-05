"""TW-05 Taiwan MOFA statements RSS. China-related titles only."""

from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, in_window, rfc2822_date, strip_html

SOURCE_ID = "TW-05"
RSS_URL = "https://www.mofa.gov.tw/OpenData.aspx?SN=EF2694551B4BF122"
HINT = re.compile(r"中國|中国|中共|兩岸|两岸|海峽|海峡")


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "taiwan_mofa",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    res = fetch(RSS_URL, accept="application/rss+xml, application/xml, text/xml")
    http.append(evidence(res))
    if not res.ok:
        notes["blocked"] = bool(res.blocked)
        notes["status"] = "blocked"
        return [], notes
    try:
        root = ET.fromstring(res.body)
    except ET.ParseError as exc:
        notes["status"] = "partial"
        notes["notes"] = f"RSS parse error: {exc}"
        return [], notes
    candidates = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = rfc2822_date(item.findtext("pubDate") or "")
        desc = strip_html(item.findtext("description") or "")
        if not HINT.search(title + desc):
            continue
        if not in_window(pub) or not link:
            continue
        quote = clip(title + "。 " + desc, 500)
        candidates.append(
            {
                "id": event_id("mofa_tw", link, pub or ""),
                "source_id": SOURCE_ID,
                "url": link,
                "direction": "china_taiwan",
                "domain": "opinion",
                "grade": "elevated",
                "occurred_at": pub,
                "published_at": pub,
                "quote": quote,
                "title": {
                    "ja": f"台湾外交部：{clip(title, 80)}（台湾側の公式立場）",
                    "en": f"Taiwan MOFA: {clip(title, 80)} (Taiwan statement)",
                    "zh-Hant": f"臺灣外交部：{clip(title, 80)}（台方表態）",
                },
                "publisher": "Ministry of Foreign Affairs, ROC (Taiwan)",
                "country": "taiwan",
                "collector": "taiwan_mofa",
                "assets": {},
            }
        )
        notes["parsed"] += 1
        if notes["parsed"] >= 12:
            break
    notes["status"] = "opened" if candidates else "partial"
    return candidates, notes
