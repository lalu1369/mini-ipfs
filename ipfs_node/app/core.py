import hashlib
import json 

#aqui es donde cortamos en pedacitos 
def chunks(data, size: int):
    if size <= 0:
         raise ValueError("size should be > 0 ")
    for i in range(0, len(data), size):
        yield data[i:i + size]

#aqui ortogamos el hash
def cid(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

#organizamos los pedacitos y creamos un manifiesto(lista de instrucciones)
def make_manifest(data: bytes, filename: str, size: int = 256 * 1024) -> tuple[str, bytes]:
    manifest = {
        "filename": filename,
        "size": len(data),
        "chunks": [cid(c) for c in chunks(data, size)],
    }
    raw = json.dumps(manifest, sort_keys=True).encode()
    return cid(raw), raw
