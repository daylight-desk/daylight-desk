"""Compare civil responses with the adjacent earlier observation, not any old hash."""
from datetime import datetime
import json
import re

CIVIL_SOURCES = frozenset({"japan_maff", "japan_customs", "taiwan_mof", "china_mofcom"})


def instant(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timezone missing")
    return dt


def previous_originals(path):
    if not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
        return {}, False
    rows = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("status") == 200:
                if not re.fullmatch(r"[a-f0-9]{64}", row.get("sha256") or ""):
                    raise ValueError("invalid digest")
                rows.setdefault(row["url"], []).append((instant(row["fetched_at_utc"]), row["sha256"]))
    except (ValueError, OSError, AttributeError, KeyError, TypeError):
        return {}, False
    return rows, True


def response_counts(notes, previous, available):
    counts = {"new_originals": 0, "unchanged_originals": 0, "restored_originals": 0, "failed_requests": 0, "unclassified_originals": 0}
    for row in notes.get("http") or []:
        if row.get("status") != 200 or row.get("error") or row.get("skipped"):
            counts["failed_requests"] += 1
            continue
        try:
            at = instant(row["fetched_at_utc"])
            digest = row["sha256"]
            if not available or not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise ValueError("comparison unavailable")
            observations = previous.get(row["url"], [])
            earlier = [(t, h) for t, h in observations if t < at]
            if any(t >= at for t, h in observations):
                raise ValueError("request order not established")
            if not earlier:
                key = "new_originals"
            else:
                last = max(t for t, h in earlier)
                latest = {h for t, h in earlier if t == last}
                if len(latest) != 1:
                    raise ValueError("ambiguous prior observation")
                key = "unchanged_originals" if digest in latest else "restored_originals" if any(h == digest for t, h in earlier) else "new_originals"
            counts[key] += 1
        except (ValueError, KeyError, TypeError, AttributeError):
            counts["unclassified_originals"] += 1
    if notes.get("error") and not notes.get("http"):
        counts["failed_requests"] += 1
    if counts["failed_requests"]:
        state = "partial_or_failed"
    elif counts["unclassified_originals"]:
        state = "insufficient_evidence"
    elif counts["restored_originals"] or counts["new_originals"]:
        state = "changed_originals_require_verification"
    elif counts["unchanged_originals"]:
        state = "unchanged_originals_only_not_review_attestation"
    else:
        state = "not_obtained"
    return {**counts, "outcome": state, "previous_manifest_available": available}
