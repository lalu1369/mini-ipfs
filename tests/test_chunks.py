import pytest

from ipfs_node.app.core import chunks

def test_chunks():
    assert list(chunks(b"abcdefgh", 3)) == [b"abc", b"def", b"gh"]
    assert list(chunks(b"abc", 3)) == [b"abc"]
    assert list(chunks(b"a", 3)) == [b"a"]

def test_chunks_size_invalid():
    with pytest.raises(ValueError):
        list(chunks(b"abc", 0))

def test_chunks_empty():
    assert list(chunks(b"", 3)) == []

