"""Trusted-host run lookup contract. Packet files cannot supply a verifier."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import re


@dataclass(frozen=True)
class RunReceipt:
    run_id: str
    input_digest: str
    response_digest: str
    target_day: str
    started_at: str
    finished_at: str
    execution_state: str
    source_verdicts: tuple


def resolve_run(verifier, *, input_digest, target_day, sources, observed_at, compared_at, parse_instant, format_swiss):
    empty = {"status": "none", "reason": "run_lookup_not_connected", "confirmed_sources": []}
    if verifier is None:
        return empty
    try:
        # Only trusted application code can inject this object. There is no file,
        # command-line, dynamic-import or packet-controlled implementation path.
        value = verifier.lookup(input_digest=input_digest, target_day=target_day, sources=tuple(sources), timeout_seconds=15, max_response_bytes=1024 * 1024)
        if type(value) is not RunReceipt:
            raise ValueError("no primary run receipt")
        if (value.execution_state != "completed" or value.input_digest != input_digest or value.target_day != target_day
                or not re.fullmatch(r"[A-Za-z0-9:_-]{8,200}", value.run_id)
                or not re.fullmatch(r"[a-f0-9]{64}", value.response_digest)):
            raise ValueError("run identity or input mismatch")
        start, finish = parse_instant(value.started_at), parse_instant(value.finished_at)
        if start < parse_instant(observed_at) or finish < start or finish < parse_instant(compared_at) or finish > datetime.now(timezone.utc):
            raise ValueError("run timing mismatch")
        if type(value.source_verdicts) is not tuple or len(value.source_verdicts) > 4:
            raise ValueError("run scope budget exceeded")
        verdicts = dict(value.source_verdicts)
        if len(verdicts) != len(value.source_verdicts) or not set(verdicts).issubset(sources) or any(v not in {"no_new_information", "changed", "incomplete"} for v in verdicts.values()):
            raise ValueError("run scope mismatch")
        return {"status": "verified", "execution_status": "verified", "reason": "primary_run_resolved_by_trusted_host", "finished_at": format_swiss(value.finished_at),
                "run_reference": hashlib.sha256(value.run_id.encode()).hexdigest(), "response_digest": value.response_digest,
                "confirmed_sources": [s for s in sources if verdicts.get(s) == "no_new_information"]}
    except Exception:
        return {**empty, "reason": "run_execution_evidence_unverified"}
