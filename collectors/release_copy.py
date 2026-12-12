"""Local-only tracked-tree release preparation, never a failed-copy baseline."""
import json
from pathlib import Path
import shutil
import subprocess


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], timeout=30)


def create_release_copy(root, output):
    root, output = root.resolve(), Path(output).absolute()
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(root):
        raise ValueError('release output must be a new directory outside the source tree')
    if (root / '.git/release-candidate.json').exists():
        raise ValueError('a prepared release copy cannot seed a later attempt')
    names = git(root, 'ls-files', '-z').decode().split('\0')
    entries = []
    total = 0
    for name in filter(None, names):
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
        'purpose': 'isolated_edition_preparation', 'automatic_retry': False}) + '\n')
    return output
