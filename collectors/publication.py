"""Content publication clocks come from successful production deployment receipts.

Exporting never invents a publication time. A receipt for a different content
revision is retained in history but cannot timestamp the current revision.
"""
import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('Europe/Zurich')


def read_json(path):
    if path.is_symlink() or path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError('publication input exceeds budget or is a symlink')
    return json.loads(path.read_text(encoding='utf-8'))


def instant(value):
    if not isinstance(value, str):
        raise ValueError('publication time missing')
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.utcoffset() is None:
        raise ValueError('publication time requires offset')
    return result


def content_digest(events, notes):
    value = {'events': sorted(events, key=lambda r: r['id']),
             'notes': sorted((notes or {}).get('records', []), key=lambda r: r['id'])}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def history(root):
    path = root / 'content/publication_history.json'
    value = read_json(path) if path.exists() else {'schema_version': 1, 'records': []}
    if value.get('schema_version') != 1 or not isinstance(value.get('records'), list) or len(value['records']) > 4096:
        raise ValueError('invalid publication history')
    previous = None
    ids = set()
    for row in value['records']:
        if (not re.fullmatch(r'[a-f0-9]{64}', row.get('content_sha256', '')) or
                not re.fullmatch(r'[a-f0-9]{40}', row.get('commit', '')) or
                not re.fullmatch(r'[a-f0-9-]{36}', row.get('deployment_id', '')) or
                row['deployment_id'] in ids or row.get('status') != 'success'):
            raise ValueError('invalid publication receipt')
        at = instant(row.get('published_at'))
        if previous is not None and at <= previous:
            raise ValueError('publication history is not increasing')
        ids.add(row['deployment_id'])
        previous = at
    return value


def build_publication(root, events, notes):
    digest = content_digest(events, notes)
    rows = history(root)['records']
    last = rows[-1] if rows else None
    matches = last is not None and last['content_sha256'] == digest
    return {'schema_version': 1, 'timezone': 'Europe/Zurich',
            'content_sha256': digest,
            'published_at': last['published_at'] if matches else None,
            'deployment_id': last['deployment_id'] if matches else None,
            'commit': last['commit'] if matches else None}


def git_json(root, commit, path):
    result = subprocess.run(['git', '-C', str(root), 'show', commit + ':' + path],
                            check=True, capture_output=True, timeout=15)
    if len(result.stdout) > 8 * 1024 * 1024:
        raise ValueError('deployed content exceeds budget')
    return json.loads(result.stdout)


def record_deployment(root, response):
    """Import an original Cloudflare GET deployment response; no network writes.

    The caller obtains the original via the approved release path and retains
    it outside the public tree. This validates bindings, not API authenticity.
    """
    deployment = response.get('result', response)
    if 'success' in response and response['success'] is not True:
        raise ValueError('deployment lookup unsuccessful')
    stage = deployment.get('latest_stage', {})
    meta = deployment.get('deployment_trigger', {}).get('metadata', {})
    commit, identity = meta.get('commit_hash', ''), deployment.get('id', '')
    if (stage.get('name') != 'deploy' or stage.get('status') != 'success' or
            deployment.get('environment') != 'production' or meta.get('branch') != 'main' or
            not re.fullmatch(r'[a-f0-9]{40}', commit) or
            not re.fullmatch(r'[a-f0-9-]{36}', identity) or
            deployment.get('url') != 'https://' + identity[:8] + '.daylight-desk.pages.dev'):
        raise ValueError('successful target production deployment required')
    published = instant(stage.get('ended_on'))
    events = git_json(root, commit, 'data/events.json')['events']
    notes = git_json(root, commit, 'data/economic_updates.json')
    digest = content_digest(events, notes)
    value = history(root)
    rows = value['records']
    # The same revision was already published: retries and metadata-only deploys
    # retain its first successful publication, even when their receipts are newer.
    if rows and rows[-1]['content_sha256'] == digest:
        return False
    if rows and published <= instant(rows[-1]['published_at']):
        raise ValueError('stale deployment cannot advance publication')
    if any(row['deployment_id'] == identity for row in rows):
        raise ValueError('duplicate deployment receipt')
    rows.append({'content_sha256': digest, 'published_at': published.astimezone(ZONE).isoformat(),
                 'deployment_id': identity, 'commit': commit, 'status': 'success'})
    from collectors.httputil import dump_json
    dump_json(root / 'content/publication_history.json', value)
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deployment-response', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(json.dumps({'publication_record_added': record_deployment(root, read_json(args.deployment_response))}))
