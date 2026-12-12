"""Bounded readers for immutable local Git trees and blob contents."""
import hashlib
import subprocess


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], timeout=30)


def tree(root, revision='HEAD'):
    result = {}
    for entry in git(root, 'ls-tree', '-r', '-z', '-l', revision).split(b'\0'):
        if not entry:
            continue
        meta, name = entry.split(b'\t', 1)
        mode, kind, oid, size = meta.split()
        if kind != b'blob' or mode not in (b'100644', b'100755'):
            raise ValueError('release tree requires regular blobs')
        result[name.decode()] = (oid.decode(), int(size), 0o755 if mode == b'100755' else 0o644)
    return result


def blob_digest(root, oid, size):
    process = subprocess.Popen(['git', '-C', str(root), 'cat-file', 'blob', oid], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    sha, object_sha, count = hashlib.sha256(), hashlib.sha1(b'blob ' + str(size).encode() + b'\0'), 0
    try:
        while True:
            chunk = process.stdout.read(65536)
            if not chunk:
                break
            count += len(chunk)
            if count > size:
                raise ValueError('Git blob exceeds declared size')
            sha.update(chunk);object_sha.update(chunk)
        if process.wait(timeout=30) != 0 or count != size or object_sha.hexdigest() != oid:
            raise ValueError('Git blob integrity mismatch')
    finally:
        if process.poll() is None:
            process.kill();process.wait()
        process.stdout.close();process.stderr.close()
    return sha.hexdigest()


def file_hashes(path, size):
    sha, oid, count = hashlib.sha256(), hashlib.sha1(b'blob ' + str(size).encode() + b'\0'), 0
    with path.open('rb') as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            count += len(chunk)
            if count > size:
                raise ValueError('release input changed while reading')
            sha.update(chunk);oid.update(chunk)
    if count != size:
        raise ValueError('release input changed while reading')
    return sha.hexdigest(), oid.hexdigest()
