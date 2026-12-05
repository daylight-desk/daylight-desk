"""HTTP helper: honest collector UA, robots.txt, host rate limits, raw snapshots.

Collectors identify themselves with DaylightDeskCollector/1.0 (see USER_AGENT).
No proxies, no captcha bypass. At most one request per host every 3 seconds,
and at most 15 requests per host per process. robots.txt is obeyed. Fetch
timestamps on snapshots are UTC.
"""

from __future__ import annotations

import gzip
import os
import hashlib
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
MANIFEST = RAW_DIR / "manifest.jsonl"

# Honest collector identity. DD_USER_AGENT may override (same default is harmless).
DEFAULT_USER_AGENT = (
    "DaylightDeskCollector/1.0 "
    "(+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me)"
)
USER_AGENT = os.environ.get("DD_USER_AGENT") or DEFAULT_USER_AGENT
TIMEOUT_SEC = 40
HOST_GAP_SEC = 3.0
HOST_CAP = 15

_last: dict[str, float] = {}
_count: dict[str, int] = {}
_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
_robots_loaded: set[str] = set()


@dataclass
class FetchResult:
    url: str
    ok: bool
    status: Optional[int]
    body: bytes
    error: Optional[str] = None
    blocked: bool = False
    sha256: str = ""
    fetched_at_utc: str = ""
    content_type: str = ""
    skipped: Optional[str] = None
    snapshot_path: str = ""
    bytes: int = 0
    headers: dict = field(default_factory=dict)

    def text(self, encoding: str | None = None) -> str:
        if encoding:
            return self.body.decode(encoding, errors="replace")
        for enc in ("utf-8", "gb18030", "big5", "shift_jis", "cp932"):
            try:
                return self.body.decode(enc)
            except UnicodeDecodeError:
                continue
        return self.body.decode("utf-8", errors="replace")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "+00:00")


def host_of(url: str) -> str:
    return (urllib.parse.urlparse(url).hostname or "").lower()


def reset_host_budget() -> None:
    _last.clear()
    _count.clear()
    _robots.clear()
    _robots_loaded.clear()


def host_remaining(host: str) -> int:
    return max(0, HOST_CAP - _count.get(host, 0))


def _wait(host: str) -> Optional[str]:
    if _count.get(host, 0) >= HOST_CAP:
        return f"host budget {HOST_CAP} exhausted"
    last = _last.get(host)
    if last is not None:
        wait = HOST_GAP_SEC - (time.monotonic() - last)
        if wait > 0:
            time.sleep(wait)
    return None


def _mark(host: str) -> None:
    _count[host] = _count.get(host, 0) + 1
    _last[host] = time.monotonic()


def _snapshot(url: str, body: bytes, status: Optional[int], content_type: str, fetched_at: str) -> tuple[str, str]:
    digest = hashlib.sha256(body).hexdigest() if body else hashlib.sha256(b"").hexdigest()
    folder = RAW_DIR / digest[:2]
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / digest
    if body and not dest.exists():
        dest.write_bytes(body)
    rec = {
        "url": url,
        "sha256": digest,
        "fetched_at_utc": fetched_at,
        "status": status,
        "bytes": len(body),
        "content_type": content_type,
        "path": str(dest.relative_to(ROOT)),
    }
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return digest, rec["path"]


def _decode_body(raw: bytes, headers) -> bytes:
    encoding = (headers.get("Content-Encoding") or "").lower()
    if encoding == "gzip" or (len(raw) >= 2 and raw[:2] == b"\x1f\x8b"):
        try:
            return gzip.decompress(raw)
        except Exception:
            return raw
    return raw


def _load_robots(url: str) -> urllib.robotparser.RobotFileParser | None:
    host = host_of(url)
    if host in _robots_loaded:
        return _robots.get(host)
    parsed = urllib.parse.urlparse(url)
    robots_url = f"{parsed.scheme}://{host}/robots.txt"
    skip = _wait(host)
    if skip:
        _robots_loaded.add(host)
        _robots[host] = None
        return None
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(robots_url)
    req = urllib.request.Request(
        robots_url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/plain,*/*;q=0.1"},
        method="GET",
    )
    ctx = ssl.create_default_context()
    _mark(host)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC, context=ctx) as resp:
            body = _decode_body(resp.read(), resp.headers)
            parser.parse(body.decode("utf-8", errors="replace").splitlines())
            _robots[host] = parser
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 404, 410):
            _robots[host] = None
        else:
            _robots[host] = None
    except Exception:
        _robots[host] = None
    _robots_loaded.add(host)
    return _robots.get(host)


def allowed_by_robots(url: str) -> bool:
    parser = _load_robots(url)
    if parser is None:
        return True
    try:
        return parser.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def fetch(url: str, *, accept: str = "*/*", snapshot: bool = True) -> FetchResult:
    host = host_of(url)
    fetched_at = utc_now()
    if not allowed_by_robots(url):
        return FetchResult(
            url=url,
            ok=False,
            status=None,
            body=b"",
            error="robots.txt disallows this path",
            blocked=True,
            fetched_at_utc=fetched_at,
            skipped="robots",
        )
    skip = _wait(host)
    if skip:
        return FetchResult(
            url=url,
            ok=False,
            status=None,
            body=b"",
            error=skip,
            blocked=False,
            fetched_at_utc=fetched_at,
            skipped="host_budget",
        )
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": accept,
            "Accept-Language": "ja,zh-TW,zh-CN,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        },
        method="GET",
    )
    ctx = ssl.create_default_context()
    _mark(host)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC, context=ctx) as resp:
            raw = resp.read()
            body = _decode_body(raw, resp.headers)
            status = getattr(resp, "status", 200)
            ctype = resp.headers.get("Content-Type") or ""
            digest, path = ("", "")
            if snapshot:
                digest, path = _snapshot(url, body, status, ctype, fetched_at)
            return FetchResult(
                url=url,
                ok=200 <= status < 300 or status == 206,
                status=status,
                body=body,
                sha256=digest,
                fetched_at_utc=fetched_at,
                content_type=ctype,
                snapshot_path=path,
                bytes=len(body),
                headers={"content-type": ctype},
            )
    except urllib.error.HTTPError as exc:
        raw = exc.read() if exc.fp else b""
        body = _decode_body(raw, getattr(exc, "headers", {}) or {})
        blocked = exc.code in (401, 403, 405, 406, 418, 429, 451, 521)
        ctype = ""
        try:
            ctype = exc.headers.get("Content-Type") or ""
        except Exception:
            ctype = ""
        digest, path = ("", "")
        if snapshot:
            digest, path = _snapshot(url, body, exc.code, ctype, fetched_at)
        return FetchResult(
            url=url,
            ok=exc.code == 206,
            status=exc.code,
            body=body,
            error=f"HTTP {exc.code}",
            blocked=blocked,
            sha256=digest,
            fetched_at_utc=fetched_at,
            content_type=ctype,
            snapshot_path=path,
            bytes=len(body),
        )
    except Exception as exc:  # noqa: BLE001
        return FetchResult(
            url=url,
            ok=False,
            status=None,
            body=b"",
            error=str(exc),
            blocked=False,
            fetched_at_utc=fetched_at,
        )


def evidence(res: FetchResult) -> dict:
    return {
        "url": res.url,
        "status": res.status,
        "error": res.error,
        "blocked": res.blocked,
        "bytes": res.bytes or len(res.body),
        "sha256": res.sha256,
        "fetched_at_utc": res.fetched_at_utc,
        "skipped": res.skipped,
        "content_type": res.content_type,
    }


def dump_json(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
