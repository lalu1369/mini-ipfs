from pathlib import Path
from ipfs_node.app.core import cid


class BlockStore:
    def __init__(self, root: str | Path): #se ejecuta cuando creamos un almacen nuevo
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, data: bytes) -> str: #guardamos el bloque
        block_cid = cid(data)
        path = self.root / block_cid
        if not path.exists():  # deduplication: same content, saved once
            path.write_bytes(data)
        return block_cid

    def get(self, block_cid: str) -> bytes: #leer un bloque 
        data = (self.root / block_cid).read_bytes()
        if cid(data) != block_cid:  # integrity check
            raise ValueError("corrupted block")
        return data

    def has(self, block_cid: str) -> bool:
        return (self.root / block_cid).exists()