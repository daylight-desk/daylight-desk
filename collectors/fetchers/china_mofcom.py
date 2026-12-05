"""CN-04 PRC MOFCOM spokesman / policy pages mentioning Japan or Taiwan."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, extract_main_text, hrefs, in_window, parse_cn_date, strip_html

SOURCE_ID = "CN-04"
LIST_URLS = (
    "https://www.mofcom.gov.cn/xwfb/xwfyrth/index.html",
    "https://www.mofcom.gov.cn/xwfb/index.html",
    "https://english.mofcom.gov.cn/",
)
HINT = re.compile(r"日本|台湾|台灣")


def parse_article(url: str, html: str) -> dict | None:
    full = strip_html(html)
    text = extract_main_text(html) or full
    if not HINT.search(full):
        return None
    published = parse_cn_date(full) or parse_cn_date(text)
    if not in_window(published):
        return None
    direction = "china_taiwan" if any(t in full for t in ("台湾", "台灣")) and "日本" not in full else "china_japan"
    idx = min((i for i in (text.find("日本"), text.find("台湾"), text.find("台灣")) if i >= 0), default=0)
    quote = clip(text, 500, start=idx)
    title = {
        "ja": f"中国側の公式立場：商務部（{published}）",
        "en": f"PRC statement: MOFCOM ({published})",
        "zh-Hant": f"中方表態：商務部（{published}）",
    }
    return {
        "id": event_id("cn_mofcom", url, published or "", direction),
        "source_id": SOURCE_ID,
        "url": url,
        "direction": direction,
        "domain": "economic",
        "grade": "elevated",
        "occurred_at": published,
        "published_at": published,
        "quote": quote,
        "title": title,
        "summary": title,
        "publisher": "Ministry of Commerce of the PRC",
        "country": "china",
        "collector": "china_mofcom",
        "prc_statement": True,
        "assets": {},
    }


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "china_mofcom",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    listing = None
    for url in LIST_URLS:
        res = fetch(url, accept="text/html")
        http.append(evidence(res))
        if res.ok:
            listing = res
            break
        if res.blocked:
            notes["blocked"] = True
    if listing is None:
        notes["status"] = "blocked"
        return [], notes
    urls = hrefs(listing.text(), listing.url, r"mofcom\.gov\.cn/.+\.html")[:8]
    candidates = []
    for url in urls:
        res = fetch(url, accept="text/html")
        http.append(evidence(res))
        if not res.ok:
            continue
        parsed = parse_article(url, res.text())
        if parsed:
            notes["parsed"] += 1
            candidates.append(parsed)
    notes["status"] = "opened" if candidates else "partial"
    return candidates, notes
