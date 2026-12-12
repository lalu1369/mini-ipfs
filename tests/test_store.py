from ipfs_node.app.store import BlockStore


def test_put_and_get(tmp_path):
    store = BlockStore(tmp_path)
    c = store.put(b"hello")
    assert store.get(c) == b"hello"
    assert store.has(c)


def test_missing_block(tmp_path):
    store = BlockStore(tmp_path)
    assert not store.has("abc")