"""Rebuild stored event excerpts from raw snapshots, without changing the snapshots."""

from __future__ import annotations

import json
from pathlib import Path

from collectors.textutil import clip, drop_link_junk, extract_main_text, pdf_to_text

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MANIFEST = DATA / "raw" / "manifest.jsonl"
APPROVED = DATA / "queue" / "approved.json"
SEED = DATA / "seed_events.json"


def _is_html(raw: bytes) -> bool:
    head = raw[:2048].lstrip().lower()
    return head.startswith(b"<") or b"<html" in head or b"<!doctype" in head


def _decode(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    if raw[:4] == b"%PDF":
        return "pdf", pdf_to_text(raw)
    kind = "html" if _is_html(raw) else "text"
    for enc in ("utf-8-sig", "utf-8", "cp932", "shift_jis", "gb18030", "big5"):
        try:
            return kind, raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return kind, raw.decode("utf-8", errors="replace")


def snapshot_map() -> dict[str, Path]:
    latest: dict[str, Path] = {}
    if not MANIFEST.exists():
        return latest
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        url, rel = row.get("url"), row.get("path")
        if url and rel:
            latest[url] = ROOT / rel
    return latest


def excerpt_from_snapshot(url: str, snaps: dict[str, Path], limit: int = 800) -> str | None:
    path = snaps.get(url)
    if not path or not path.exists():
        return None
    kind, body = _decode(path)
    if not body:
        return None
    if kind != "html":
        return None
    text = extract_main_text(body) or drop_link_junk(body)
    out = clip(text, limit)
    return out or None


def _set_quote(holder: dict, new: str) -> None:
    if not isinstance(holder, dict):
        return
    if holder.get("quote"):
        holder["quote"] = new


def derived_summary(summary: str, old_quote: str) -> bool:
    s = drop_link_junk(summary or "")
    q = drop_link_junk(old_quote or "")
    if not s:
        return True
    if not q:
        return False
    return s == q or q.startswith(s) or s.startswith(q[:40])


def refresh_event(event: dict, snaps: dict[str, Path]) -> bool:
    sources = event.get("sources") or []
    urls = [s.get("url") for s in sources if s.get("url")]
    old_quote = ""
    for s in sources:
        if s.get("quote"):
            old_quote = s["quote"]
            break
    if not old_quote:
        sm = event.get("summary")
        if isinstance(sm, dict):
            old_quote = sm.get("ja") or sm.get("en") or ""
        elif sm:
            old_quote = str(sm)

    new = None
    for url in urls:
        new = excerpt_from_snapshot(url, snaps, 800)
        if new:
            break
    if not new:
        new = clip(old_quote, 800) if old_quote else ""
    if not new or new == old_quote:
        # still polish summaries that were cut from the (already short) quote
        changed = False
        summary = event.get("summary")
        if isinstance(summary, dict) and new:
            polished = clip(new, 280)
            for lang, val in list(summary.items()):
                if derived_summary(val, old_quote) or val != clip(val, 800):
                    if val != polished:
                        summary[lang] = polished
                        changed = True
        return changed

    for s in sources:
        _set_quote(s, new)
    persp = event.get("perspectives") or {}
    for row in persp.values():
        if isinstance(row, dict) and row.get("status") == "found" and row.get("quote"):
            row["quote"] = new
    if event.get("quote"):
        event["quote"] = new
    summary = event.get("summary")
    polished = clip(new, 280)
    if isinstance(summary, dict):
        for lang, val in list(summary.items()):
            if derived_summary(val, old_quote):
                summary[lang] = polished
    elif not summary:
        event["summary"] = {"ja": polished, "en": polished, "zh-Hant": polished}
    return True


def refresh_store(path: Path, key: str, snaps: dict[str, Path]) -> int:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get(key) or []
    n = 0
    for event in items:
        if refresh_event(event, snaps):
            n += 1
    from collectors.httputil import dump_json

    dump_json(path, data)
    return n


def main() -> int:
    snaps = snapshot_map()
    changed = 0
    if APPROVED.exists():
        changed += refresh_store(APPROVED, "items", snaps)
    if SEED.exists():
        changed += refresh_store(SEED, "events", snaps)
    print(f"refreshed {changed} records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
