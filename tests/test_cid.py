from ipfs_node.app.core import cid

def test_same_data_same_cid():
    assert cid(b"buenas tardes mamawebo") == cid(b"buenas tardes mamawebo")

def test_different_data_different_cid():
    assert cid(b"buenas tardes mamawebo") == cid(b"buenas tardes cabron")

def test_cid_is_hex_sha256():
    assert len(cid(b"hello")) == 64    

