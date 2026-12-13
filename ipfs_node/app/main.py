import os
import json
import httpx

from ipfs_node.app.core import cid
from urllib.parse import quote
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response
from ipfs_node.app.files import add_file, get_file
from ipfs_node.app.store import BlockStore

store = BlockStore(os.getenv("DATA_DIR", "data"))
app = FastAPI()

PEERS = [p for p in os.getenv("PEERS", "").split(",") if p]


def fetch_block(block_cid: str) -> bool:
    if store.has(block_cid):
        return True
    for peer in PEERS:
        try:
            r = httpx.get(f"{peer}/block/{block_cid}", timeout=5)
        except httpx.HTTPError:
            continue  # peer down, try the next one
        if r.status_code == 200 and cid(r.content) == block_cid:
            store.put(r.content)
            return True
    return False

@app.post("/add")
async def add(file: UploadFile):
    data = await file.read()
    file_cid = add_file(store, data, file.filename)
    return {"cid": file_cid}


@app.get("/get/{file_cid}")
def get(file_cid: str):
    if not fetch_block(file_cid):
        raise HTTPException(status_code=404, detail="not found")
    manifest = json.loads(store.get(file_cid))
    for block_cid in manifest["chunks"]:
        if not fetch_block(block_cid):
            raise HTTPException(status_code=502, detail="missing block")
    filename, data = get_file(store, file_cid)
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )

@app.get("/block/{block_cid}")
def get_block(block_cid: str):
    if not store.has(block_cid):
        raise HTTPException(status_code=404, detail="not found")
    return Response(content=store.get(block_cid), media_type="application/octet-stream")