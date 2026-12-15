import json
from ipfs_node.app.core import chunks, make_manifest



def add_file(store, data, filename, size=256 * 1024):
    for block in chunks(data, size):
        store.put(block)
    file_cid, raw = make_manifest(data, filename, size)
    store.put(raw)
    return file_cid


def get_file(store, file_cid):
    manifest = json.loads(store.get(file_cid))
    data = b"".join(store.get(c) for c in manifest["chunks"])
    if len(data) != manifest["size"]:
        raise ValueError("size mismatch")
    return manifest["filename"], data