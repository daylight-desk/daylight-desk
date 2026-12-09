"""Evidence-bound civil checks. Completion is a run record, never an approval."""
from __future__ import annotations
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import stat
import time
from urllib.parse import urlsplit
from collectors.timeutil import SITE_TZ, SITE_TZ_NAME
from collectors.run_evidence import resolve_run

SCOPE = ("japan_maff", "japan_customs", "taiwan_mof", "china_mofcom")
HOSTS = {"japan_maff": {"www.maff.go.jp"}, "japan_customs": {"www.customs.go.jp"},
         "taiwan_mof": {"service.mof.gov.tw"}, "china_mofcom": {"www.mofcom.gov.cn", "english.mofcom.gov.cn"}}


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def digest(body):
    return hashlib.sha256(body).hexdigest()


def instant(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", value):
        raise ValueError("invalid instant")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timezone missing")
    return dt


def swiss(value):
    return instant(value).astimezone(SITE_TZ).replace(microsecond=0).isoformat()


def file_bytes(path, maximum=8 * 1024 * 1024):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
        raise ValueError("evidence must be a bounded regular file")
    return path.read_bytes()


def url_ok(name, value):
    url = urlsplit(value)
    return url.scheme == "https" and url.hostname in HOSTS[name] and not url.username and not url.password and url.port in (None, 443)


def verify_packet(root):
    inputs = {}
    objects = {}
    for name in ("batch.json", "receipt.json", "checkpoint.json"):
        body = file_bytes(root / name)
        inputs[name] = digest(body)
        objects[name] = json.loads(body)
    batch, receipt, checkpoint = (objects[name] for name in ("batch.json", "receipt.json", "checkpoint.json"))
    if any(value.get("schema_version") != 4 for value in (batch, receipt, checkpoint)):
        raise ValueError("unsupported packet schema")
    if not re.fullmatch(r"[a-f0-9]{40}", batch.get("commit", "")) or batch.get("commit") != receipt.get("commit") or batch.get("commit") != checkpoint.get("commit"):
        raise ValueError("batch binding mismatch")
    parent_complete = all((checkpoint.get(key) or {}).get("complete") is True for key in ("history_scan", "parent_manifest_state", "parent_source_status_state"))
    observed = swiss(batch["request_span"]["last"])
    rows = {row["collector"]: row for row in receipt["sources"]}
    batch_rows = {row["collector"]: row for row in batch["sources"]}
    if set(rows) != set(SCOPE) or set(batch_rows) != set(SCOPE) or len(receipt["sources"]) != 4 or len(batch["sources"]) != 4:
        raise ValueError("civil scope mismatch")
    results, bodies, body_bytes, observed_times = [], {}, 0, [instant(observed)]
    for name in SCOPE:
        row, source = rows[name], batch_rows[name]
        requests = source.get("requests") or []
        if not isinstance(requests, list) or len(requests) > 32:
            raise ValueError("request budget exceeded")
        checks, changed, failures = [], 0, 0
        for request in requests:
            observed_times.append(instant(request["fetched_at"]))
            if not url_ok(name, request["url"]):
                raise ValueError("source host mismatch")
            if request.get("status") != 200 or request.get("error") or request.get("skipped"):
                failures += 1
                continue
            sha = request.get("sha256", "")
            if not re.fullmatch(r"[a-f0-9]{64}", sha):
                raise ValueError("invalid original hash")
            expected_path = "data/raw/" + sha[:2] + "/" + sha
            if request.get("path") != expected_path:
                raise ValueError("original path mismatch")
            # Parent folders may not redirect reads through symlinks either.
            if any(p.is_symlink() for p in (root / "data", root / "data/raw", root / "data/raw" / sha[:2])):
                raise ValueError("symlinked original directory")
            if expected_path not in bodies:
                bodies[expected_path] = file_bytes(root / expected_path, 4 * 1024 * 1024)
                body_bytes += len(bodies[expected_path])
                if body_bytes > 64 * 1024 * 1024:
                    raise ValueError("original byte budget exceeded")
            body = bodies[expected_path]
            if digest(body) != sha or len(body) != request.get("bytes"):
                raise ValueError("original integrity mismatch")
            inputs[expected_path] = sha
            original = [item for item in row.get("originals", []) if item.get("url") == request["url"] and item.get("sha256") == sha and instant(item["fetched_at"]) == instant(request["fetched_at"])]
            if len(original) != 1:
                raise ValueError("receipt original binding mismatch")
            comparison = original[0].get("comparison") or {}
            prior = comparison.get("previous") or {}
            unchanged = (comparison.get("state") == "unchanged" and comparison.get("current_sha256") == sha
                         and prior.get("sha256") == sha and prior.get("url") == request["url"]
                         and prior.get("collector") == name and prior.get("integrity_verified") is True
                         and instant(prior["observed_at"]) < instant(request["fetched_at"]))
            checks.append(unchanged)
            changed += comparison.get("state") in {"changed", "restored_older_content"}
        new_requests = all((request.get("batch_evidence") or {}).get("state") == "new"
                           and not (request.get("batch_evidence") or {}).get("parent_evidence_errors")
                           and (request.get("batch_evidence") or {}).get("parent_identity_matches") == 0
                           for request in requests)
        complete = (parent_complete and receipt.get("history_complete") is True and row.get("collection_state") == "success"
                    and source.get("batch_request_state") == "all_new" and bool(requests)
                    and new_requests and len(checks) == len(requests) and all(checks) and not row.get("holds"))
        request_days = sorted({instant(swiss(request["fetched_at"])).date().isoformat() for request in requests})
        category = "unchanged" if complete else "unavailable" if failures or row.get("collection_state") in {"partial", "failed"} else "changed_pending" if changed else "unverified"
        results.append({"source": name, "complete": complete, "unchanged_originals": sum(checks), "collection_days": request_days,
                        "category": category, "changed_originals": changed, "failed_requests": failures,
                        "urls": [request["url"] for request in requests],
                        "reason": "recorded_requests_and_unchanged_originals_verified" if complete else "partial_failed_changed_or_unverified"})
    checked = [row["source"] for row in results if row["complete"]]
    observed = swiss(max(observed_times).isoformat())
    state = "no_new_information" if len(checked) == len(SCOPE) else "partial" if checked else "failed" if all(rows[name].get("collection_state") == "failed" for name in SCOPE) else "unverified"
    result = {"batch_id": batch["commit"], "observed_at": observed, "batch_day": instant(observed).date().isoformat(),
              "scope": list(SCOPE), "checked_sources": checked, "unchecked_sources": [s for s in SCOPE if s not in checked],
              "source_results": results, "result_state": state, "new_verified_events": 0,
              "meaning": "program comparison of selected economic-source material only; not whole-site coverage or server authentication"}
    return result, inputs


def record_completion(root, destination, *, checked_at=None, context="offline_replay"):
    result, inputs = verify_packet(root)
    when = checked_at or datetime.now(timezone.utc).isoformat()
    when = swiss(when)
    if instant(when) < instant(result["observed_at"]) or context not in {"recorded_batch", "offline_replay"}:
        raise ValueError("invalid completion context or time")
    value = {"schema_version": 1, "checked_at": when, "timezone": SITE_TZ_NAME, "context": context,
             "method": "recorded_batch_integrity_and_adjacent_comparison",
             "checker_sha256": digest(Path(__file__).read_bytes()), "inputs": inputs, "result_sha256": digest(encoded(result))}
    with destination.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
    return value


def read_run(root, *, run_verifier=None):
    try:
        batch = json.loads(file_bytes(root / "batch.json"))
        observed = swiss(batch["request_span"]["last"])
        batch_id = batch["commit"]
    except (ValueError, OSError, KeyError, TypeError):
        raise ValueError("no trustworthy batch timestamp; cannot assign a check day")
    record = {"batch_id": batch_id, "observed_at": observed, "checked_at": None,
              "day": instant(observed).date().isoformat(), "batch_day": instant(observed).date().isoformat(),
              "state": "unverified", "checked_sources": [], "unchecked_sources": list(SCOPE), "context": "no_completion_evidence",
              "confirmation": {"status": "none", "reason": "no_program_completion", "confirmed_sources": []}, "confirmed_sources": []}
    has_completion = (root / "completion.json").exists()
    program_identity = None
    try:
        completion = json.loads(file_bytes(root / "completion.json"))
        result, inputs = verify_packet(root)
        if (completion.get("schema_version") != 1 or completion.get("inputs") != inputs or completion.get("result_sha256") != digest(encoded(result))
                or completion.get("checker_sha256") != digest(Path(__file__).read_bytes())
                or completion.get("method") != "recorded_batch_integrity_and_adjacent_comparison"
                or completion.get("timezone") != SITE_TZ_NAME
                or completion.get("context") not in {"recorded_batch", "offline_replay"}):
            raise ValueError("completion binding mismatch")
        checked_at = swiss(completion["checked_at"])
        if instant(checked_at) < instant(observed):
            raise ValueError("completion precedes batch")
        program_identity = digest(encoded({"batch_id": batch_id, "inputs": inputs, "checked_at": checked_at,
                                           "checker_sha256": completion["checker_sha256"], "result_sha256": completion["result_sha256"]}))
        program_day = instant(checked_at).date().isoformat()
        confirmation = resolve_run(run_verifier if completion["context"] != "offline_replay" else None, input_digest=digest(encoded(inputs)), target_day=program_day, sources=SCOPE,
                                   observed_at=observed, compared_at=checked_at, parse_instant=instant, format_swiss=swiss)
        reviewed_at = confirmation.get("finished_at") or checked_at
        day = instant(reviewed_at).date().isoformat()
        fresh = [r["source"] for r in result["source_results"] if r["complete"] and r["collection_days"] == [day]]
        confirmed = [name for name in confirmation["confirmed_sources"] if name in fresh]
        confirmation = {**confirmation, "confirmed_sources": confirmed}
        if confirmation["status"] == "verified" and not confirmed:
            confirmation.update(status="none", reason="no_target_day_sources_confirmed")
        all_days = sorted({d for r in result["source_results"] for d in r["collection_days"]})
        historical = completion["context"] == "offline_replay" or (all_days and day not in all_days)
        state = "historical_review" if historical else "no_new_information" if len(confirmed) == 4 else "partial" if ((fresh and len(fresh) < 4) or (confirmed and len(confirmed) < 4)) else "failed" if result["result_state"] == "failed" else "no_confirmation"
        if historical:
            confirmed = []
            confirmation = {"status": "none", "reason": "historical_material_not_today_confirmation", "confirmed_sources": []}
        record.update(result, checked_at=checked_at, program_compared_at=checked_at, reviewed_at=reviewed_at, day=day, target_day=day,
                      collection_days=all_days, fresh_sources=fresh, confirmed_sources=confirmed, confirmation=confirmation,
                      program_checked_sources=result["checked_sources"], checked_sources=fresh, unchecked_sources=[s for s in SCOPE if s not in fresh],
                      context=completion["context"], state=state)
    except (ValueError, OSError, KeyError, TypeError):
        record["completion_invalid"] = has_completion
    record["record_id"] = program_identity or digest(encoded(record))
    return record


def without_run_confirmation(record):
    """A previous public JSON assertion is not a fresh primary run lookup."""
    value = dict(record)
    value["confirmed_sources"] = []
    value["confirmation"] = {"status": "none", "reason": "not_revalidated_from_primary_run", "confirmed_sources": []}
    if value.get("state") not in {"historical_review", "failed", "unverified", "partial"}:
        value["state"] = "no_confirmation"
    return value


def revalidate_retained(record, verifier=None):
    """Only confirmation may cross the primary lookup boundary.

    Facts and their dates belong to the retained program record. A lookup
    cannot replace them, even with the same record id or by mutating input.
    """
    retained = copy.deepcopy(record)
    retained["confirmed_sources"] = []
    retained["confirmation"] = {"status": "none", "reason": "not_revalidated_from_primary_run", "confirmed_sources": []}
    if verifier is not None and callable(getattr(verifier, "revalidate", None)):
        try:
            value = verifier.revalidate(copy.deepcopy(record))
            proof = value.get("confirmation", {}) if isinstance(value, dict) else {}
            finished = instant(proof["finished_at"])
            if (value.get("record_id") != retained.get("record_id") or proof.get("status") != "verified"
                    or proof.get("execution_status") != "verified"
                    or not re.fullmatch(r"[a-f0-9]{64}", proof.get("run_reference", ""))
                    or not re.fullmatch(r"[a-f0-9]{64}", proof.get("response_digest", ""))
                    or finished > datetime.now(timezone.utc)
                    or finished < instant(retained["checked_at"])
                    or finished.astimezone(SITE_TZ).date().isoformat() != retained["day"]
                    or retained.get("context") != "recorded_batch"):
                return retained
            claims = proof.get("confirmed_sources")
            if not isinstance(claims, list) or len(claims) > 4 or len(set(claims)) != len(claims) or not set(claims).issubset(SCOPE):
                return retained
            eligible = {row["source"] for row in retained.get("source_results", [])
                        if row.get("complete") is True and row.get("category") == "unchanged"
                        and row.get("collection_days") == [retained["day"]]}
            confirmed = [name for name in SCOPE if name in claims and name in eligible]
            if confirmed:
                retained["confirmed_sources"] = confirmed
                retained["confirmation"] = {"status": "verified", "execution_status": "verified",
                    "reason": "primary_run_resolved_by_trusted_host", "finished_at": swiss(proof["finished_at"]),
                    "run_reference": proof["run_reference"], "response_digest": proof["response_digest"], "confirmed_sources": confirmed}
        except Exception:
            pass
    return retained


def compile_checks(directory=None, *, run_verifier=None):
    records = {}
    started = time.monotonic()
    if directory is not None and directory.exists():
        if directory.is_symlink():
            raise ValueError("check directory cannot be a symlink")
        entries = sorted(directory.iterdir())
        if len(entries) > 256:
            raise ValueError("too many check packets")
        for root in entries:
            if time.monotonic() - started > 30:
                raise ValueError("check time budget exceeded; no records were discarded")
            if root.is_symlink() or not root.is_dir():
                raise ValueError("check packet must be a directory")
            record = read_run(root, run_verifier=run_verifier)
            records[record["record_id"]] = record
        if time.monotonic() - started > 30:
            raise ValueError("check time budget exceeded; no records were discarded")
    return {"schema_version": 2, "timezone": SITE_TZ_NAME, "scope": list(SCOPE),
            "records": sorted(records.values(), key=lambda r: (instant(r.get("reviewed_at") or r["checked_at"] or r["observed_at"]), r["record_id"]))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record a local offline civil packet check; never a collection or release")
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--completion-out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(record_completion(args.packet, args.completion_out), ensure_ascii=False))
