"""CN-01 PRC MFA regular press conferences. Labelled as a PRC statement."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, extract_main_text, hrefs, in_window, parse_cn_date, strip_html

SOURCE_ID = "CN-01"
LIST_URLS = (
    "https://www.mfa.gov.cn/web/fyrbt_673021/jzhsl_673025/",
    "https://www.mfa.gov.cn/web/wjdt_674879/fyrbt_674889/",
    "https://www.fmprc.gov.cn/eng/xw/fyrbt/lxjzh/",
)
JP_TW = re.compile(r"日本|台湾|台灣|臺湾")


def _classify(text: str) -> str | None:
    has_jp = "日本" in text
    has_tw = any(tok in text for tok in ("台湾", "台灣", "臺湾"))
    if has_jp and not has_tw:
        return "china_japan"
    if has_tw and not has_jp:
        return "china_taiwan"
    if has_jp and has_tw:
        return "china_japan"
    return None


def parse_article(url: str, html: str) -> dict | None:
    full = strip_html(html)
    text = extract_main_text(html) or full
    direction = _classify(full)
    if not direction:
        return None
    published = parse_cn_date(full) or parse_cn_date(text)
    if not in_window(published):
        return None
    idx = None
    for tok in ("日本", "台湾", "台灣"):
        j = text.find(tok)
        if j >= 0:
            idx = j if idx is None else min(idx, j)
    quote = clip(text, 500, start=max(0, (idx or 0) - 20))
    if not JP_TW.search(quote):
        quote = clip(text, 500)
    target = {"ja": "日本" if direction == "china_japan" else "台湾",
              "en": "Japan" if direction == "china_japan" else "Taiwan",
              "zh-Hant": "日本" if direction == "china_japan" else "臺灣"}
    title = {
        "ja": f"中国側の公式立場：外交部定例記者会見（{published}、{target['ja']}）",
        "en": f"PRC statement: MFA regular press conference ({published}, {target['en']})",
        "zh-Hant": f"中方表態：外交部例行記者會（{published}、{target['zh-Hant']}）",
    }
    return {
        "id": event_id("cn_mfa", url, published or "", direction),
        "source_id": SOURCE_ID,
        "url": url,
        "direction": direction,
        "domain": "opinion",
        "grade": "elevated",
        "occurred_at": published,
        "published_at": published,
        "quote": quote,
        "title": title,
        "summary": title,
        "publisher": "Ministry of Foreign Affairs of the PRC",
        "country": "china",
        "collector": "china_mfa",
        "prc_statement": True,
        "assets": {},
    }


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "china_mfa",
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
    article_urls = hrefs(listing.text(), listing.url, r"2026(?:10|11|12)/t2026\d{2}")
    article_urls = [u for u in article_urls if not u.endswith((".css", ".js", ".png"))][:10]
    candidates = []
    for url in article_urls:
        res = fetch(url, accept="text/html")
        http.append(evidence(res))
        if not res.ok:
            continue
        parsed = parse_article(url, res.text())
        if parsed:
            notes["parsed"] += 1
            candidates.append(parsed)
    notes["status"] = "opened" if candidates else "partial"
    if not candidates:
        notes["notes"] = "listing opened; no in-window Japan/Taiwan Q&A parsed"
    return candidates, notes
