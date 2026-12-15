"""Upload a file to node1, stop node1, then download it from node2."""
import os
import subprocess
import time

import httpx

subprocess.run(["docker", "compose", "up", "-d", "--build"], check=True)
time.sleep(10)  # wait for the nodes to start

original = os.urandom(1024 * 1024)  # random 1 MB file -> 4 chunks
r = httpx.put("http://localhost:8001/files", files={"file": ("test.bin", original)})
file_cid = r.json()["cid"]
print("1. uploaded to node1, CID =", file_cid)

time.sleep(3)  # give node2 time to copy the file
subprocess.run(["docker", "compose", "stop", "node1"], check=True)
print("2. node1 stopped")

r = httpx.get(f"http://localhost:8002/files/{file_cid}", timeout=10)
if r.content == original:
    print("3.downloaded from node2: content matches")
else:
    print("3.ERROR: content differs")

subprocess.run(["docker", "compose", "start", "node1"], check=True)