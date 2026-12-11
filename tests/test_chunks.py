import sys
import os
import pytest

# Le decimos a Python que busque en la carpeta raíz (donde está ipfs_node)
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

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