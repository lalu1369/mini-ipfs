import hashlib
import json


def chunks(data, size):
    pieces = []
    for i in range(0, len(data), size):
        pieces.append(data[i:i + size])
    return pieces


def cid(data):
    return hashlib.sha256(data).hexdigest()


def make_manifest(data, filename, size=256 * 1024):
    chunk_cids = []
    for chunk in chunks(data, size):
        chunk_cids.append(cid(chunk))
    manifest = {"filename": filename, "size": len(data), "chunks": chunk_cids}
    raw = json.dumps(manifest, sort_keys=True).encode()
    return cid(raw), raw