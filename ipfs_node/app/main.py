import json
import os
import threading
import time

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.responses import Response

from ipfs_node.app.core import cid
from ipfs_node.app.files import add_file, get_file
from ipfs_node.app.store import BlockStore, PgBlockStore

# Use Postgres if DATABASE_URL is set, otherwise save blocks in a folder
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    store = PgBlockStore(DATABASE_URL)
else:
    store = BlockStore(os.getenv("DATA_DIR", "data"))

PEER = os.getenv("IPFS_PEER", "") 
MY_URL = os.getenv("NODE_URL", "")  

PEERS = []
if PEER:
    PEERS.append(PEER)

app = FastAPI(title="ipfs-node")


def join_network():
    """Say hello to IPFS_PEER and to every node it knows."""
    known = []
    for attempt in range(15):  # the peer may still be starting, so try again
        try:
            r = httpx.post(f"{PEER}/peers", params={"url": MY_URL}, timeout=5)
            known = r.json()["peers"]
            break
        except httpx.HTTPError:
            time.sleep(2)
    for url in known:
        if url != MY_URL and url not in PEERS:
            PEERS.append(url)
            try:
                httpx.post(f"{url}/peers", params={"url": MY_URL}, timeout=5)
            except httpx.HTTPError:
                pass  # that node is down


def fetch_block(block_cid):
    """Make sure we have the block: look locally, otherwise ask the peers."""
    if store.has(block_cid):
        return True
    for peer in PEERS:
        try:
            r = httpx.get(f"{peer}/blocks/{block_cid}", timeout=5)
        except httpx.HTTPError:
            continue  # this peer is down, try the next one
        if r.status_code == 200 and cid(r.content) == block_cid:
            store.put(r.content)
            return True
    return False


def fetch_file(file_cid):
    """Fetch the manifest and all its chunks. Returns the manifest."""
    if not fetch_block(file_cid):
        raise HTTPException(status_code=404, detail="not found")
    manifest = json.loads(store.get(file_cid))
    for block_cid in manifest["chunks"]:
        if not fetch_block(block_cid):
            raise HTTPException(status_code=502, detail="missing block")
    return manifest


def notify_peers(file_cid):
    """Ask every peer to copy this file (runs after the upload answers)."""
    for peer in PEERS:
        try:
            httpx.post(f"{peer}/replicate/{file_cid}", timeout=30)
        except httpx.HTTPError:
            pass  # peer is down, it will fetch blocks on demand later


@app.put("/files")
async def upload_file(file: UploadFile, background_tasks: BackgroundTasks):
    data = await file.read()
    file_cid = add_file(store, data, file.filename)
    background_tasks.add_task(notify_peers, file_cid)
    return {"cid": file_cid}


@app.get("/files/{file_cid}")
def download_file(file_cid: str):
    fetch_file(file_cid)
    filename, data = get_file(store, file_cid)
    return Response(content=data, media_type="application/octet-stream")


@app.get("/manifests/{file_cid}")
def get_manifest(file_cid: str):
    if not fetch_block(file_cid):
        raise HTTPException(status_code=404, detail="not found")
    return json.loads(store.get(file_cid))


@app.post("/replicate/{file_cid}")
def replicate(file_cid: str):
    fetch_file(file_cid)
    return {"replicated": file_cid}


@app.get("/blocks/{block_cid}")
def get_block(block_cid: str):
    if not store.has(block_cid):
        raise HTTPException(status_code=404, detail="not found")
    return Response(content=store.get(block_cid), media_type="application/octet-stream")


@app.post("/peers")
def add_peer(url: str):
    """A new node says hello. Remember it and tell it who we know."""
    if url != MY_URL and url not in PEERS:
        PEERS.append(url)
    return {"peers": PEERS}


@app.get("/peers")
def list_peers():
    return {"peers": PEERS}


# When the node starts, introduce ourselves in the background
# (in a thread, so the server can start answering at the same time).
if PEER and MY_URL:
    threading.Thread(target=join_network, daemon=True).start()
