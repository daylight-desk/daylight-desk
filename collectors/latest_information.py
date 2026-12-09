"""Bind latest-list retrieval times to the earliest saved source/content pair.

Historical event timestamps are deliberately left untouched. This metadata
does not authorize events, confirm a check or advance an index.
"""
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
from pathlib import Path


def stamp(value):
    at = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if at.utcoffset() is None:
        raise ValueError('retrieval timezone missing')
    return at


def build_retrieval_index(root, updates):
    root = Path(root)
    records = (updates or {}).get('records', [])
    if not records:
        return {'schema_version': 1, 'timezone': 'Europe/Zurich', 'originals': []}
    path = root / 'data/raw/manifest.jsonl'
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError('bounded original manifest required')
    lines = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    result = {}
    for item in records:
        url, digest = item['source_url'], item['original_sha256']
        raw = root / 'data/raw' / digest[:2] / digest
        if raw.is_symlink() or not raw.is_file() or raw.stat().st_size > 8 * 1024 * 1024 or hashlib.sha256(raw.read_bytes()).hexdigest() != digest:
            raise ValueError('saved original integrity required')
        matches = [r for r in lines if r.get('url') == url and r.get('sha256') == digest and r.get('status') == 200
                   and r.get('path') == 'data/raw/' + digest[:2] + '/' + digest and r.get('bytes') == raw.stat().st_size]
        if not matches:
            raise ValueError('source/content retrieval binding missing')
        first = min(stamp(r['fetched_at_utc']) for r in matches)
        if first > stamp(item['observed_at']):
            raise ValueError('notice predates original evidence')
        key = (url, digest)
        result[key] = {'source_url': url, 'original_sha256': digest,
                       'first_retrieved_at': first.astimezone(ZoneInfo("Europe/Zurich")).isoformat(),
                       'basis': 'earliest_successful_source_content_manifest_record'}
    return {'schema_version': 1, 'timezone': 'Europe/Zurich', 'originals': [result[k] for k in sorted(result)]}
