from ipfs_node.app.store import BlockStore
from ipfs_node.app.files import add_file, get_file


def test_add_and_get_file(tmp_path):
    store = BlockStore(tmp_path)
    file_cid = add_file(store, b"abcdefgh", "a.txt", size=3)
    assert get_file(store, file_cid) == ("a.txt", b"abcdefgh")


def test_same_file_same_cid(tmp_path):
    store = BlockStore(tmp_path)
    assert add_file(store, b"hello", "a.txt") == add_file(store, b"hello", "a.txt")