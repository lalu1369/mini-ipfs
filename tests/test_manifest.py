import json
import hashlib

from ipfs_node.app.core import make_manifest, cid

def test_manifest_content():
    file_cid, raw = make_manifest(b"abcdefgh", "a.txt", size=3)
    m = json.loads(raw)
    assert m["filename"] == "a.txt"
    assert m["size"] == 8
    assert m["chunks"] == [cid(b"abc"), cid(b"def"), cid(b"gh")]
    assert file_cid == cid(raw)

def test_same_file_same_cid():
    assert make_manifest(b"maricon", "a.txt")[0] == make_manifest(b"maricon", "a.txt")[0]