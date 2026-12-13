import os

from urllib.parse import quote
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response
from ipfs_node.app.files import add_file, get_file
from ipfs_node.app.store import BlockStore

store = BlockStore(os.getenv("DATA_DIR", "data"))
app = FastAPI()


@app.post("/add")
async def add(file: UploadFile):
    data = await file.read()
    file_cid = add_file(store, data, file.filename)
    return {"cid": file_cid}


@app.get("/get/{file_cid}")
def get(file_cid: str):
    if not store.has(file_cid):
        raise HTTPException(status_code=404, detail="not found")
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