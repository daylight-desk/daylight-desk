import copy
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from collectors import daily_checks as checks
from collectors import publish as publisher
from collectors.civil_receipt import response_counts
from collectors.fetchers import japan_maff, japan_customs, taiwan_mof, china_mofcom
from collectors.httputil import FetchResult
from collectors.shape import shape_event
from collectors.runclock import capture_run_day, resolve_run_day, parse_run_day
from collectors.timeutil import SITE_TZ, assert_build_clocks
from collectors.run_evidence import RunReceipt
from collectors import run_evidence

URLS = {"japan_maff": "https://www.maff.go.jp/j/export/example.html", "japan_customs": "https://www.customs.go.jp/toukei/example.html", "taiwan_mof": "https://service.mof.gov.tw/example.csv", "china_mofcom": "https://www.mofcom.gov.cn/example.html"}


def save(root, name, value):
    (root / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def packet(root, *, at="2026-12-08T10:00:00Z", failed=()):
    root.mkdir()
    commit = hashlib.sha1(str(root.name).encode()).hexdigest()
    batch = {"schema_version": 4, "commit": commit, "request_span": {"last": at}, "sources": []}
    receipt = {"schema_version": 4, "commit": commit, "history_complete": True, "sources": []}
    for name in checks.SCOPE:
        body = ("official fixture " + name).encode()
        sha = hashlib.sha256(body).hexdigest()
        path = "data/raw/" + sha[:2] + "/" + sha
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(body)
        request = {"url": URLS[name], "sha256": sha, "path": path, "bytes": len(body), "fetched_at": at,
                   "status": 503 if name in failed else 200, "batch_evidence": {"state": "new", "parent_evidence_errors": [], "parent_identity_matches": 0}}
        original = {"url": URLS[name], "sha256": sha, "fetched_at": at,
                    "comparison": {"state": "unchanged", "current_sha256": sha, "previous": {"sha256": sha, "url": URLS[name], "collector": name, "integrity_verified": True, "observed_at": "2026-01-01T00:00:00Z"}}}
        batch["sources"].append({"collector": name, "batch_request_state": "all_new", "requests": [request]})
        receipt["sources"].append({"collector": name, "collection_state": "failed" if name in failed else "success", "originals": [original], "holds": []})
    save(root, "batch.json", batch)
    save(root, "receipt.json", receipt)
    save(root, "checkpoint.json", {"schema_version": 4, "commit": commit, **{k: {"complete": True} for k in ("history_scan", "parent_manifest_state", "parent_source_status_state")}})
    return root


def emit(name, value):
    folder = os.environ.get("DAILY_TEST_EVIDENCE")
    if folder:
        root = Path(folder)
        root.mkdir(parents=True, exist_ok=True)
        save(root, name + ".json", {"evidence_type": "isolated_self_made_fixture_not_current_collection", "value": value})


class CalendarTests(unittest.TestCase):
    def test_swiss_midnight_winter_and_summer(self):
        cases = [("2026-12-07T22:59:59Z", "2026-12-07"), ("2026-12-07T23:00:00Z", "2026-12-08"),
                 ("2026-07-07T21:59:59Z", "2026-07-07"), ("2026-07-07T22:00:00Z", "2026-07-08")]
        for at, day in cases:
            self.assertEqual(capture_run_day(started_at=checks.instant(at)).isoformat(), day)
        emit("swiss-midnight", cases)

    def test_dst_gap_and_repeated_hour_are_actual_instants(self):
        values = [checks.swiss(at) for at in ("2026-03-29T00:59:59Z", "2026-03-29T01:00:00Z", "2026-10-25T00:30:00Z", "2026-10-25T01:30:00Z")]
        self.assertEqual(values, ["2026-03-29T01:59:59+01:00", "2026-03-29T03:00:00+02:00", "2026-10-25T02:30:00+02:00", "2026-10-25T02:30:00+01:00"])
        self.assertLess(checks.instant(values[2]), checks.instant(values[3]))
        emit("dst-instants", values)

    def test_capture_once_and_future_history_rejected(self):
        with patch("collectors.runclock.utc_now", return_value=checks.instant("2026-12-07T23:00:00Z")) as clock:
            day = capture_run_day()
            for _ in range(4):
                self.assertEqual(resolve_run_day(day), date(2026, 12, 8))
            self.assertEqual(clock.call_count, 1)
        for day in range(5, 9):
            self.assertEqual(capture_run_day(parse_run_day(f"2026-12-{day:02d}"), started_at=checks.instant("2026-12-08T10:00:00Z")).day, day)
        with self.assertRaises(ValueError):
            capture_run_day(date(2026, 12, 9), started_at=checks.instant("2026-12-08T10:00:00Z"))
        for bad in ("20261208", "2026-12-8", "2030-13-01"):
            with self.assertRaises(ValueError):
                parse_run_day(bad)


class CompletionTests(unittest.TestCase):
    def test_complete_zero_new_requires_all_four_and_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "all")
            before = checks.read_run(root)
            self.assertEqual(before["state"], "unverified")
            self.assertIsNone(before["checked_at"])
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            after = checks.read_run(root)
            self.assertEqual(after["state"], "no_confirmation")
            self.assertEqual(after["confirmed_sources"], [])
            self.assertEqual(after["checked_sources"], list(checks.SCOPE))
            self.assertEqual(after["day"], "2026-12-08")
            emit("complete-zero-new", after)

    def test_partial_only_names_successfully_checked_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "partial", failed=("china_mofcom",))
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            value = checks.read_run(root)
            self.assertEqual(value["state"], "partial")
            self.assertEqual(value["unchecked_sources"], ["china_mofcom"])
            emit("partial-three-of-four", value)

    def test_normal_check_crossing_swiss_midnight_uses_completion_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "midnight", at="2026-12-07T22:59:59Z")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-07T23:00:00Z", context="recorded_batch")
            value = checks.read_run(root)
            self.assertEqual(value["state"], "historical_review")
            self.assertEqual(value["batch_day"], "2026-12-07")
            self.assertEqual(value["day"], "2026-12-08")
            emit("completion-crosses-swiss-midnight", value)

    def test_tampered_proof_or_original_is_unverified(self):
        for change in ("proof", "original", "scope", "history"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = packet(Path(tmp) / change)
                checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
                if change == "original":
                    path = next(p for p in (root / "data/raw").rglob("*") if p.is_file())
                    path.write_bytes(b"changed")
                else:
                    path = root / ("completion.json" if change == "proof" else "batch.json" if change == "scope" else "checkpoint.json")
                    value = json.loads(path.read_text())
                    if change == "proof": value["inputs"] = {}
                    elif change == "scope": value["sources"].pop()
                    else: value["history_scan"]["complete"] = False
                    path.write_text(json.dumps(value))
                value = checks.read_run(root)
                self.assertEqual(value["state"], "unverified")
                self.assertIsNone(value["checked_at"])

    def test_offline_replay_and_previous_day_never_claim_today(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "old", at="2026-12-07T10:00:00Z")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="offline_replay")
            value = checks.read_run(root)
            self.assertEqual(value["state"], "historical_review")
            self.assertEqual(value["batch_day"], "2026-12-07")
            self.assertEqual(value["day"], "2026-12-08")
            emit("old-batch-offline-check", value)

    def test_daily_ledger_multiple_runs_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name, at, failed in [("one", "2026-12-08T10:00:00Z", ()), ("two", "2026-12-08T12:00:00Z", ("china_mofcom",))]:
                root = packet(folder / name, at=at, failed=failed)
                completion = root / "completion.json"
                checks.record_completion(root, completion, checked_at=checks.swiss(at), context="recorded_batch")
                with self.assertRaises(FileExistsError):
                    checks.record_completion(root, completion, checked_at=at, context="recorded_batch")
            values = checks.compile_checks(folder)
            self.assertEqual(len(values["records"]), 2)
            self.assertEqual([r["state"] for r in values["records"]], ["no_confirmation", "partial"])
            emit("two-runs-latest-partial", values)
        self.assertEqual(checks.compile_checks(Path(tmp) / "missing")["records"], [])

    def test_missing_evidence_is_not_zero_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "missing")
            value = checks.read_run(root)
            self.assertEqual(value["state"], "unverified")
            self.assertEqual(value["checked_sources"], [])
            emit("missing-completion", value)

    def test_failed_batch_is_not_zero_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "failed", failed=checks.SCOPE)
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            value = checks.read_run(root)
            self.assertEqual(value["state"], "failed")
            self.assertEqual(value["checked_sources"], [])
            emit("all-failed", value)

    def test_source_swap_rejected_before_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "swapped")
            value = json.loads((root / "batch.json").read_text())
            value["sources"][0]["requests"][0]["url"] = URLS["china_mofcom"]
            save(root, "batch.json", value)
            with self.assertRaisesRegex(ValueError, "source host mismatch"):
                checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z")
            self.assertFalse((root / "completion.json").exists())

    def test_changed_originals_and_old_holds_are_not_complete_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "changed")
            value = json.loads((root / "receipt.json").read_text())
            value["sources"][0]["originals"][0]["comparison"]["state"] = "restored_older_content"
            value["sources"][1]["holds"] = [{"state": "failed"}]
            save(root, "receipt.json", value)
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            self.assertEqual(checks.read_run(root)["checked_sources"], ["taiwan_mof", "china_mofcom"])


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(__file__).resolve().parents[1]

    def test_current_records_no_clock_decay_no_content_refresh(self):
        old = json.loads((self.repo / "data/events.json").read_text())
        records = publisher.load_approved()
        initial_ids = {row['id'] for row in records}
        self.assertEqual(len(records), len(initial_ids))
        self.assertEqual({row['id'] for row in old['events']}, initial_ids)
        results = []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            initial_scores = (root / "data/scores.json").read_bytes()
            initial_alerts = (root / "data/alerts.json").read_bytes()
            for when in ("2026-12-08T10:00:00Z", "2027-01-05T10:00:00Z"):
                with patch.object(publisher, "ROOT", root), patch.object(publisher, "DATA", root / "data"), patch.object(publisher, "load_approved", return_value=copy.deepcopy(records)), patch("collectors.runclock.utc_now", return_value=checks.instant(when)), patch("collectors.timeutil.now", return_value=checks.instant(when).astimezone(SITE_TZ)):
                    result = publisher.publish()
                value = json.loads((root / "data/events.json").read_text())
                self.assertEqual(result["published"], len(initial_ids))
                self.assertEqual(value["events"], old["events"])
                self.assertEqual(value["updated_at"], old["updated_at"])
                self.assertEqual(value["as_of"], "2026-12-05")
                self.assertEqual(value["as_of_timezone"], "Europe/Zurich")
                self.assertEqual((root / "data/scores.json").read_bytes(), initial_scores)
                self.assertEqual((root / "data/alerts.json").read_bytes(), initial_alerts)
                self.assertEqual(json.loads((root / "data/daily_checks.json").read_text())["records"], [])
                results.append({"run_at": when, "as_of": value["as_of"], "updated_at": value["updated_at"], "events": len(initial_ids), "index_bytes_unchanged": True})
        emit("current-input-no-clock-decay", results)

    def test_timezone_guard_requires_compatible_field_and_daily_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            save(root / "data", "daily_checks.json", {"timezone": "Europe/Zurich", "records": []})
            value = json.loads((root / "data/events.json").read_text())
            del value["as_of_timezone"]
            save(root / "data", "events.json", value)
            with self.assertRaisesRegex(SystemExit, "as_of_timezone must be present"):
                assert_build_clocks(root)

    def test_restored_raw_content_is_not_unchanged(self):
        url = URLS["japan_maff"]
        previous = {url: [(checks.instant("2026-12-06T00:00:00Z"), "a" * 64), (checks.instant("2026-12-07T00:00:00Z"), "b" * 64)]}
        result = response_counts({"http": [{"url": url, "status": 200, "sha256": "a" * 64, "fetched_at_utc": "2026-12-08T00:00:00Z"}]}, previous, True)
        self.assertEqual(result["restored_originals"], 1)
        self.assertEqual(result["unchanged_originals"], 0)
        emit("a-b-a-restored", result)

    def test_undated_source_headings_do_not_contain_none(self):
        value = china_mofcom.parse_article(URLS["china_mofcom"], "<main>日本的經貿政策。</main>", as_of=date(2026, 12, 8))
        self.assertIsNone(value["published_at"])
        self.assertTrue(all("None" not in text for text in value["title"].values()))

    def test_retained_daily_history_is_merged_in_dst_instant_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            root = folder / "site"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            old_dir, new_dir = folder / "old", folder / "new"
            old_dir.mkdir(); new_dir.mkdir()
            for directory, name, at, ended in [(old_dir, "summer", "2026-10-25T00:15:00Z", "2026-10-25T00:30:00Z"), (new_dir, "winter", "2026-10-25T01:15:00Z", "2026-10-25T01:30:00Z")]:
                entry = packet(directory / name, at=at)
                checks.record_completion(entry, entry / "completion.json", checked_at=ended, context="recorded_batch")
            save(root / "data", "daily_checks.json", checks.compile_checks(old_dir))
            records = publisher.load_approved()
            with patch.object(publisher, "ROOT", root), patch.object(publisher, "DATA", root / "data"), patch.object(publisher, "load_approved", return_value=copy.deepcopy(records)):
                publisher.publish(check_runs=new_dir)
            merged = json.loads((root / "data/daily_checks.json").read_text())["records"]
            self.assertEqual(len(merged), 2)
            self.assertEqual([r["checked_at"] for r in merged], ["2026-10-25T02:30:00+02:00", "2026-10-25T02:30:00+01:00"])
            emit("retained-history-dst-fold", merged)
            with patch.object(publisher, "ROOT", root), patch.object(publisher, "DATA", root / "data"):
                with self.assertRaisesRegex(ValueError, "outside the published tree"):
                    publisher.publish(check_runs=root / "data")

    def test_new_civil_event_updates_content_but_not_global_index(self):
        records = publisher.load_approved()
        initial_ids = {row['id'] for row in records}
        self.assertEqual(len(records), len(initial_ids))
        old_rows = json.loads((self.repo / 'data/events.json').read_text())['events']
        old = {row['id']: row for row in old_rows}
        self.assertEqual(len(old_rows), len(old))
        self.assertEqual(set(old), initial_ids)
        candidate = {"id": "new-civil-fixture", "url": URLS["japan_maff"], "direction": "china_japan", "domain": "economic", "occurred_at": "2026-12-08", "published_at": "2026-12-08", "quote": "中国の貿易政策について公表。", "publisher": "MAFF", "country": "japan", "title": "貿易政策", "collector": "japan_maff"}
        new = shape_event(candidate)
        self.assertIsNotNone(new)
        self.assertNotIn(new['id'], initial_ids)
        expected_ids = initial_ids | {new['id']}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            before = (root / "data/scores.json").read_bytes()
            at = checks.instant("2026-12-08T11:00:00Z")
            with patch.object(publisher, "ROOT", root), patch.object(publisher, "DATA", root / "data"), patch.object(publisher, "load_approved", return_value=copy.deepcopy(records) + [new]), patch("collectors.runclock.utc_now", return_value=at), patch("collectors.timeutil.now", return_value=at.astimezone(SITE_TZ)):
                result = publisher.publish()
            value = json.loads((root / "data/events.json").read_text())
            actual_ids = [row['id'] for row in value['events']]
            self.assertEqual(len(actual_ids), len(set(actual_ids)))
            self.assertEqual(set(actual_ids), expected_ids)
            self.assertEqual(result["published"], len(expected_ids))
            self.assertEqual((root / "data/scores.json").read_bytes(), before)
            self.assertEqual(value["updated_at"], "2026-12-08T12:00:00+01:00")
            self.assertEqual(value["as_of"], "2026-12-05")
            output = {row['id']: row for row in value['events']}
            self.assertEqual({key: output[key] for key in initial_ids}, old)
            emit("new-approved-civil-fixture", {"initial_ids": sorted(initial_ids), "new_id": new['id'], "expected_ids": sorted(expected_ids), "published": len(expected_ids), "index_retained": True, "content_updated_at": value["updated_at"], "old_records_unchanged": True})

    def test_civil_dates_5_to_8_and_undated_real_originals(self):
        def response(url, body):
            if isinstance(body, str): body = body.encode()
            return FetchResult(url=url, ok=True, status=200, body=body, bytes=len(body), sha256=hashlib.sha256(body).hexdigest(), fetched_at_utc="2026-12-08T10:00:00Z")
        for day in range(5, 9):
            for source_day in range(5, 9):
                jp = f"<main>令和8年12月{source_day}日 中国の貿易統計。</main>"
                cn = f"<main>2026年12月{source_day}日 日本の貿易政策。</main>"
                with patch.object(japan_maff, "fetch", side_effect=lambda url, **kw: response(url, jp)):
                    items, _ = japan_maff.run(as_of=date(2026, 12, day))
                self.assertEqual(bool(items), source_day <= day)
                self.assertEqual(bool(china_mofcom.parse_article(URLS["china_mofcom"], cn, as_of=date(2026, 12, day))), source_day <= day)
        for module, sha in [(japan_maff, "4b94cea63206acdb7562b2f1de1102788eb4db2d0ca282e41324b7b523b9d586"), (japan_customs, "1708185f8305663a7eaffdde277a759047889c25e7c27ee2aee9fba54cf91ec8")]:
            body = (self.repo / "data/raw" / sha[:2] / sha).read_bytes()
            self.assertEqual(hashlib.sha256(body).hexdigest(), sha)
            with patch.object(module, "fetch", side_effect=lambda url, **kw: response(url, body)):
                items, _ = module.run(as_of=date(2026, 12, 8))
            self.assertTrue(items)
            self.assertTrue(all(row["published_at"] is None and shape_event(row) is None for row in items))


if __name__ == "__main__":
    unittest.main()
