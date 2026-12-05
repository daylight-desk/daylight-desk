"""Load extra seed events from a JSON file into the review queue. Does not publish.

The file may be:
- { "events": [ ...same schema as data/seed_events.json... ] }
- { "items": [ ...queue candidates... ] }
- a JSON array of events

Nothing here fetches URLs or calls an LLM. Review still has to approve each row
before `python3 -m collectors publish`.
"""

from __future__ import annotations

import json
from pathlib import Path

from collectors.map_cn_jp import looks_like_inbox, map_event
from collectors.queue import append_candidates
from collectors.schema import DIRECTIONS, DOMAINS, MASTER_LANG, TEXT_ORIGIN


class ImportError(ValueError):
    pass


def load_payload(path: Path) -> list[dict]:
    if not path.is_file():
        raise ImportError(f"file not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        if isinstance(raw.get("events"), list):
            return raw["events"]
        if isinstance(raw.get("items"), list):
            return raw["items"]
    raise ImportError("expected {events: [...]}, {items: [...]}, or a JSON array")


def _as_localized(value, *, fallback: str = "") -> dict:
    if isinstance(value, dict):
        return {
            "ja": value.get("ja") or value.get("en") or fallback,
            "en": value.get("en") or value.get("ja") or fallback,
            "zh-Hant": value.get("zh-Hant") or value.get("ja") or value.get("en") or fallback,
        }
    if isinstance(value, str) and value:
        return {"ja": value, "en": value, "zh-Hant": value}
    return {"ja": fallback, "en": fallback, "zh-Hant": fallback}


def normalize_imported(item: dict, *, source_name: str) -> dict | None:
    """Shape a seed-schema event into a queue candidate. Skip empty shells."""
    if not isinstance(item, dict):
        return None
    if looks_like_inbox(item):
        item = map_event(item)
    direction = item.get("direction") or ""
    domain = item.get("domain") or ""
    sources = item.get("sources") or []
    url = item.get("url") or ""
    if not url:
        for src in sources:
            if src.get("url"):
                url = src["url"]
                break
    if direction not in DIRECTIONS or domain not in DOMAINS:
        return None
    if not url and not item.get("id"):
        return None
    out = dict(item)
    out["url"] = url
    out.setdefault("master_lang", MASTER_LANG)
    if out.get("title"):
        out["title"] = _as_localized(out["title"])
        out.setdefault("title_origin", dict(TEXT_ORIGIN))
    if out.get("summary"):
        out["summary"] = _as_localized(out["summary"])
        out.setdefault("summary_origin", dict(TEXT_ORIGIN))
    out.setdefault("score_eligible", direction not in ("japan_china", "taiwan_china"))
    out["needs_review"] = True
    out["import_source"] = source_name
    return out


def import_file(path: Path, *, source_name: str | None = None) -> dict:
    items = load_payload(path)
    label = source_name or f"import:{path.name}"
    skipped = []
    candidates = []
    for i, item in enumerate(items):
        norm = normalize_imported(item, source_name=label)
        if norm is None:
            skipped.append({"index": i, "id": (item or {}).get("id") if isinstance(item, dict) else None})
            continue
        candidates.append(norm)
    added = append_candidates(candidates, source_name=label)
    return {
        "file": str(path),
        "read": len(items),
        "shaped": len(candidates),
        "queued": added,
        "skipped": skipped,
        "duplicates_or_known": len(candidates) - added,
    }


def ingest_cn_jp(*, seed_path: Path, jcg_path: Path) -> dict:
    """Import inbox seed into the queue, approve verified non-dupes, copy JCG daily, publish."""
    import json
    import shutil

    from collectors.map_cn_jp import existing_primary_keys, is_duplicate
    from collectors.publish import DATA, publish
    from collectors.queue import APPROVED, PENDING, annotate, move, _load

    if not seed_path.is_file():
        raise ImportError(f"file not found: {seed_path}")
    if not jcg_path.is_file():
        raise ImportError(f"file not found: {jcg_path}")

    shutil.copyfile(jcg_path, DATA / "jcg_daily.json")
    imported = import_file(seed_path, source_name="cn_jp_seed")

    events_path = DATA / "events.json"
    existing = []
    if events_path.exists():
        existing = json.loads(events_path.read_text(encoding="utf-8")).get("events", [])
    keys = existing_primary_keys(existing)

    pending_now = list(_load(PENDING).get("items", []))
    stats = {
        "imported": imported,
        "approved": 0,
        "published_new": 0,
        "queued_unverified": [],
        "deduped": [],
        "publish": None,
    }
    for item in pending_now:
        if not str(item.get("id") or "").startswith("cnjp-"):
            continue
        if not item.get("verified"):
            annotate(item["id"], review_note="unverified; left in queue")
            stats["queued_unverified"].append(item["id"])
            continue
        if is_duplicate(item, keys):
            annotate(
                item["id"],
                deduped=True,
                review_note="duplicate of existing seed or JCG monthly territorial-sea slice",
            )
            stats["deduped"].append(item["id"])
            continue
        if move(item["id"], APPROVED, note="prototype import: verified"):
            stats["approved"] += 1

    stats["publish"] = publish()
    stats["published_new"] = stats["approved"]
    return stats
