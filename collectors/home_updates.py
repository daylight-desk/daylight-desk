"""Curated published references, not an intake of newly fetched originals.

The checked-in selection and its display text require ordinary content review.
Neither a raw snapshot nor a manifest row can add a message on its own.
"""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from collectors.economic_updates import bounded, instant
from collectors.textutil import extract_main_text, drop_link_junk, clip

LANGUAGES = {'ja', 'zh-Hant', 'en'}


def official_url(value):
    if not isinstance(value, str):return False
    p=urlsplit(value)
    return p.scheme=='https' and not p.username and not p.password and p.port in (None,443) and bool(p.hostname) and (
        p.hostname.endswith(('.go.jp','.gov.tw','.gov.cn','.gov')))


def first_retrieval(root, entry, source, manifest):
    digest=entry.get('original_sha256')
    if digest is None:
        return None
    if not re.fullmatch(r'[a-f0-9]{64}',digest):raise ValueError('invalid original digest')
    name='data/raw/'+digest[:2]+'/'+digest
    body=bounded(root/name,root=root)
    if hashlib.sha256(body).hexdigest()!=digest:raise ValueError('original integrity mismatch')
    if entry['reference']['kind']=='event':
        encoding=entry.get('encoding')
        if encoding not in {'utf-8','shift_jis','cp932','big5','gb18030'}:raise ValueError('explicit supported source encoding required')
        html=body.decode(encoding,errors='strict')
        excerpt=clip(extract_main_text(html) or drop_link_junk(html),800)
        if not source.get('quote') or excerpt!=source['quote']:
            raise ValueError('published quote does not match exact source content')
    matching=[row for row in manifest if row.get('url')==entry['source_url'] and row.get('sha256')==digest
              and row.get('status')==200 and not row.get('error') and not row.get('skipped')
              and row.get('path')==name and row.get('bytes')==len(body)]
    if not matching:raise ValueError('source/content successful retrieval binding missing')
    return min(instant(row['fetched_at_utc']) for row in matching).astimezone(ZoneInfo('Europe/Zurich')).isoformat()


def build_home_updates(root, events, notes):
    root=Path(root);selection=root/'content/home_updates.json'
    if not selection.exists():return {'schema_version':1,'timezone':'Europe/Zurich','records':[]}
    spec=json.loads(bounded(selection,256*1024,root=root))
    if spec.get('schema_version')!=1 or not isinstance(spec.get('records'),list) or len(spec['records'])>32:
        raise ValueError('home selection schema or budget')
    published_events={row['id']:row for row in (events or {}).get('events',[])}
    published_notes={row['id']:row for row in (notes or {}).get('records',[])}
    manifest=[json.loads(line) for line in bounded(root/'data/raw/manifest.jsonl',16*1024*1024,root=root).splitlines() if line.strip()]
    result=[];seen=set()
    for entry in spec['records']:
        ref=entry.get('reference',{});key=(ref.get('kind'),ref.get('id'))
        if key in seen or key[0] not in {'event','note'}:raise ValueError('duplicate or unknown published reference')
        seen.add(key)
        url=entry.get('source_url')
        if not official_url(url):raise ValueError('official source URL required')
        if entry.get('kind') not in {'page_snapshot','official_notice'}:raise ValueError('home message kind required')
        if key[0]=='event':
            record=published_events.get(key[1])
            if not record or record.get('status') in {'pending','rejected'}:raise ValueError('reference is not a published event')
            sources=[row for row in record.get('sources',[]) if row.get('role')=='primary' and row.get('url')==url]
            if len(sources)!=1:raise ValueError('published event source binding mismatch')
            source=sources[0]
            href='event.html?id='+record['id']
            record_date=record.get('occurred_at')
        else:
            record=published_notes.get(key[1])
            if (not record or record.get('source_url')!=url or entry.get('original_sha256')!=record.get('original_sha256')):
                raise ValueError('reference is not the published source note')
            source={'url':url}
            href=url;record_date=record.get('source_date_text')
        title=entry.get('title',record.get('title'))
        if not isinstance(title,dict) or set(title)!=LANGUAGES or any(not isinstance(v,str) or not v.strip() or len(v)>500 for v in title.values()):
            raise ValueError('three-language display title required')
        acquired=first_retrieval(root,entry,source,manifest)
        result.append({'reference':ref,'kind':entry['kind'],'title':title,'source_url':url,'href':href,
                       'original_sha256':entry.get('original_sha256'),'first_retrieved_at':acquired,
                       'date_basis':'source_content_first_success' if acquired else 'record_date',
                       'record_date':record_date,'display_only':True,
                       'summary':record.get('summary') if key[0]=='note' else None,
                       'quote':record.get('original_quote') if key[0]=='note' else source.get('quote'),
                       **({'original_cells': record['original_cells']} if key[0]=='note' and record.get('original_cells') else {}),
                       'note_scope':record.get('scope') if key[0]=='note' else None})
    def order(row):
        if row['first_retrieved_at']:
            at=instant(row['first_retrieved_at'])
            return (at.astimezone(ZoneInfo('Europe/Zurich')).date().isoformat(),at.timestamp())
        value=row.get('record_date') or ''
        return (value if re.fullmatch(r'\d{4}-\d{2}-\d{2}',value) else '',float('-inf'))
    result.sort(key=lambda row:(order(row),row['reference']['kind'],row['reference']['id']),reverse=True)
    return {'schema_version':1,'timezone':'Europe/Zurich','records':result}
