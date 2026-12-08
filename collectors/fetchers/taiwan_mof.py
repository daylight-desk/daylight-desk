"""TW-08-alt Taiwan MOF export-value CSV (Big5). Last in-window months vs 中國大陸."""

from __future__ import annotations

import csv
import io
import re
from datetime import timedelta

from collectors.httputil import evidence, fetch
from collectors.schema import event_id
from collectors.textutil import WINDOW_DAYS, clip
from collectors.runclock import resolve_run_day

SOURCE_ID = "TW-08-alt"
URL = "https://service.mof.gov.tw/public/data/statistic/trade/u2010ex.csv"


def _decode(body: bytes) -> str:
    for enc in ("big5", "cp950", "utf-8-sig"):
        try:
            return body.decode(enc)
        except UnicodeDecodeError:
            continue
    return body.decode("big5", errors="replace")


def run(*, as_of=None) -> tuple[list[dict], dict]:
    as_of = resolve_run_day(as_of)
    window_start = as_of - timedelta(days=WINDOW_DAYS)
    http = []
    notes = {
        "source": "taiwan_mof",
        "source_id": SOURCE_ID,
        "http": http,
        "parsed": 0,
        "blocked": False,
        "status": "blocked",
    }
    res = fetch(URL, accept="text/csv, text/plain, */*")
    http.append(evidence(res))
    if not res.ok:
        notes["blocked"] = bool(res.blocked)
        notes["status"] = "blocked"
        return [], notes
    text = _decode(res.body)
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        notes["status"] = "partial"
        return [], notes
    header = rows[0]
    mainland_idx = None
    period_idx = 0
    for i, col in enumerate(header):
        if "中國大陸" in col or "中国大陆" in col:
            mainland_idx = i
        if re.search(r"期別|年月|期間", col):
            period_idx = i
    if mainland_idx is None:
        notes["status"] = "partial"
        notes["notes"] = "CSV opened; mainland column not found"
        return [], notes
    candidates = []
    for row in reversed(rows[1:]):
        if len(row) <= mainland_idx:
            continue
        period = (row[period_idx] if period_idx < len(row) else "").strip()
        value = (row[mainland_idx] or "").strip().replace(",", "")
        # period like 114/10 or 2026/10 or 202610
        published = None
        m = re.search(r"(1[01]\d)[/.-](\d{1,2})", period)
        if m:
            published = f"{int(m.group(1)) + 1911:04d}-{int(m.group(2)):02d}-01"
        m2 = re.search(r"(20\d{2})[/.\-年](\d{1,2})月?", period)
        if m2:
            published = f"{int(m2.group(1)):04d}-{int(m2.group(2)):02d}-01"
        if not published or published < window_start.isoformat()[:7] + "-01":
            continue
        if published > as_of.isoformat():
            continue
        quote = f"{header[period_idx]} {period}；{header[mainland_idx]} {row[mainland_idx]}"
        candidates.append(
            {
                "id": event_id("mof_tw", URL, published, value),
                "source_id": SOURCE_ID,
                "url": URL,
                "direction": "china_taiwan",
                "domain": "economic",
                "grade": "normal",
                "occurred_at": None,
                "published_at": None,
                "reference_period_start": published,
                "source_date_status": "missing_source_date",
                "original_sha256": res.sha256,
                "quote": clip(quote, 400),
                "title": {
                    "ja": f"台湾財政部：対中国大陸輸出 {period}（台湾側の公式立場）",
                    "en": f"Taiwan MOF: exports to mainland {period} (Taiwan statement)",
                    "zh-Hant": f"臺灣財政部：對中國大陸出口 {period}（台方表態）",
                },
                "publisher": "Ministry of Finance, ROC (Taiwan)",
                "country": "taiwan",
                "collector": "taiwan_mof",
                "assets": {},
            }
        )
        notes["parsed"] += 1
        notes["missing_source_date"] = notes.get("missing_source_date", 0) + 1
        if notes["parsed"] >= 3:
            break
    notes["status"] = "opened" if candidates else "partial"
    return candidates, notes
