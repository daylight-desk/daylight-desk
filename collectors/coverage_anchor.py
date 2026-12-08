"""Supported public coverage stays fixed until a separately reviewed decision."""
from datetime import date
import hashlib
import json
from pathlib import Path
import stat
from collectors.timeutil import BUILD_OUTPUT_PATHS

SUPPORTED_DAY = date(2026, 12, 5)
PROFILE_SHA256 = "138d9b4fd8ba6c8429c9c0cf37f679e9ada156333242bc2cd7cf5cdfeab3b926"
SOURCE_COMMIT = "a1632c8f2d0456ee81434de7c56000a0c145795d"
PREVIOUS_COMMIT = "4220b082824479eca06e32b877f8b169ae3c9f75"


def public_bytes(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 8 * 1024 * 1024:
        raise ValueError("coverage input must be a bounded regular file")
    return path.read_bytes()


def supported_day(root):
    if (root / ".replay-only.json").exists():
        raise ValueError("replay output cannot be a formal baseline")
    profile_body = public_bytes(root / "collectors/coverage_basis.json")
    if hashlib.sha256(profile_body).hexdigest() != PROFILE_SHA256:
        raise ValueError("supported coverage provenance changed")
    profile = json.loads(profile_body)
    if (profile.get("schema_version") != 1 or profile.get("source_commit") != SOURCE_COMMIT
            or profile.get("previous_commit") != PREVIOUS_COMMIT or profile.get("coverage_day") != SUPPORTED_DAY.isoformat()
            or profile.get("timezone") != "Europe/Zurich"
            or profile.get("comparison") != "same_effective_content_only_top_level_updated_at_differs"
            or set(profile.get("files", {})) != {"data/scores.json", "data/alerts.json", "data/weekly.json"}):
        raise ValueError("supported coverage provenance mismatch")
    for name, expected in profile["files"].items():
        body = public_bytes(root / name)
        if hashlib.sha256(body).hexdigest() != expected["sha256"]:
            raise ValueError("supported coverage changed; advancement rule is not approved")
        value = json.loads(body)
        if value.get("as_of") != SUPPORTED_DAY.isoformat() or value.get("as_of_timezone") != profile["timezone"] or value.get("updated_at") != expected["updated_at"]:
            raise ValueError("supported coverage fields changed")
        effective = dict(value)
        effective.pop("updated_at", None)
        semantic = json.dumps(effective, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        if hashlib.sha256(semantic).hexdigest() != expected["effective_content_sha256"]:
            raise ValueError("supported coverage effective content changed")
    return SUPPORTED_DAY


def create_replay(root, target, day):
    target = Path(target)
    if target.resolve().is_relative_to(root.resolve()):
        raise ValueError("replay output must be outside the formal tree")
    target.mkdir(mode=0o700)
    (target / ".replay-only.json").write_text(json.dumps({"schema_version": 1, "historical_as_of": day.isoformat(), "mode": "historical_only"}) + "\n")
    (target / "data").mkdir(mode=0o700)
    # Explicit exports only: no credentials, untracked files, code or input packets.
    for name in (*BUILD_OUTPUT_PATHS, "data/jcg_daily.json"):
        source = root / name
        if source.exists():
            destination = target / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(public_bytes(source))
    return target
