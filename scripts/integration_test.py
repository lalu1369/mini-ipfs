"""Replication scenario: upload to node1, stop node1, download from node2."""
import os
import subprocess
import sys
import time

import httpx

NODE1 = "http://localhost:8001"
NODE2 = "http://localhost:8002"


def compose(*args: str) -> None:
    subprocess.run(["docker", "compose", *args], check=True)


def wait_until_up(url: str, attempts: int = 30) -> None:
    for _ in range(attempts):
        try:
            httpx.get(f"{url}/docs", timeout=2)
            return
        except httpx.HTTPError:
            time.sleep(1)
    sys.exit(f"{url} did not start")


def main() -> None:
    compose("up", "-d", "--build")
    wait_until_up(NODE1)
    wait_until_up(NODE2)

    original = os.urandom(1024 * 1024)  # 1 MB random file -> 4 chunks
    r = httpx.put(f"{NODE1}/files", files={"file": ("test.bin", original)})
    file_cid = r.json()["cid"]
    print(f"1. uploaded to node1, CID = {file_cid}")

    time.sleep(3)  # give node2 time to replicate
    compose("stop", "node1")
    print("2. node1 stopped")

    try:
        r = httpx.get(f"{NODE2}/files/{file_cid}", timeout=10)
        assert r.status_code == 200, f"status {r.status_code}"
        assert r.content == original, "content differs"
        print("3. downloaded from node2: content matches ✅")
    finally:
        compose("start", "node1")


if __name__ == "__main__":
    main()