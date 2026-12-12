from fastapi.testclient import TestClient
from ipfs_node.app import main
from ipfs_node.app.store import BlockStore


def make_client(tmp_path):
    main.store = BlockStore(tmp_path)
    return TestClient(main.app)


def test_add_and_get(tmp_path):
    client = make_client(tmp_path)
    r = client.post("/add", files={"file": ("a.txt", b"hello world")})
    assert r.status_code == 200
    file_cid = r.json()["cid"]
    r = client.get(f"/get/{file_cid}")
    assert r.status_code == 200
    assert r.content == b"hello world"


def test_get_missing(tmp_path):
    client = make_client(tmp_path)
    assert client.get("/get/abc").status_code == 404

def test_non_latin_filename(tmp_path):
    client = make_client(tmp_path)
    r = client.post("/add", files={"file": ("ПакМатЛог.pdf", b"data")})
    r = client.get(f"/get/{r.json()['cid']}")
    assert r.status_code == 200
    assert r.content == b"data"