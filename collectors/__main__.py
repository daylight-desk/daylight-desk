"""CLI: python3 -m collectors fetch|review|publish|serve|import"""

from __future__ import annotations

import argparse
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from collectors.catalog import SOURCES
from collectors.civil_receipt import CIVIL_SOURCES, previous_originals, response_counts
from collectors.runclock import parse_run_day, capture_run_day
from collectors.fetchers import (
    china_mfa,
    china_mofcom,
    china_tao,
    japan_customs,
    japan_jcg,
    japan_jso,
    japan_maff,
    taiwan_cga,
    taiwan_mnd,
    taiwan_mof,
    taiwan_mofa,
)
from collectors.httputil import USER_AGENT, dump_json
from collectors.import_events import ImportError, import_file, ingest_cn_jp
from collectors.llm_extract import enabled as llm_enabled
from collectors.llm_extract import extract as llm_extract
from collectors.publish import ROOT, publish
from collectors.queue import APPROVED, PENDING, REJECTED, append_candidates, move, _load, _save
from collectors.shape import shape_event
from collectors.timeutil import SITE_TZ_NAME, assert_build_clocks, now_iso
from collectors.validate import Reject, validate_event

FETCHERS = [
    ("taiwan_mnd", taiwan_mnd.run),
    ("japan_jso", japan_jso.run),
    ("japan_jcg", japan_jcg.run),
    ("taiwan_cga", taiwan_cga.run),
    ("japan_maff", japan_maff.run),
    ("taiwan_mofa", taiwan_mofa.run),
    ("japan_customs", japan_customs.run),
    ("taiwan_mof", taiwan_mof.run),
    ("china_mfa", china_mfa.run),
    ("china_tao", china_tao.run),
    ("china_mofcom", china_mofcom.run),
]


def _approve_valid(items: list[dict], *, collectors=None) -> dict:
    stats = {"shaped": 0, "approved": 0, "rejected": 0, "reasons": []}
    pending = _load(PENDING)
    keep = []
    approved = _load(APPROVED)
    known = {item.get("id") for item in approved.get("items", [])}
    for item in pending.get("items", []):
        if collectors is not None and item.get("collector") not in collectors:
            keep.append(item)
            continue
        shaped = shape_event(item)
        if not shaped:
            keep.append(item)
            continue
        try:
            validate_event(shaped)
        except Reject as exc:
            stats["rejected"] += 1
            stats["reasons"].append({"id": item.get("id"), "reason": str(exc)})
            keep.append(item)
            continue
        stats["shaped"] += 1
        if shaped.get("id") in known:
            keep.append(item)
            continue
        shaped["status"] = "approved"
        shaped["review_note"] = "auto-approved: official URL, quote, in-window"
        approved.setdefault("items", []).append(shaped)
        known.add(shaped.get("id"))
        stats["approved"] += 1
        # drop from pending
    pending["items"] = keep
    pending["updated_at"] = now_iso()
    approved["updated_at"] = now_iso()
    _save(PENDING, pending)
    _save(APPROVED, approved)
    return stats


def cmd_fetch(args: argparse.Namespace) -> int:
    try:
        run_day = capture_run_day(getattr(args, "as_of", None))
    except ValueError as exc:
        print(str(exc))
        return 2
    previous, previous_available = previous_originals(ROOT / "data/raw/manifest.jsonl")
    reports = []
    total = 0
    fetchers = list(FETCHERS)
    if args.only:
        fetchers = [f for f in fetchers if f[0] == args.only]
    if getattr(args, "civil_only", False):
        fetchers = [f for f in fetchers if f[0] in CIVIL_SOURCES]
    for name, fn in fetchers:
        print(f"fetch {name} ...")
        try:
            candidates, notes = fn(as_of=run_day) if name in CIVIL_SOURCES else fn()
        except Exception as exc:  # noqa: BLE001
            notes = {"source": name, "error": str(exc), "blocked": False, "status": "blocked", "http": []}
            candidates = []
            print(f"  ERROR {exc}")
        added = append_candidates(candidates, source_name=name)
        total += added
        notes["queued"] = added
        notes["candidate_count"] = len(candidates)
        if name in CIVIL_SOURCES:
            notes["run_day"] = run_day.isoformat()
            notes["run_day_basis"] = SITE_TZ_NAME
            notes["duplicate_candidates"] = len(candidates) - added
            notes["raw_result"] = response_counts(notes, previous, previous_available)
        if llm_enabled():
            for cand in candidates:
                try:
                    cand["llm"] = llm_extract(cand)
                except Exception as exc:  # noqa: BLE001
                    cand["llm_error"] = str(exc)
        else:
            notes["llm"] = "disabled"
        reports.append(notes)
        print(
            f"  {notes.get('status')} queued {added}/{len(candidates)}"
            + (" [blocked]" if notes.get("blocked") else "")
        )
    stamp = now_iso()
    dump_json(ROOT / "data" / "queue" / "last_fetch.json", {"fetched_at": stamp, "reports": reports})
    status_rows = []
    by_source = {r.get("source"): r for r in reports}
    prev_by_id = {}
    status_path = ROOT / "data" / "sources_status.json"
    if (args.only or getattr(args, "civil_only", False)) and status_path.exists():
        prev = json.loads(status_path.read_text(encoding="utf-8"))
        prev_by_id = {s.get("id"): s for s in prev.get("sources") or []}
    for spec in SOURCES:
        report = by_source.get(spec["collector"])
        if report is None and spec["id"] in prev_by_id:
            status_rows.append(prev_by_id[spec["id"]])
            continue
        report = report or {}
        status_rows.append(
            {
                "id": spec["id"],
                "collector": spec["collector"],
                "name": spec["name"],
                "country": spec["country"],
                "url": spec["url"],
                "status": report.get("status") or "blocked",
                "events_queued": report.get("queued") or 0,
                "parsed": report.get("parsed") or 0,
                "http": [
                    {
                        "url": h.get("url"),
                        "status": h.get("status"),
                        "error": h.get("error"),
                        "bytes": h.get("bytes"),
                        "sha256": h.get("sha256"),
                        "fetched_at_utc": h.get("fetched_at_utc"),
                        "skipped": h.get("skipped"),
                    }
                    for h in report.get("http") or []
                ],
                "notes": report.get("notes") or report.get("error") or report.get("terms"),
                "blocked": bool(report.get("blocked")),
                **({"civil_batch": {key: report.get(key) for key in ("run_day", "run_day_basis", "candidate_count", "duplicate_candidates", "missing_source_date", "date_excluded", "raw_result")}} if spec["collector"] in CIVIL_SOURCES and report else {}),
            }
        )
    dump_json(
        ROOT / "data" / "sources_status.json",
        {
            "schema_version": 1,
            "updated_at": stamp,
            "timezone": SITE_TZ_NAME,
            "user_agent": USER_AGENT,
            "policy": {
                "min_interval_sec": 3,
                "max_per_host": 15,
                "robots": True,
                "snapshot_time": "UTC",
            },
            "sources": status_rows,
        },
    )
    approved = _approve_valid([], collectors=CIVIL_SOURCES if getattr(args, "civil_only", False) else None)
    print(f"done. {total} new queue items. auto-approved {approved['approved']}. pending={len(_load(PENDING).get('items', []))}")
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    if args.review_cmd == "list":
        pending = _load(PENDING).get("items", [])
        print(json.dumps(pending, ensure_ascii=False, indent=2))
        return 0
    if not args.id:
        print("review approve/reject requires --id")
        return 2
    dest = APPROVED if args.review_cmd == "approve" else REJECTED
    ok = move(args.id, dest, note=args.note or "")
    print("moved" if ok else "not found")
    return 0 if ok else 1


def cmd_publish(args: argparse.Namespace) -> int:
    notes_path = ROOT / "data" / "queue" / "last_fetch.json"
    notes = []
    if notes_path.exists():
        raw = json.loads(notes_path.read_text(encoding="utf-8")).get("reports", [])
        notes = [
            {
                "source": n.get("source"),
                "source_id": n.get("source_id"),
                "status": n.get("status"),
                "parsed": n.get("parsed"),
                "queued": n.get("queued"),
                "blocked": n.get("blocked"),
            }
            for n in raw
        ]
    try:
        result = publish(as_of=getattr(args, "as_of", None), collector_notes=notes, check_runs=getattr(args, "check_runs", None), replay_output=getattr(args, "replay_output", None), prepare_release=getattr(args, "prepare_release", False), release_output=getattr(args, "release_output", None))
    except (ValueError, OSError) as exc:
        print(str(exc))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result["rejected"] else 1


def cmd_import(args: argparse.Namespace) -> int:
    path = Path(args.file)
    try:
        result = import_file(path, source_name=args.source)
    except ImportError as exc:
        print(str(exc))
        return 2
    except json.JSONDecodeError as exc:
        print(f"invalid JSON: {exc}")
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"pending={len(_load(PENDING).get('items', []))}")
    return 0


def cmd_ingest_cn_jp(args: argparse.Namespace) -> int:
    try:
        result = ingest_cn_jp(seed_path=Path(args.file), jcg_path=Path(args.jcg))
    except ImportError as exc:
        print(str(exc))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"pending={len(_load(PENDING).get('items', []))}")
    return 0 if not (result.get("publish") or {}).get("rejected") else 1


def cmd_check_tz(args: argparse.Namespace) -> int:
    try:
        assert_build_clocks(ROOT)
    except SystemExit as exc:
        print(exc)
        return 1
    print("ok: generated timestamps use Europe/Zurich")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    os.chdir(ROOT)
    handler = SimpleHTTPRequestHandler
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"serving {ROOT} at http://127.0.0.1:{args.port}/")
    httpd.serve_forever()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python3 -m collectors")
    sub = parser.add_subparsers(dest="cmd", required=True)
    names = [name for name, _ in FETCHERS]
    p_fetch = sub.add_parser("fetch", help="run deterministic fetchers into the review queue")
    p_fetch.add_argument("--only", choices=names)
    p_fetch.add_argument("--civil-only", action="store_true", help="select only the four civil trade sources")
    p_fetch.add_argument("--as-of", type=parse_run_day, help="explicit historical Swiss calendar date, YYYY-MM-DD")
    p_rev = sub.add_parser("review", help="list/approve/reject queue items")
    p_rev.add_argument("review_cmd", choices=["list", "approve", "reject"])
    p_rev.add_argument("--id")
    p_rev.add_argument("--note", default="")
    p_publish = sub.add_parser("publish", help="write events.json, scores, RSS, health from approved items")
    p_publish.add_argument("--prepare-release", action="store_true", help="freeze this edition's issue time before normal review, commit and deployment")
    p_publish.add_argument("--release-output", type=Path, help="required fresh isolated working copy for release preparation")
    p_publish.add_argument("--as-of", type=parse_run_day, help="explicit historical Swiss calendar date, YYYY-MM-DD")
    p_publish.add_argument("--replay-output", type=Path, help="required separate, non-existing export directory for --as-of")
    p_publish.add_argument("--check-runs", type=Path, help="bounded local completion evidence directory outside the published tree")
    sub.add_parser("check-tz", help="require Europe/Zurich offsets on generated timestamps")
    p_imp = sub.add_parser("import", help="load extra seed events from JSON into the review queue")
    p_imp.add_argument("--file", required=True, help="path to {events:[...]} JSON (same schema as seed_events.json)")
    p_imp.add_argument("--source", default="", help="collector label stored on queued rows")
    p_ing = sub.add_parser("ingest-cn-jp", help="import China→Japan inbox seed, approve verified non-dupes, publish")
    p_ing.add_argument("--file", required=True)
    p_ing.add_argument("--jcg", required=True, help="JCG daily JSON")
    p_serve = sub.add_parser("serve", help="local static preview")
    p_serve.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.cmd == "fetch":
        return cmd_fetch(args)
    if args.cmd == "review":
        return cmd_review(args)
    if args.cmd == "publish":
        return cmd_publish(args)
    if args.cmd == "import":
        if not args.source:
            args.source = f"import:{Path(args.file).name}"
        return cmd_import(args)
    if args.cmd == "ingest-cn-jp":
        return cmd_ingest_cn_jp(args)
    if args.cmd == "serve":
        return cmd_serve(args)
    if args.cmd == "check-tz":
        return cmd_check_tz(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
