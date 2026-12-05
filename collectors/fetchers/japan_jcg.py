"""JP-05 Japan Coast Guard monthly contiguous-zone / territorial-sea counts. Queue only."""

from __future__ import annotations

import re

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import clip, pdf_to_text

SOURCE_ID = "JP-05"
INDEX_URL = "https://www.kaiho.mlit.go.jp/mission/senkaku/senkaku.html"
MONTH_PDF = "https://www.kaiho.mlit.go.jp/mission/senkaku/data_R{reiwa}_{month}.pdf"


def parse_month(url: str, text: str, year: int, month: int) -> dict | None:
    if "接続水域" not in text and "尖閣" not in text:
        return None
    compact = re.sub(r"[ \t]+", " ", text)
    trans = str.maketrans("０１２３４５６７８９", "0123456789")
    pairs = re.findall(r"([0-9０-９]{1,2})\s+(\d{1,4})", compact)
    nums = [(int(a.translate(trans)), int(b.translate(trans))) for a, b in pairs]
    days_contig = ships_contig = days_terr = ships_terr = None
    for a, b in nums:
        if 28 <= a <= 31 and b >= 50:
            days_contig, ships_contig = a, b
        if 1 <= a <= 10 and 1 <= b <= 40 and days_contig is not None and (a, b) != (days_contig, ships_contig):
            days_terr, ships_terr = a, b
    if ships_contig is None:
        return None
    published = f"{year:04d}-{month:02d}-{min(days_contig, 28):02d}"
    quote = f"接続水域入域 {days_contig}日 のべ{ships_contig}隻"
    if days_terr is not None:
        quote += f"；領海侵入 {days_terr}日 のべ{ships_terr}隻"
    quote = clip(quote + " " + text, 400)
    title = {
        "ja": f"海保：接続水域のべ{ships_contig}隻（{year}-{month:02d}、日本側の公式立場）",
        "en": f"Japan Coast Guard: {ships_contig} contiguous-zone ship-days ({year}-{month:02d}, Japan statement)",
        "zh-Hant": f"海上保安廳：接續水域共計{ships_contig}艘次（{year}-{month:02d}、日方表態）",
    }
    assets = {"days": days_contig, "ships": ships_contig}
    if days_terr is not None:
        assets["territorial_days"] = days_terr
        assets["territorial_ships"] = ships_terr
    return {
        "id": event_id("jcg", url, published),
        "source_id": SOURCE_ID,
        "url": url,
        "direction": "china_japan",
        "domain": "military",
        "indicator": "coast_guard_activity",
        "grade": "alert" if (days_contig or 0) >= 20 else "elevated",
        "occurred_at": published,
        "published_at": published,
        "assets": assets,
        "quote": quote,
        "title": title,
        "summary": title,
        "publisher": "Japan Coast Guard",
        "country": "japan",
        "collector": "japan_jcg",
        "tags": ["territorial_sea"] if (ships_terr or 0) else [],
    }


def run() -> tuple[list[dict], dict]:
    http = []
    notes = {
        "source": "japan_jcg",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    res = fetch(INDEX_URL, accept="text/html")
    http.append(evidence(res))
    if res.blocked and not res.ok:
        notes["blocked"] = True
        return [], notes
    candidates = []
    for month in (12, 11, 10):
        url = MONTH_PDF.format(reiwa=8, month=month)
        pdf = fetch(url, accept="application/pdf")
        http.append(evidence(pdf))
        if pdf.blocked:
            notes["blocked"] = True
        if not pdf.ok:
            continue
        parsed = parse_month(url, pdf_to_text(pdf.body), 2026, month)
        if parsed:
            notes["parsed"] += 1
            candidates.append(parsed)
    if candidates:
        notes["status"] = "opened"
    elif res.ok:
        notes["status"] = "partial"
    else:
        notes["status"] = "blocked"
        notes["blocked"] = True
    return candidates, notes
