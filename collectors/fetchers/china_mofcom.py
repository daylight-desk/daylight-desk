"""CN-04 PRC MOFCOM spokesman / policy pages mentioning Japan or Taiwan."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, extract_main_text, hrefs, in_window, parse_cn_date, strip_html
from collectors.runclock import resolve_run_day

SOURCE_ID = "CN-04"
LIST_URLS = (
    "https://www.mofcom.gov.cn/xwfb/xwfyrth/index.html",
    "https://www.mofcom.gov.cn/xwfb/index.html",
    "https://english.mofcom.gov.cn/",
)
HINT = re.compile(r"日本|台湾|台灣")


def parse_article(url: str, html: str, *, as_of=None, original_sha256="") -> dict | None:
    as_of = resolve_run_day(as_of)
    full = strip_html(html)
    text = extract_main_text(html) or full
    if not HINT.search(full):
        return None
    published = parse_cn_date(text)
    if published and not in_window(published, as_of=as_of):
        return None
    direction = "china_taiwan" if any(t in full for t in ("台湾", "台灣")) and "日本" not in full else "china_japan"
    idx = min((i for i in (text.find("日本"), text.find("台湾"), text.find("台灣")) if i >= 0), default=0)
    quote = clip(text, 500, start=idx)
    title = {
        "ja": "中国側の公式立場：商務部",
        "en": "PRC statement: MOFCOM",
        "zh-Hant": "中方表態：商務部",
    }
    return {
        "id": event_id("cn_mofcom", url, published or "undated", direction, *([original_sha256] if not published else [])),
        "source_date_status": "parsed" if published else "missing_source_date",
        "original_sha256": original_sha256,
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


def run(*, as_of=None) -> tuple[list[dict], dict]:
    as_of = resolve_run_day(as_of)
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
        parsed = parse_article(url, res.text(), as_of=as_of, original_sha256=res.sha256)
        if parsed:
            notes["parsed"] += 1
            candidates.append(parsed)
            if not parsed["published_at"]:
                notes["missing_source_date"] = notes.get("missing_source_date", 0) + 1
    notes["status"] = "opened" if candidates else "partial"
    return candidates, notes
