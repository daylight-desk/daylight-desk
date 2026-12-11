"""Deterministic source-list notes, separate from pressure events and scoring."""
from datetime import datetime
import csv
import io
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

LANGUAGES = {'ja', 'zh-Hant', 'en'}
SOURCE = 'https://www.customs.go.jp/toukei/info/index.htm'
REQUEST_PROOF_SHA256 = '954678a07a5f6641acb40c9d4da417bd24baaed7f39b7fa16be02795a2614669'
TAIWAN_SOURCE = 'https://service.mof.gov.tw/public/data/statistic/trade/u2010ex.csv'
TAIWAN_SHA = '24e2e5a51df7fde9ded7c7525cbf20e961de4cdea72a730a50d4dd21ef472e73'
TAIWAN_PREVIOUS = '90a468b0befb1b7e9857ee8532eb1315f0fa60af83b3d165465f47f426336843'


def taiwan_note(root, value, body, manifest):
    """One curated CSV row, with separate verbatim cells and retrieval evidence."""
    if (value['original_sha256'] != TAIWAN_SHA or value.get('previous_sha256') != TAIWAN_PREVIOUS
            or value.get('source_commit') != '10fbb84050ff08fe3de35186d5ca1dffc40534d8'):
        raise ValueError('source note CSV original selection mismatch')
    rows = list(csv.reader(io.StringIO(body.decode('big5', errors='strict'))))
    previous_path = 'data/raw/' + TAIWAN_PREVIOUS[:2] + '/' + TAIWAN_PREVIOUS
    previous = bounded(root / previous_path, root=root)
    if hashlib.sha256(previous).hexdigest() != TAIWAN_PREVIOUS:
        raise ValueError('source note previous original integrity mismatch')
    old_rows = list(csv.reader(io.StringIO(previous.decode('big5', errors='strict'))))
    cells = [rows[0][0], rows[0][3], rows[326][0], rows[326][3], rows[337][0], rows[337][3]]
    if cells != ['Exports to Country (Unit: US$ Thousand)', '中國大陸(千元)',
                 '2026年累計至11月', '116961588', '2026年11月', '12461834']:
        raise ValueError('source note CSV cells mismatch')
    if rows[0][4] != '香港(千元)' or rows[0][16] != '澳門(千元)' or any(r[0] == '2026年11月' for r in old_rows):
        raise ValueError('source note CSV scope or previous row mismatch')
    successful = lambda sha, path, size: [r for r in manifest if r.get('url') == TAIWAN_SOURCE
        and r.get('sha256') == sha and r.get('path') == path and r.get('bytes') == size
        and r.get('status') == 200 and not r.get('error') and not r.get('skipped')]
    current = successful(TAIWAN_SHA, value['original_path'], len(body))
    old = successful(TAIWAN_PREVIOUS, previous_path, len(previous))
    observed = instant(value['observed_at'])
    if not current or min(instant(r['fetched_at_utc']) for r in current) != observed or not old or max(instant(r['fetched_at_utc']) for r in old) >= observed:
        raise ValueError('source note CSV first retrieval binding mismatch')
    if value.get('source_date_text') is not None or value.get('statistical_period_text') != '2026年11月':
        raise ValueError('source note CSV date or period mismatch')
    return dict(value, kind='official_statistics_csv_row', score_eligible=False,
                scope='saved_statistics_row_only', original_quote='\n'.join(cells),
                original_cells=[{'row': r, 'column': c, 'text': rows[r-1][c-1]}
                                for r, c in [(1, 1), (1, 4), (327, 1), (327, 4), (338, 1), (338, 4)]])


def bounded(path, limit=4 * 1024 * 1024, *, root):
    path, root = path.absolute(), root.absolute()
    if not path.is_relative_to(root):
        raise ValueError('source note input outside tree')
    current = path
    while True:
        if current.is_symlink():
            raise ValueError('source note input may not be a symlink')
        if current == root:
            break
        current = current.parent
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError('source note input must be a bounded regular file')
    return path.read_bytes()


def instant(value):
    if not isinstance(value, str):
        raise ValueError('source note time missing')
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.utcoffset() is None:
        raise ValueError('source note time zone missing')
    return result


class Entries(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = None
        self.date = False
        self.anchor = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'dl':
            self.row = {'date': '', 'title': '', 'href': ''}
        if self.row is not None:
            if tag == 'span' and attrs.get('class') == 'newsDate':
                self.date = True
            if tag == 'a':
                self.anchor = True
                self.row['href'] = attrs.get('href', '')

    def handle_endtag(self, tag):
        if tag == 'span':
            self.date = False
        if tag == 'a':
            self.anchor = False
        if tag == 'dl' and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, value):
        if self.row is not None:
            if self.date:
                self.row['date'] += value
            if self.anchor:
                self.row['title'] += value


def build_updates(root):
    root = Path(root)
    source = json.loads(bounded(root / 'content/economic_updates.json', 256 * 1024, root=root))
    if source.get('schema_version') != 1 or not isinstance(source.get('records'), list) or len(source['records']) > 32:
        raise ValueError('source note schema or budget invalid')
    proof = bounded(root / 'content/economic_update_requests.json', root=root)
    if hashlib.sha256(proof).hexdigest() != REQUEST_PROOF_SHA256:
        raise ValueError('source note saved request evidence changed')
    status = json.loads(proof)
    manifest = [json.loads(line) for line in bounded(root / 'data/raw/manifest.jsonl', 8 * 1024 * 1024, root=root).splitlines()]
    records = []
    ids = set()
    for record in source['records']:
        value = dict(record)
        if not re.fullmatch(r'[a-z0-9-]{1,100}', value.get('id', '')) or value['id'] in ids:
            raise ValueError('source note identity invalid')
        ids.add(value['id'])
        sha = value.get('original_sha256', '')
        customs = value.get('source') == 'japan_customs' and value.get('source_url') == SOURCE and value.get('original_encoding') == 'shift_jis'
        taiwan = value.get('source') == 'taiwan_mof' and value.get('source_url') == TAIWAN_SOURCE and value.get('original_encoding') == 'big5'
        if not re.fullmatch(r'[a-f0-9]{64}', sha) or not (customs or taiwan):
            raise ValueError('source note source invalid')
        if not re.fullmatch(r'[a-f0-9]{40}', value.get('source_commit', '')) or value.get('publication_date') is not None:
            raise ValueError('source note publication date is not established')
        if customs and value['source_commit'] != status.get('source_commit'):
            raise ValueError('source note request commit mismatch')
        for key in ('title', 'summary'):
            if set(value.get(key, {})) != LANGUAGES or any(not isinstance(v, str) or not v.strip() or len(v) > 2000 for v in value[key].values()):
                raise ValueError('source note localization invalid')
        path = 'data/raw/' + sha[:2] + '/' + sha
        body = bounded(root / path, root=root)
        if hashlib.sha256(body).hexdigest() != sha or len(body) != value.get('original_bytes'):
            raise ValueError('source note original integrity mismatch')
        observed = instant(value['observed_at'])
        if observed.isoformat() != observed.astimezone(ZoneInfo('Europe/Zurich')).isoformat():
            raise ValueError('source note display time must be Europe/Zurich')
        if taiwan:
            value['original_path'] = path
            records.append(taiwan_note(root, value, body, manifest))
            continue
        requests = [r for row in status['sources'] if row.get('collector') == value['source'] for r in row['http']
                    if r.get('url') == SOURCE and r.get('sha256') == sha and r.get('status') == 200 and not r.get('error')
                    and instant(r['fetched_at_utc']) == observed]
        # The actual raw manifest has no collector column. Its exact official
        # URL binds the source; the pinned request record carries the collector.
        observations = [r for r in manifest if r.get('url') == SOURCE and r.get('sha256') == sha
                        and r.get('path') == path and r.get('bytes') == len(body) and r.get('status') == 200 and instant(r['fetched_at_utc']) == observed]
        if len(requests) != 1 or len(observations) != 1:
            raise ValueError('source note request or manifest binding mismatch')
        parser = Entries()
        parser.feed(body.decode('shift_jis', errors='strict'))
        matching = [r for r in parser.rows if r['date'] == value.get('source_date_text') and r['title'] == value.get('original_title')
                    and urljoin(SOURCE, r['href']) == value.get('linked_url')]
        if len(matching) != 1 or not value.get('statistical_period_text') or value['statistical_period_text'] not in matching[0]['title']:
            raise ValueError('source note quotation or period mismatch')
        value.update(original_path=path, kind='official_statistics_list_entry', score_eligible=False,
                     scope='saved_list_entry_only', original_quote=matching[0]['date'] + ' ' + matching[0]['title'])
        records.append(value)
    return {'schema_version': 1, 'timezone': 'Europe/Zurich', 'records': sorted(records, key=lambda r: (r['observed_at'], r['id']), reverse=True)}


def write_updates(path, value):
    body = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    if len(body) > 512 * 1024:
        raise ValueError('source note output exceeds budget')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.economic-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    result = build_updates(root)
    write_updates(root / 'data/economic_updates.json', result)
    print(json.dumps({'source_notes_generated': len(result['records']), 'events_generated': 0, 'indices_changed': False}))
