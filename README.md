# mini-IPFS

A small version of IPFS written in Python.

You upload a file, the system cuts it into pieces (**chunks**), gives the
file a unique ID (**CID**) based on its content, and copies it to a second
node. If the first node goes down, you can still download the file from
the second one.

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
uploader-1  | INFO:     Uvicorn running on http://0.0.0.0:8000
```

Leave this terminal open.

## 3. Try it in the browser

Each service has its own documentation page (Swagger):

| Service  | Open in the browser          | What it does                         |
|----------|------------------------------|--------------------------------------|
| node 1   | http://localhost:8001/docs   | Stores files                         |
| node 2   | http://localhost:8002/docs   | Stores a copy of node 1's files      |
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

## 6. Stop the project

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
| `port is already allocated`               | Something else uses port 8001/8002/8010. Close it.        |
| `pytest: command not found`               | Activate the venv: `source .venv/bin/activate`            |
| `ModuleNotFoundError`                     | Run commands from the project folder, not a subfolder.    |
| The script stops after `node1 stopped`    | Wait a few seconds and run it again.                      |

## How it works (short)

1. The file is cut into **chunks** of 256 KB.
2. Each chunk gets a **CID**: the SHA-256 hash of its content.
3. A **manifest** (JSON) lists the chunks in order. The manifest's CID is
   the file's CID.
4. Chunks and manifests are saved in **Postgres** (one database per node).
5. After an upload, node 1 tells node 2 (`IPFS_PEER`), and node 2 copies
   the file.

If one byte changes, the CID changes. So the same CID always means the
same content.

## API

**ipfs-node** (ports 8001 and 8002):

| Method | Route              | What it does                          |
|--------|--------------------|---------------------------------------|
| PUT    | `/files`           | Upload a file, returns its CID        |
| GET    | `/files/{cid}`     | Download a file                       |
| GET    | `/manifests/{cid}` | Show the list of chunks (JSON)        |
| GET    | `/blocks/{cid}`    | Return one chunk (used by other nodes)|
| POST   | `/replicate/{cid}` | Copy a file from the other node       |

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