"""Review queue. Collectors append candidates. Nothing here is public."""

from __future__ import annotations

import json
from pathlib import Path

from collectors.httputil import dump_json
from collectors.schema import event_id, without_language_metadata
from collectors.timeutil import now_iso

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / "data" / "queue"
PENDING = QUEUE_DIR / "pending.json"
APPROVED = QUEUE_DIR / "approved.json"
REJECTED = QUEUE_DIR / "rejected.json"


def _load(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "items": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, obj: dict) -> None:
    obj = without_language_metadata(obj)
    if isinstance(obj.get("items"), list):
        obj["items"] = [without_language_metadata(item) for item in obj["items"]]
    dump_json(path, obj)


def known_ids() -> set[str]:
    ids: set[str] = set()
    for path in (PENDING, APPROVED, REJECTED):
        for item in _load(path).get("items", []):
            ids.add(item.get("id") or "")
    events_path = ROOT / "data" / "events.json"
    if events_path.exists():
        data = json.loads(events_path.read_text(encoding="utf-8"))
        for event in data.get("events", []):
            ids.add(event.get("id") or "")
    ids.discard("")
    return ids


def candidate_id(url: str, direction: str, domain: str, occurred_at: str) -> str:
    return event_id("candidate", direction, domain, occurred_at, url)


def append_candidates(candidates: list[dict], *, source_name: str) -> int:
    pending = _load(PENDING)
    existing = {item.get("id") for item in pending["items"]} | known_ids()
    added = 0
    now = now_iso()
    for cand in candidates:
        cid = cand.get("id") or candidate_id(
            cand.get("url") or "",
            cand.get("direction") or "",
            cand.get("domain") or "",
            cand.get("occurred_at") or "",
        )
        if cid in existing:
            continue
        cand["id"] = cid
        cand["queued_at"] = now
        cand["status"] = "pending"
        cand["collector"] = source_name
        pending["items"].append(cand)
        existing.add(cid)
        added += 1
    if added:
        pending["updated_at"] = now
        _save(PENDING, pending)
    return added


def annotate(item_id: str, **fields) -> bool:
    pending = _load(PENDING)
    found = False
    for item in pending["items"]:
        if item.get("id") == item_id:
            item.update(fields)
            found = True
            break
    if found:
        pending["updated_at"] = now_iso()
        _save(PENDING, pending)
    return found


def move(item_id: str, dest: Path, *, note: str = "") -> bool:
    pending = _load(PENDING)
    keep = []
    moved = None
    for item in pending["items"]:
        if item.get("id") == item_id:
            moved = item
        else:
            keep.append(item)
    if moved is None:
        return False
    pending["items"] = keep
    _save(PENDING, pending)
    dest_obj = _load(dest)
    moved["status"] = "approved" if dest == APPROVED else "rejected"
    if note:
        moved["review_note"] = note
    dest_obj["items"].append(moved)
    dest_obj["updated_at"] = now_iso()
    _save(dest, dest_obj)
    return True
