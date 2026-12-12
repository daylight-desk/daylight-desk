"""Edition issue times frozen only by explicit release preparation."""
import hashlib
import json
import re
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('Europe/Zurich')


def instant(value):
    if not isinstance(value, str):
        raise ValueError('edition time missing')
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.utcoffset() is None:
        raise ValueError('edition time requires offset')
    return result


def content_digest(events, notes, home):
    value = {'events': sorted(events, key=lambda r: r['id']),
             'notes': sorted((notes or {}).get('records', []), key=lambda r: r['id']),
             'home': (home or {}).get('records', [])}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def history(root):
    path = root / 'content/publication_history.json'
    if not path.exists():
        return {'schema_version': 2, 'records': []}
    if path.is_symlink() or path.stat().st_size > 1024 * 1024:
        raise ValueError('edition ledger input exceeds budget or is a symlink')
    value = json.loads(path.read_text(encoding='utf-8'))
    if value.get('schema_version') != 2 or not isinstance(value.get('records'), list) or len(value['records']) > 4096:
        raise ValueError('invalid edition ledger')
    previous = None
    for row in value['records']:
        if (not re.fullmatch(r'[a-f0-9]{64}', row.get('content_sha256', '')) or
                row.get('time_basis') not in ('known_publication', 'edition_issue')):
            raise ValueError('invalid edition record')
        at = instant(row.get('publication_at'))
        if previous is not None and at <= previous:
            raise ValueError('edition ledger is not increasing')
        if row['time_basis'] == 'known_publication' and (
                not re.fullmatch(r'[a-f0-9]{40}', row.get('commit', '')) or
                not re.fullmatch(r'[a-f0-9-]{36}', row.get('deployment_id', ''))):
            raise ValueError('known publication receipt binding missing')
        previous = at
    return value


def build_publication(root, events, notes, home, *, prepare_release=False, clock=None):
    digest = content_digest(events, notes, home)
    ledger = history(root)
    last = ledger['records'][-1] if ledger['records'] else None
    matches = last is not None and last['content_sha256'] == digest
    if prepare_release and not matches:
        if len(ledger['records']) >= 4096:
            raise ValueError('edition ledger budget reached')
        at = clock() if clock is not None else datetime.now(ZONE)
        if at.utcoffset() is None:
            raise ValueError('edition preparation clock requires offset')
        if last and at <= instant(last['publication_at']):
            raise ValueError('edition preparation clock did not advance')
        last = {'content_sha256': digest, 'publication_at': at.astimezone(ZONE).isoformat(),
                'time_basis': 'edition_issue'}
        ledger['records'].append(last)
        from collectors.httputil import dump_json
        dump_json(root / 'content/publication_history.json', ledger)
        matches = True
    return {'schema_version': 2, 'timezone': 'Europe/Zurich',
            'content_sha256': digest,
            'publication_at': last['publication_at'] if matches else None,
            'time_basis': last['time_basis'] if matches else None,
            'deployment_id': last.get('deployment_id') if matches else None,
            'commit': last.get('commit') if matches else None}


def check_binding(root):
    def read(name):
        path = root / name
        if path.is_symlink() or path.stat().st_size > 8 * 1024 * 1024:
            raise ValueError('edition binding input invalid')
        return json.loads(path.read_text(encoding='utf-8'))
    events = read('data/events.json')['events']
    notes, home = read('data/economic_updates.json'), read('data/home_updates.json')
    actual = read('data/publication.json')
    expected = build_publication(root, events, notes, home)
    rows = history(root)['records']
    # An honestly absent current-edition record is permitted. Fabricated,
    # stale or malformed claims still fail exact comparison with the export.
    if (actual != expected or (expected['publication_at'] is not None and
            (not rows or actual['content_sha256'] != rows[-1]['content_sha256']))):
        raise ValueError('edition content, metadata and ledger binding mismatch')
    return True


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-binding', action='store_true', required=True)
    parser.parse_args()
    try:
        check_binding(Path(__file__).resolve().parents[1])
        from collectors.release_copy import check_committed_snapshots
        check_committed_snapshots(Path(__file__).resolve().parents[1])
    except (ValueError, OSError, KeyError, IndexError):
        raise SystemExit('STOP: edition binding mismatch')
    print('EDITION BINDING OK')
