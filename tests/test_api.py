from fastapi.testclient import TestClient
from ipfs_node.app import main
from ipfs_node.app.store import BlockStore
from ipfs_node.app.core import cid

def make_client(tmp_path):
    main.store = BlockStore(tmp_path)
    return TestClient(main.app)


def test_add_and_get(tmp_path):
    client = make_client(tmp_path)
    r = client.put("/files", files={"file": ("a.txt", b"hello world")})
    assert r.status_code == 200
    file_cid = r.json()["cid"]
    r = client.get(f"/files/{file_cid}")
    assert r.status_code == 200
    assert r.content == b"hello world"


def test_get_missing(tmp_path):
    client = make_client(tmp_path)
    assert client.get("/files/abc").status_code == 404

def test_non_latin_filename(tmp_path):
    client = make_client(tmp_path)
    r = client.put("/files", files={"file": ("ПакМатЛог.pdf", b"data")})
    r = client.get(f"/files/{r.json()['cid']}")
    assert r.status_code == 200
    assert r.content == b"data"

def test_get_block(tmp_path):
    client = make_client(tmp_path)
    block_cid = main.store.put(b"some block")
    r = client.get(f"/blocks/{block_cid}")
    assert r.status_code == 200
    assert r.content == b"some block"
    assert cid(r.content) == block_cid

def test_get_block_missing(tmp_path):
    client = make_client(tmp_path)
    assert client.get("/blocks/abc").status_code == 404

from ipfs_node.app.store import BlockStore
from ipfs_node.app.files import add_file


class FakeResponse:
    def __init__(self, status_code: int, content: bytes):
        self.status_code = status_code
        self.content = content


def use_fake_peer(monkeypatch, peer: BlockStore, corrupt: bool = False):
    def fake_get(url, timeout):
        block_cid = url.rsplit("/", 1)[1]
        if not peer.has(block_cid):
            return FakeResponse(404, b"")
        data = b"garbage" if corrupt else peer.get(block_cid)
        return FakeResponse(200, data)

    monkeypatch.setattr(main, "PEER", "http://peer")
    monkeypatch.setattr(main.httpx, "get", fake_get)


def test_get_file_from_peer(tmp_path, monkeypatch):
    client = make_client(tmp_path)
    peer = BlockStore(tmp_path / "peer")
    file_cid = add_file(peer, b"abcdefgh", "a.txt", size=3)
    use_fake_peer(monkeypatch, peer)

    r = client.get(f"/files/{file_cid}")
    assert r.status_code == 200
    assert r.content == b"abcdefgh"
    assert main.store.has(file_cid)  # block saved locally


def test_reject_corrupted_block_from_peer(tmp_path, monkeypatch):
    client = make_client(tmp_path)
    peer = BlockStore(tmp_path / "peer")
    file_cid = add_file(peer, b"abcdefgh", "a.txt", size=3)
    use_fake_peer(monkeypatch, peer, corrupt=True)

    r = client.get(f"/files/{file_cid}")
    assert r.status_code == 404
    assert not main.store.has(file_cid)

def test_get_manifest(tmp_path):
    client = make_client(tmp_path)
    r = client.put("/files", files={"file": ("a.txt", b"abcdefgh")})
    r = client.get(f"/manifests/{r.json()['cid']}")
    assert r.status_code == 200
    assert r.json()["filename"] == "a.txt"