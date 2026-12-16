# mini-IPFS

A small version of IPFS written in Python.

You upload a file, the system cuts it into pieces (**chunks**), gives the
file a unique ID (**CID**) based on its content, and copies it to the
other nodes. If the first node goes down, you can still download the file
from another one. When a new node joins the network, the others find out
about it by themselves and start copying files to it too.

## What you need

- [Docker](https://docs.docker.com/get-docker/) with Docker Compose
- Python 3.13 (only to run the tests)

## 1. Download the project

```bash
git clone https://github.com/lalu1369/mini-ipfs.git
cd mini-ipfs
```

## 2. Start the project

```bash
docker compose up --build
```

The first time it takes a few minutes. When it is ready you will see
lines like:

```
node1-1     | INFO:     Uvicorn running on http://0.0.0.0:8000
node2-1     | INFO:     Uvicorn running on http://0.0.0.0:8000
node3-1     | INFO:     Uvicorn running on http://0.0.0.0:8000
uploader-1  | INFO:     Uvicorn running on http://0.0.0.0:8000
```

Leave this terminal open.

## 3. Try it in the browser

Each service has its own documentation page (Swagger):

| Service  | Open in the browser          | What it does                         |
|----------|------------------------------|--------------------------------------|
| node 1   | http://localhost:8001/docs   | Stores files                         |
| node 2   | http://localhost:8002/docs   | Stores a copy of node 1's files      |
| node 3   | http://localhost:8003/docs   | New node, found automatically        |
| uploader | http://localhost:8010/docs   | Creates an image and uploads it      |

**Quick test:**

1. Open http://localhost:8010/docs
2. Click **POST /generate** → **Try it out** → **Execute**
3. Copy the `cid` from the response
4. Open `http://localhost:8002/files/<cid>` (paste your CID)
5. The image is downloaded from **node 2** (the browser may save it without the .png name)

## 4. Run the unit tests

Open a **second terminal** in the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest
pytest
```

Expected result:

```
18 passed
```

The tests check: cutting files into chunks, calculating CIDs, building
the manifest, rebuilding the file and the API. They don't need Docker.

## 5. Run the replication test

This test checks the most important thing: **the file survives if
node 1 goes down.**

With the virtual environment active (step 4):

```bash
python scripts/integration_test.py
```

It does three things by itself:

```
1. uploaded to node1, CID = ...
2. node1 stopped
3. downloaded from node2: content matches ✅
```

If you see ✅, replication works.

## 6. A new node joins the network

node 3 only knows node 1 (`IPFS_PEER: http://node1:8000`). It finds
node 2 by itself, and the others start sending it copies.

Start everything except node 3:

```bash
docker compose down
docker compose up -d --build db1 db2 node1 node2 uploader
sleep 10
curl localhost:8001/peers
```

```
{"peers":["http://node2:8000"]}
```

Now the new node arrives:

```bash
docker compose up -d --build node3
sleep 5
curl localhost:8001/peers
curl localhost:8002/peers
curl localhost:8003/peers
```

```
{"peers":["http://node2:8000","http://node3:8000"]}
{"peers":["http://node1:8000","http://node3:8000"]}
{"peers":["http://node1:8000","http://node2:8000"]}
```

node 2 knows node 3, but nobody wrote that in its settings.

Now upload an image, stop node 1 and node 2, and download it from node 3:

```bash
curl -X POST localhost:8010/generate          # copy the cid
docker compose stop node1 node2
curl -o test.png localhost:8003/files/<cid>
file test.png                                 # PNG image data
docker compose start node1 node2
```

## 7. Stop the project

```bash
docker compose down
```

Your files are kept. To delete everything, including stored files:

```bash
docker compose down -v
```

## Common problems

| Problem                                   | Solution                                                  |
|-------------------------------------------|-----------------------------------------------------------|
| `port is already allocated`               | Something else uses port 8001/8002/8003/8010. Close it.   |
| `GET /peers` returns `404 Not Found`      | Old image. Start it with `--build`.                       |
| `pytest: command not found`               | Activate the venv: `source .venv/bin/activate`            |
| `ModuleNotFoundError`                     | Run commands from the project folder, not a subfolder.    |
| The script stops after `node1 stopped`    | Wait a few seconds and run it again.                      |

## How it works (short)

1. The file is cut into **chunks** of 256 KB.
2. Each chunk gets a **CID**: the SHA-256 hash of its content.
3. A **manifest** (JSON) lists the chunks in order. The manifest's CID is
   the file's CID.
4. Chunks and manifests are saved in **Postgres** (one database per node).
5. After an upload, the node tells every node it knows (`PEERS`), and
   they copy the file.
6. **Finding new nodes:** each node knows its own address (`NODE_URL`)
   and one other node (`IPFS_PEER`). When it starts, it says hello to
   that node (`POST /peers`), gets back the list of nodes it knows, and
   says hello to each of them too. Now everybody knows the new node.

If one byte changes, the CID changes. So the same CID always means the
same content.

## API

**ipfs-node** (ports 8001, 8002 and 8003):

| Method | Route              | What it does                          |
|--------|--------------------|---------------------------------------|
| PUT    | `/files`           | Upload a file, returns its CID        |
| GET    | `/files/{cid}`     | Download a file                       |
| GET    | `/manifests/{cid}` | Show the list of chunks (JSON)        |
| GET    | `/blocks/{cid}`    | Return one chunk (used by other nodes)|
| POST   | `/replicate/{cid}` | Copy a file from the other nodes      |
| POST   | `/peers?url=...`   | A new node says hello                 |
| GET    | `/peers`           | Show the nodes this node knows        |

**uploader** (port 8010):

| Method | Route       | What it does                              |
|--------|-------------|-------------------------------------------|
| POST   | `/generate` | Creates a random PNG and uploads it       |

## Project structure

```
ipfs_node/app/        the node
  core.py             chunks, CID, manifest
  store.py            saving blocks (files or Postgres)
  files.py            upload and rebuild files
  main.py             the API
uploader/app/main.py  the image generator
scripts/              replication test
tests/                unit tests
docker-compose.yml    starts everything
```