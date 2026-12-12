"""Freeze tracked inputs and manifest-selected raw; never reuse a failed copy."""
import json
import hashlib
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], timeout=30)


def snapshot_entries(root, manifest, tracked):
    """Validate every reference, collect only explicitly named untracked raw."""
    if len(manifest) > 16 * 1024 * 1024:
        raise ValueError('snapshot manifest exceeds budget')
    selected = {}
    for line in manifest.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError('snapshot manifest row invalid')
        digest, name, size = row.get('sha256'), row.get('path'), row.get('bytes')
        if (not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest) or
                name != 'data/raw/' + digest[:2] + '/' + digest or
                not isinstance(size, int) or isinstance(size, bool) or size < 0 or size > 8 * 1024 * 1024):
            raise ValueError('snapshot manifest reference invalid')
        path = root
        for part in Path(name).parts:
            path = path / part
            if path.is_symlink():
                raise ValueError('snapshot symlink refused')
        if not path.is_file() or path.stat().st_size != size:
            raise ValueError('referenced snapshot missing or size mismatch')
        body = path.read_bytes()
        if len(body) != size or hashlib.sha256(body).hexdigest() != digest:
            raise ValueError('referenced snapshot content mismatch')
        if name not in tracked:
            if not isinstance(row.get('url'), str):
                raise ValueError('untracked snapshot source missing')
            source = urlsplit(row['url'])
            host = source.hostname or ''
            if (source.scheme != 'https' or source.username or source.password or
                    source.port not in (None, 443) or not host.endswith(('.go.jp', '.gov.tw', '.gov.cn', '.gov'))):
                raise ValueError('untracked snapshot source is not permitted')
            selected[name] = (name, body, path.stat().st_mode & 0o777)
    return list(selected.values())


def create_release_copy(root, output):
    root, output = root.resolve(), Path(output).absolute()
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(root):
        raise ValueError('release output must be a new directory outside the source tree')
    if (root / '.git/release-candidate.json').exists():
        raise ValueError('a prepared release copy cannot seed a later attempt')
    names = git(root, 'ls-files', '-z').decode().split('\0')
    entries = []
    total = 0
    tracked = set(filter(None, names))
    for name in sorted(tracked):
        path = root / name
        if path.is_symlink():
            raise ValueError('release input symlink refused')
        if path.exists():
            if not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
                raise ValueError('release input exceeds file budget')
            body = path.read_bytes();total += len(body)
            if total > 64 * 1024 * 1024:
                raise ValueError('release input exceeds tree budget')
            entries.append((name, body, path.stat().st_mode & 0o777))
        else:
            entries.append((name, None, None))
    manifests = [body for name, body, mode in entries if name == 'data/raw/manifest.jsonl']
    if len(manifests) != 1 or manifests[0] is None:
        raise ValueError('candidate snapshot manifest missing')
    additions = snapshot_entries(root, manifests[0], tracked)
    total += sum(len(body) for _, body, _ in additions)
    if total > 64 * 1024 * 1024:
        raise ValueError('release input exceeds tree budget')
    # Use the already frozen tracked bytes, not a second read of the source.
    frozen = {name: body for name, body, mode in entries}
    for line in manifests[0].splitlines():
        if line.strip():
            row = json.loads(line)
            if row['path'] in frozen and (frozen[row['path']] is None or
                    hashlib.sha256(frozen[row['path']]).hexdigest() != row['sha256'] or
                    len(frozen[row['path']]) != row['bytes']):
                raise ValueError('tracked snapshot changed while freezing')
    entries.extend(additions)
    # The clone source is this local path, never the remote URL.
    subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', str(root), str(output)],
                   check=True, capture_output=True, timeout=60)
    remote = git(root, 'remote', 'get-url', 'origin').decode().strip()
    if remote != 'https://github.com/daylight-desk/daylight-desk.git' and not Path(remote).is_absolute():
        raise ValueError('release source remote must be the project or a local fixture')
    subprocess.run(['git', '-C', str(output), 'config', 'remote.origin.url', remote],
                   check=True, capture_output=True, timeout=15)
    for name, body, mode in entries:
        destination = output / name
        if body is None:
            destination.unlink(missing_ok=True)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(body);destination.chmod(mode)
    (output / '.git/release-candidate.json').write_text(json.dumps({
        'source_head': git(root, 'rev-parse', 'HEAD').decode().strip(),
        'purpose': 'isolated_edition_preparation', 'automatic_retry': False,
        'snapshot_manifest_sha256': hashlib.sha256(manifests[0]).hexdigest(),
        'collected_untracked_snapshots': sorted(name for name, _, _ in additions)}) + '\n')
    return output
