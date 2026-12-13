from pathlib import Path

import psycopg

from ipfs_node.app.core import cid


class BlockStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, data: bytes) -> str:
        block_cid = cid(data)
        path = self.root / block_cid
        if not path.exists():  # deduplication: same content, saved once
            path.write_bytes(data)
        return block_cid

    def get(self, block_cid: str) -> bytes:
        data = (self.root / block_cid).read_bytes()
        if cid(data) != block_cid:  # integrity check
            raise ValueError("corrupted block")
        return data

    def has(self, block_cid: str) -> bool:
        return (self.root / block_cid).exists()


class PgBlockStore:
    def __init__(self, url: str):
        self.url = url
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS blocks ("
                "cid TEXT PRIMARY KEY, data BYTEA NOT NULL)"
            )

    def _connect(self):
        return psycopg.connect(self.url, autocommit=True)

    def put(self, data: bytes) -> str:
        block_cid = cid(data)
        with self._connect() as conn:
            conn.execute(  # deduplication: same CID, saved once
                "INSERT INTO blocks (cid, data) VALUES (%s, %s) "
                "ON CONFLICT (cid) DO NOTHING",
                (block_cid, data),
            )
        return block_cid

    def get(self, block_cid: str) -> bytes:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data FROM blocks WHERE cid = %s", (block_cid,)
            ).fetchone()
        if row is None:
            raise KeyError(block_cid)
        data = bytes(row[0])
        if cid(data) != block_cid:  # integrity check
            raise ValueError("corrupted block")
        return data

    def has(self, block_cid: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM blocks WHERE cid = %s", (block_cid,)
            ).fetchone()
        return row is not None