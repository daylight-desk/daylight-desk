"""CN-03 Taiwan Affairs Office press conferences. Labelled 中方表态 / PRC statement."""

from __future__ import annotations

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, hrefs, in_window, parse_cn_date, strip_html

SOURCE_ID = "CN-03"
LIST_URL = "https://www.gwytb.gov.cn/xwdt/xwfb/xwfbh/"
NEWS_URL = "https://www.gwytb.gov.cn/xwdt/"


def parse_article(url: str, html: str) -> dict | None:
    text = strip_html(html)
    if "台湾" not in text and "兩岸" not in text and "两岸" not in text:
        return None
    published = parse_cn_date(text)
    if not in_window(published):
        return None
    idx = text.find("台湾")
    if idx < 0:
        idx = text.find("两岸")
    quote = clip(text[max(0, idx) : idx + 400] if idx >= 0 else text, 500)
    title = {
        "ja": f"中方表态：国台办新闻发布会（{published}）",
        "en": f"PRC statement: TAO press conference ({published})",
        "zh-Hant": f"中方表態：國台辦新聞發布會（{published}）",
    }
    return {
        "id": event_id("cn_tao", url, published or ""),
        "source_id": SOURCE_ID,
        "url": url,
        "direction": "china_taiwan",
        "domain": "opinion",
        "grade": "elevated",
        "occurred_at": published,
        "published_at": published,
        "quote": quote,
        "title": title,
        "summary": title,
        "publisher": "Taiwan Affairs Office of the State Council of the PRC",
        "country": "china",
        "collector": "china_tao",
        "prc_statement": True,
        "assets": {},
    }


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "china_tao",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    listing = fetch(LIST_URL, accept="text/html")
    http.append(evidence(listing))
    if not listing.ok:
        alt = fetch(NEWS_URL, accept="text/html")
        http.append(evidence(alt))
        listing = alt if alt.ok else listing
    if not listing.ok:
        notes["blocked"] = bool(listing.blocked)
        notes["status"] = "blocked"
        return [], notes
    urls = hrefs(listing.text(), listing.url, r"xwfbh|t20\d{8}|20\d{6}")[:10]
    candidates = []
    for url in urls:
        if url.rstrip("/") == listing.url.rstrip("/"):
            continue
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
