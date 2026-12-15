from pathlib import Path

import psycopg

from ipfs_node.app.core import cid


class BlockStore:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, data):
        block_cid = cid(data)
        path = self.root / block_cid
        if not path.exists():  # deduplication: same content, saved once
            path.write_bytes(data)
        return block_cid

    def get(self, block_cid):
        data = (self.root / block_cid).read_bytes()
        if cid(data) != block_cid:  # integrity check
            raise ValueError("corrupted block")
        return data

    def has(self, block_cid):
        return (self.root / block_cid).exists()


class PgBlockStore:
    def __init__(self, url):
        self.conn = psycopg.connect(url, autocommit=True)
        self.conn.execute("CREATE TABLE IF NOT EXISTS blocks (cid TEXT PRIMARY KEY, data BYTEA NOT NULL)")

    def put(self, data):
        block_cid = cid(data)
        self.conn.execute(
            "INSERT INTO blocks (cid, data) VALUES (%s, %s) ON CONFLICT (cid) DO NOTHING",
            (block_cid, data),
        )
        return block_cid

    def get(self, block_cid):
        row = self.conn.execute("SELECT data FROM blocks WHERE cid = %s", (block_cid,)).fetchone()
        data = bytes(row[0])
        if cid(data) != block_cid:  # integrity check
            raise ValueError("corrupted block")
        return data

    def has(self, block_cid):
        row = self.conn.execute("SELECT 1 FROM blocks WHERE cid = %s", (block_cid,)).fetchone()
        return row is not None