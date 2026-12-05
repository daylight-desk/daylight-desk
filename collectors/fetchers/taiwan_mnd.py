"""TW-01 Taiwan MND daily PLA activity reports. Queue candidates only."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, hrefs, in_window, parse_minguo, strip_html

SOURCE_ID = "TW-01"
LIST_URL = "https://www.mnd.gov.tw/news/plaactlist"
EN_LIST = "https://www.mnd.gov.tw/en/news/plaactlist"
AIR_ZH = re.compile(r"偵獲共機(\d+)架次.*?共艦(\d+)艘(?:及公務船(\d+)艘)?", re.S)
MEDIAN_ZH = re.compile(r"逾越中線[^0-9]{0,24}(\d+)架次")
CROSS_ZH = re.compile(r"進入[^0-9]{0,40}?(\d+)架次")


def parse_page(url: str, html: str) -> dict | None:
    text = strip_html(html)
    if "中共解放軍" not in text and "PLA activities" not in text and "共機" not in text:
        return None
    m = AIR_ZH.search(text)
    if not m:
        return None
    aircraft = int(m.group(1))
    ships = int(m.group(2))
    official = int(m.group(3) or 0)
    median = int(MEDIAN_ZH.search(text).group(1)) if MEDIAN_ZH.search(text) else None
    entered = int(CROSS_ZH.search(text).group(1)) if CROSS_ZH.search(text) else None
    published = parse_minguo(text)
    if not in_window(published):
        return None
    quote = clip(m.group(0), 500)
    title = {
        "ja": f"台湾国防部：共機{aircraft}架次、共艦{ships}艘（{published}、台湾側の公式立場）",
        "en": f"Taiwan MND: {aircraft} PLA aircraft sorties, {ships} PLAN ships ({published}, Taiwan statement)",
        "zh-Hant": f"臺灣國防部：共機{aircraft}架次、共艦{ships}艘（{published}、台方表態）",
    }
    return {
        "id": event_id("mnd", url, str(aircraft), str(ships), published or ""),
        "source_id": SOURCE_ID,
        "url": url,
        "direction": "china_taiwan",
        "domain": "military",
        "indicator": "adiz_activity" if aircraft else "naval_deployment",
        "grade": "alert" if (median or 0) >= 20 or aircraft >= 30 else "elevated",
        "occurred_at": published,
        "published_at": published,
        "assets": {
            "aircraft": aircraft,
            "ships": ships,
            "official_ships": official,
            **({"median_line_sorties": median} if median is not None else {}),
            **({"entered_airspace": entered} if entered is not None else {}),
        },
        "quote": quote,
        "title": title,
        "summary": title,
        "publisher": "Taiwan Ministry of National Defense",
        "country": "taiwan",
        "collector": "taiwan_mnd",
    }


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "taiwan_mnd",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    listing = fetch(LIST_URL, accept="text/html")
    http.append(evidence(listing))
    if listing.blocked and not listing.ok:
        notes["blocked"] = True
        notes["status"] = "blocked"
        return [], notes
    if not listing.ok:
        notes["status"] = "blocked"
        notes["blocked"] = bool(listing.blocked)
        return [], notes
    article_urls = hrefs(listing.text(), LIST_URL, r"/news/plaact/\d+")
    if not article_urls:
        en = fetch(EN_LIST, accept="text/html")
        http.append(evidence(en))
        if en.ok:
            article_urls = hrefs(en.text(), EN_LIST, r"/news/plaact/\d+")
    candidates = []
    for url in article_urls[:12]:
        res = fetch(url, accept="text/html")
        http.append(evidence(res))
        if not res.ok:
            continue
        parsed = parse_page(url, res.text())
        if parsed:
            notes["parsed"] += 1
            candidates.append(parsed)
    if candidates:
        notes["status"] = "opened"
    elif listing.ok:
        notes["status"] = "partial"
        notes["notes"] = "listing opened; no in-window article parsed"
    return candidates, notes
