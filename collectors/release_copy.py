"""Reuse verified Git history and freeze bounded, manifest-selected deltas."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit
from collectors.git_objects import git, tree, blob_digest, file_hashes

NEW_FILE_LIMIT = 8 * 1024 * 1024
NEW_INPUT_LIMIT = 64 * 1024 * 1024
EMPTY_SHA = hashlib.sha256(b'').hexdigest()


def manifest_rows(manifest):
    if len(manifest) > 16 * 1024 * 1024:
        raise ValueError('snapshot manifest exceeds budget')
    rows = []
    for line in manifest.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError('snapshot manifest row invalid')
        digest, name, size = row.get('sha256'), row.get('path'), row.get('bytes')
        if (not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest) or
                name != 'data/raw/' + digest[:2] + '/' + digest or
                not isinstance(size, int) or isinstance(size, bool) or size < 0):
            raise ValueError('snapshot manifest reference invalid')
        if size == 0 and (digest != EMPTY_SHA or not isinstance(row.get('status'), int) or
                          isinstance(row['status'], bool) or not 100 <= row['status'] <= 599):
            raise ValueError('invalid empty HTTP observation')
        rows.append(row)
    return rows


def snapshot_entries(root, manifest, tracked, historical=None):
    historical = tracked if historical is None else historical
    selected = {}
    for row in manifest_rows(manifest):
        digest, name, size = row['sha256'], row['path'], row['bytes']
        if name not in historical:
            if size > NEW_FILE_LIMIT:
                raise ValueError('new snapshot exceeds file budget')
            if not isinstance(row.get('url'), str):
                raise ValueError('untracked snapshot source missing')
            source = urlsplit(row['url']);host = source.hostname or ''
            if (source.scheme != 'https' or source.username or source.password or
                    source.port not in (None, 443) or not host.endswith(('.go.jp', '.gov.tw', '.gov.cn', '.gov'))):
                raise ValueError('untracked snapshot source is not permitted')
        path = root
        for part in Path(name).parts:
            path = path / part
            if path.is_symlink():
                raise ValueError('snapshot symlink refused')
        # The collector logs empty HTTP responses but deliberately writes no
        # snapshot. Keep that observation; do not fabricate an evidence file.
        if size == 0 and not path.exists():
            continue
        if not path.is_file() or path.stat().st_size != size:
            raise ValueError('referenced snapshot missing or size mismatch')
        if file_hashes(path, size)[0] != digest:
            raise ValueError('referenced snapshot content mismatch')
        if name not in tracked and size:
            body = path.read_bytes()
            if len(body) != size or hashlib.sha256(body).hexdigest() != digest:
                raise ValueError('snapshot changed while freezing')
            selected[name] = (name, body, path.stat().st_mode & 0o777)
    return list(selected.values())


def check_committed_snapshots(root):
    committed = tree(root)
    manifest = committed.get('data/raw/manifest.jsonl')
    if manifest is None or manifest[1] > 16 * 1024 * 1024:
        raise ValueError('committed snapshot manifest missing or oversized')
    body = git(root, 'cat-file', 'blob', manifest[0])
    checked = {}
    for row in manifest_rows(body):
        if row['bytes'] == 0 and row['path'] not in committed:
            # A valid empty observation has no required raw blob.
            continue
        record = committed.get(row['path'])
        if record is None or record[1] != row['bytes']:
            raise ValueError('committed snapshot missing or size mismatch')
        key = record[:2]
        if key not in checked:
            checked[key] = blob_digest(root, *key)
        if checked[key] != row['sha256']:
            raise ValueError('committed snapshot content mismatch')
    return True


def create_release_copy(root, output):
    root, output = root.resolve(), Path(output).absolute()
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(root):
        raise ValueError('release output must be a new directory outside the source tree')
    if (root / '.git/release-candidate.json').exists():
        raise ValueError('a prepared release copy cannot seed a later attempt')
    head = git(root, 'rev-parse', 'HEAD').decode().strip();historical = tree(root)
    tracked = set(filter(None, git(root, 'ls-files', '-z').decode().split('\0')))
    entries = {name: (name, None, None) for name in historical.keys() - tracked}
    total = 0
    for name in sorted(tracked):
        path = root / name
        if path.is_symlink():
            raise ValueError('release input symlink refused')
        if not path.exists():
            entries[name] = (name, None, None);continue
        if not path.is_file():
            raise ValueError('release input must be a regular file')
        size = path.stat().st_size
        mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
        prior = historical.get(name)
        if prior and size == prior[1] and mode == prior[2] and file_hashes(path, size)[1] == prior[0]:
            continue  # Verified historical object, no frozen RAM copy.
        if size > NEW_FILE_LIMIT:
            raise ValueError('release input exceeds new file budget')
        body = path.read_bytes();total += len(body)
        if len(body) != size or total > NEW_INPUT_LIMIT:
            raise ValueError('release input exceeds incremental budget')
        entries[name] = (name, body, mode)
    item = entries.get('data/raw/manifest.jsonl')
    if item is not None:
        manifest = item[1]
    else:
        prior = historical.get('data/raw/manifest.jsonl')
        if prior is None or prior[1] > 16 * 1024 * 1024:
            raise ValueError('candidate snapshot manifest missing or oversized')
        manifest = git(root, 'cat-file', 'blob', prior[0])
    if manifest is None:
        raise ValueError('candidate snapshot manifest missing')
    additions = snapshot_entries(root, manifest, tracked, set(historical))
    for name, body, mode in additions:
        if name not in entries or entries[name][1] is None:
            total += len(body)
        entries[name] = (name, body, mode)
    if total > NEW_INPUT_LIMIT:
        raise ValueError('release input exceeds incremental budget')
    for row in manifest_rows(manifest):
        if row['bytes'] == 0:
            continue
        delta = entries.get(row['path'])
        if delta is not None and (delta[1] is None or len(delta[1]) != row['bytes'] or hashlib.sha256(delta[1]).hexdigest() != row['sha256']):
            raise ValueError('snapshot changed while freezing')
    objects = Path(git(root, 'rev-parse', '--git-path', 'objects').decode().strip())
    objects = objects if objects.is_absolute() else root / objects
    if objects.is_symlink() or (objects / 'info/alternates').exists():
        raise ValueError('release source must have a self-contained local object store')
    object_bytes = 0
    for path in objects.rglob('*'):
        if path.is_symlink():
            raise ValueError('Git object symlink refused')
        if path.is_file():object_bytes += path.stat().st_size
    checkout_bytes = sum(row[1] for row in historical.values())
    required = checkout_bytes + object_bytes + 2 * total + max((row[1] for row in historical.values()), default=0)
    parent = output.parent
    while not parent.exists():parent = parent.parent
    free = shutil.disk_usage(parent).free
    if free < required:
        raise ValueError('insufficient disk for historical checkout and bounded delta')
    remote = git(root, 'remote', 'get-url', 'origin').decode().strip()
    if remote != 'https://github.com/daylight-desk/daylight-desk.git' and not Path(remote).is_absolute():
        raise ValueError('release source remote must be the project or a local fixture')
    # Local clone reuses immutable objects by hardlink where supported; no
    # alternates are used, so deleting/moving the source cannot break the copy.
    subprocess.run(['git', 'clone', '--quiet', '--local', '--no-checkout', str(root), str(output)], check=True, capture_output=True, timeout=60)
    if git(output, 'rev-parse', 'HEAD').decode().strip() != head or git(root, 'rev-parse', 'HEAD').decode().strip() != head:
        raise ValueError('release source HEAD moved')
    subprocess.run(['git', '-C', str(output), 'fsck', '--full', '--strict', '--no-reflogs'], check=True, capture_output=True, timeout=60)
    copied_objects = output / '.git/objects'
    if (copied_objects / 'info/alternates').exists():
        raise ValueError('release copy must not borrow an external object store')
    hardlinked_objects = 0
    for path in objects.rglob('*'):
        destination = copied_objects / path.relative_to(objects)
        if path.is_file() and destination.is_file():
            left, right = path.stat(), destination.stat()
            hardlinked_objects += int((left.st_dev, left.st_ino) == (right.st_dev, right.st_ino))
    subprocess.run(['git', '-C', str(output), 'checkout', '--quiet', 'HEAD', '--', '.'], check=True, capture_output=True, timeout=60)
    subprocess.run(['git', '-C', str(output), 'config', 'remote.origin.url', remote], check=True, capture_output=True, timeout=15)
    for name, body, mode in entries.values():
        destination = output / name
        if body is None:destination.unlink(missing_ok=True)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(body);destination.chmod(mode)
    (output / '.git/release-candidate.json').write_text(json.dumps({
        'source_head': head, 'purpose': 'isolated_edition_preparation', 'automatic_retry': False,
        'snapshot_manifest_sha256': hashlib.sha256(manifest).hexdigest(),
        'collected_untracked_snapshots': sorted(name for name, _, _ in additions),
        'incremental_input_bytes': total, 'historical_checkout_bytes': checkout_bytes,
        'disk_required_bytes': required, 'disk_available_bytes': free,
        'git_objects_verified': True, 'hardlinked_object_files': hardlinked_objects,
        'object_store': 'local_independent_no_alternates'}) + '\n')
    return output
