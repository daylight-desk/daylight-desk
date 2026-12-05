"""TW-04 Taiwan CGA news RSS; keep items naming PRC coast-guard activity."""

from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, in_window, rfc2822_date, strip_html

SOURCE_ID = "TW-04"
RSS_URL = "https://www.cga.gov.tw/GipOpen/wSite/rss?ctNode=650&mp=999"
GREY_URL = "https://www.cga.gov.tw/GipOpen/wSite/np?ctNode=13347&mp=999&idPath=600_13347"
HINT = re.compile(r"中國海警|中国海警|海警船")


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "taiwan_cga",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    res = fetch(RSS_URL, accept="application/rss+xml, application/xml, text/xml")
    http.append(evidence(res))
    grey = fetch(GREY_URL, accept="text/html")
    http.append(evidence(grey))
    if not res.ok:
        notes["blocked"] = bool(res.blocked)
        notes["status"] = "blocked" if res.blocked or not res.ok else "partial"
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
        if not in_window(pub):
            continue
        if not link:
            continue
        quote = clip(title + "。 " + desc, 500)
        row = {
            "id": event_id("cga", link, pub or ""),
            "source_id": SOURCE_ID,
            "url": link,
            "direction": "china_taiwan",
            "domain": "military",
            "indicator": "coast_guard_activity",
            "grade": "elevated",
            "occurred_at": pub,
            "published_at": pub,
            "quote": quote,
            "title": {
                "ja": f"台湾海巡署：{clip(title, 80)}（台湾側の公式立場）",
                "en": f"Taiwan CGA: {clip(title, 80)} (Taiwan statement)",
                "zh-Hant": f"臺灣海巡署：{clip(title, 80)}（台方表態）",
            },
            "publisher": "Taiwan Coast Guard Administration",
            "country": "taiwan",
            "collector": "taiwan_cga",
            "assets": {},
        }
        candidates.append(row)
        notes["parsed"] += 1
        if notes["parsed"] >= 12:
            break
    notes["status"] = "opened" if candidates or res.ok else "partial"
    if res.ok and not candidates:
        notes["status"] = "partial"
        notes["notes"] = "RSS opened; no in-window PRC coast-guard titles"
    return candidates, notes
