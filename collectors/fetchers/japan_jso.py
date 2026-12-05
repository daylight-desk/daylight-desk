"""JP-03 Japan Joint Staff Office press list and PDFs. Queue only."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, hrefs, in_window, parse_reiwa, pdf_to_text

SOURCE_ID = "JP-03"
PRESS_URL = "https://www.mod.go.jp/js/press/index.html"
ARCHIVE_LIST = (
    "https://web.archive.org/web/20261205072226id_/https://www.mod.go.jp/js/press/index.html"
)
CHINA_HINT = re.compile(r"中国(軍機|海軍|海警|無人機)|中国海軍|中国軍")


def parse_pdf_text(url: str, text: str) -> dict | None:
    if "中国" not in text or "統合幕僚監部" not in text:
        return None
    kind = "air" if "軍機" in text or "無人機" in text else "naval" if "海軍" in text or "艦" in text else None
    if not kind:
        return None
    published = parse_reiwa(text)
    if not in_window(published):
        return None
    quote = clip(text, 700)
    title = {
        "ja": f"統幕：中国{'軍機' if kind == 'air' else '艦艇'}の動向（{published}、日本側の公式立場）",
        "en": f"Japan Joint Staff: PRC {'aircraft' if kind == 'air' else 'naval'} activity ({published}, Japan statement)",
        "zh-Hant": f"日本統合幕僚監部：中國{'軍機' if kind == 'air' else '艦艇'}動向（{published}、日方表態）",
    }
    return {
        "id": event_id("jso", url, kind, published or ""),
        "source_id": SOURCE_ID,
        "url": url,
        "direction": "china_japan",
        "domain": "military",
        "indicator": "adiz_activity" if kind == "air" else "naval_deployment",
        "grade": "elevated",
        "occurred_at": published,
        "published_at": published,
        "quote": quote,
        "title": title,
        "summary": title,
        "publisher": "Japan Joint Staff Office",
        "country": "japan",
        "collector": "japan_jso",
        "kind": kind,
        "assets": {},
    }


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "japan_jso",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
        "terms": None,
    }
    listing = fetch(PRESS_URL, accept="text/html")
    http.append(evidence(listing))
    pdf_urls = []
    if listing.ok:
        pdf_urls = hrefs(listing.text(), PRESS_URL, r"/js/pdf/20\d{2}/p20\d{6}_\d+\.pdf")
    else:
        notes["blocked"] = bool(listing.blocked)
        archive = fetch(ARCHIVE_LIST, accept="text/html")
        http.append(evidence(archive))
        if archive.ok:
            notes["blocked"] = False
            notes["notes"] = "live listing blocked; PDF names from a third-party archive of the official list; PDFs fetched from the official host"
            pdf_urls = hrefs(archive.text(), PRESS_URL, r"/js/pdf/20\d{2}/p20\d{6}_\d+\.pdf")
            pdf_urls = [u.replace("https://web.archive.org/web/", "") for u in pdf_urls]
            cleaned = []
            for u in pdf_urls:
                if "id_/" in u:
                    u = u.split("id_/", 1)[-1]
                if u.startswith("http"):
                    cleaned.append(u)
                elif "/js/pdf/" in u:
                    cleaned.append("https://www.mod.go.jp" + u[u.find("/js/pdf/") :])
            pdf_urls = cleaned
    pdf_urls = [u for u in pdf_urls if "p2026" in u][:12]
    candidates = []
    for url in pdf_urls:
        res = fetch(url, accept="application/pdf")
        http.append(evidence(res))
        if not res.ok:
            continue
        text = pdf_to_text(res.body)
        if not CHINA_HINT.search(text) and "中国" not in text:
            continue
        parsed = parse_pdf_text(url, text)
        if parsed:
            notes["parsed"] += 1
            candidates.append(parsed)
    if candidates:
        notes["status"] = "opened"
    elif listing.ok:
        notes["status"] = "partial"
        notes["notes"] = "listing opened; no in-window China-activity PDF parsed"
    elif any(x.get("status") == 200 for x in http):
        notes["status"] = "partial"
    else:
        notes["status"] = "blocked"
        notes["blocked"] = True
    return candidates, notes
