"""Contract stubs below are not genuine model calls or production evidence."""
import copy
from dataclasses import replace
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from collectors import daily_checks as checks
from collectors import publish as pub
from collectors import run_evidence
from collectors.run_evidence import RunReceipt
from test_daily_checks import packet, save, emit


class ContractStub:
    """Isolated host-lookup test double; never connected to a real executor."""
    def __init__(self, change=None):
        self.change = change or {}
    def lookup(self, *, input_digest, target_day, sources, timeout_seconds, max_response_bytes):
        receipt = RunReceipt("isolated-run-fixture", input_digest, "a" * 64, target_day,
                             target_day + "T20:00:00Z", target_day + "T20:01:00Z", "completed",
                             tuple((s, "no_new_information") for s in sources))
        return replace(receipt, **self.change)


class ConfirmationTests(unittest.TestCase):
    def clock(self):
        return patch.object(run_evidence, "datetime")

    def test_free_completion_and_fake_run_fields_do_not_confirm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "free")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            value = json.loads((root / "completion.json").read_text())
            value.update(run_id="fake-run-written-to-file", si_verified=True, execution_state="completed", confirmation={"status": "verified"})
            save(root, "completion.json", value)
            actual = checks.read_run(root)
            self.assertEqual(actual["state"], "no_confirmation")
            self.assertEqual(actual["confirmation"]["status"], "none")
            emit("free-file-is-not-execution", actual)

    def test_full_target_day_plus_resolved_run_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "current")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            with self.clock() as clock:
                clock.now.return_value = checks.instant("2026-12-10T00:00:00Z")
                actual = checks.read_run(root, run_verifier=ContractStub())
            self.assertEqual(actual["state"], "no_new_information")
            self.assertEqual(actual["confirmed_sources"], list(checks.SCOPE))
            emit("isolated-run-lookup-contract-only", {"warning": "not_a_real_execution_receipt", "record": actual})

    def test_old_batch_today_stays_historical_even_with_run_stub(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "old", at="2026-12-07T10:00:00Z")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            with self.clock() as clock:
                clock.now.return_value = checks.instant("2026-12-10T00:00:00Z")
                value = checks.read_run(root, run_verifier=ContractStub())
            self.assertEqual(value["state"], "historical_review")
            self.assertEqual(value["confirmed_sources"], [])
            self.assertEqual(value["collection_days"], ["2026-12-07"])
            emit("old-batch-new-completion-no-today-result", value)

    def test_one_source_or_one_url_outside_target_day_blocks_full(self):
        for mixed in (False, True):
            with self.subTest(mixed=mixed), tempfile.TemporaryDirectory() as tmp:
                root = packet(Path(tmp) / "mixed")
                batch = json.loads((root / "batch.json").read_text())
                receipt = json.loads((root / "receipt.json").read_text())
                if mixed:
                    batch["sources"][0]["requests"].append(copy.deepcopy(batch["sources"][0]["requests"][0]))
                    receipt["sources"][0]["originals"].append(copy.deepcopy(receipt["sources"][0]["originals"][0]))
                batch["sources"][0]["requests"][0]["fetched_at"] = "2026-12-07T22:59:59Z"
                receipt["sources"][0]["originals"][0]["fetched_at"] = "2026-12-07T22:59:59Z"
                save(root, "batch.json", batch); save(root, "receipt.json", receipt)
                checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
                with self.clock() as clock:
                    clock.now.return_value = checks.instant("2026-12-10T00:00:00Z")
                    value = checks.read_run(root, run_verifier=ContractStub())
                self.assertEqual(value["state"], "partial")
                self.assertNotIn("japan_maff", value["confirmed_sources"])
                self.assertEqual(len(value["confirmed_sources"]), 3)
                emit("source-day-mixed-" + str(mixed), value)

    def test_wrong_input_target_state_or_unresolved_dictionary_has_no_confirmation(self):
        cases = [{"input_digest": "0" * 64}, {"target_day": "2026-12-07"}, {"execution_state": "running"}, {"response_digest": "missing"}]
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "wrong")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            for change in cases:
                with self.clock() as clock:
                    clock.now.return_value = checks.instant("2026-12-10T00:00:00Z")
                    value = checks.read_run(root, run_verifier=ContractStub(change))
                self.assertEqual(value["state"], "no_confirmation")
            class FreeDict:
                def lookup(self, **kwargs): return {"verified": True, "run_id": "fake"}
            self.assertEqual(checks.read_run(root, run_verifier=FreeDict())["state"], "no_confirmation")

    def test_partial_execution_scope_cannot_be_full_zero_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = packet(Path(tmp) / "partial-run")
            checks.record_completion(root, root / "completion.json", checked_at="2026-12-08T11:00:00Z", context="recorded_batch")
            partial = tuple((s, "no_new_information") for s in checks.SCOPE[:3])
            with self.clock() as clock:
                clock.now.return_value = checks.instant("2026-12-10T00:00:00Z")
                value = checks.read_run(root, run_verifier=ContractStub({"source_verdicts": partial}))
            self.assertEqual(value["state"], "partial")
            self.assertEqual(value["confirmed_sources"], list(checks.SCOPE[:3]))
            emit("partial-run-contract-only", {"warning":"not_a_real_execution_receipt", "record":value})


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(__file__).resolve().parents[1]

    def test_explicit_date_requires_isolation_and_cannot_poison_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "formal"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            records = pub.load_approved()
            before = {p.name: p.read_bytes() for p in (root / "data").glob("*.json")}
            output = Path(tmp) / "historical"
            with patch.object(pub, "ROOT", root), patch.object(pub, "DATA", root / "data"), patch.object(pub, "load_approved", return_value=copy.deepcopy(records)):
                with self.assertRaisesRegex(ValueError, "separate --replay-output"):
                    pub.publish(as_of=date(2026, 12, 8))
                pub.publish(as_of=date(2026, 12, 8), replay_output=output)
                self.assertEqual(before, {p.name: p.read_bytes() for p in (root / "data").glob("*.json")})
                pub.publish()
                self.assertEqual(json.loads((root / "data/scores.json").read_text())["as_of"], "2026-12-05")
            self.assertTrue((output / ".replay-only.json").exists())
            with patch.object(pub, "ROOT", output), patch.object(pub, "DATA", output / "data"):
                with self.assertRaisesRegex(ValueError, "cannot be a formal baseline"):
                    pub.publish()
            # Copying just the replayed index back cannot bypass the pinned basis.
            shutil.copyfile(output / "data/scores.json", root / "data/scores.json")
            with patch.object(pub, "ROOT", root), patch.object(pub, "DATA", root / "data"):
                with self.assertRaisesRegex(ValueError, "advancement rule is not approved"):
                    pub.publish()
            emit("isolated-replay-no-baseline-adoption", {"formal_unchanged_by_replay": True, "marker_blocks_default": True, "copied_index_blocks_default": True})

    def test_same_tree_or_existing_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "formal"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            with patch.object(pub, "ROOT", root), patch.object(pub, "DATA", root / "data"):
                with self.assertRaisesRegex(ValueError, "outside the formal tree"):
                    pub.publish(as_of=date(2026, 11, 20), replay_output=root / "nested")
                with self.assertRaises(FileExistsError):
                    pub.publish(as_of=date(2026, 11, 20), replay_output=Path(tmp))

    def test_public_claim_alone_is_not_carried_as_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "formal"
            shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            claim = {"record_id":"freely-written-claim", "state":"no_new_information", "batch_id":"b"*40,
                     "day":"2026-12-08", "checked_at":"2026-12-08T10:00:00+01:00", "observed_at":"2026-12-08T09:00:00+01:00",
                     "confirmed_sources":list(checks.SCOPE), "confirmation":{"status":"verified", "finished_at":"2026-12-08T11:00:00+01:00"}}
            save(root / "data", "daily_checks.json", {"schema_version":2,"timezone":"Europe/Zurich","scope":list(checks.SCOPE),"records":[claim]})
            records = pub.load_approved()
            with patch.object(pub, "ROOT", root), patch.object(pub, "DATA", root / "data"), patch.object(pub, "load_approved", return_value=copy.deepcopy(records)):
                pub.publish()
            value = json.loads((root / "data/daily_checks.json").read_text())["records"][0]
            self.assertEqual(value["state"], "no_confirmation")
            self.assertEqual(value["confirmed_sources"], [])
            self.assertIsNone(json.loads((root / "data/health.json").read_text())["last_full_confirmation_at"])
