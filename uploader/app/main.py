import io
import os
import random

import httpx
from fastapi import FastAPI, HTTPException
from PIL import Image, ImageDraw

NODE_URL = os.getenv("IPFS_NODE", "http://localhost:8000")
app = FastAPI(title="uploader")


def generate_image(size: int = 256) -> bytes:
    start = [random.randint(0, 255) for _ in range(3)]
    end = [random.randint(0, 255) for _ in range(3)]
    img = Image.new("RGB", (size, size))
    draw = ImageDraw.Draw(img)
    for y in range(size):  # vertical gradient
        t = y / size
        color = tuple(int(s + (e - s) * t) for s, e in zip(start, end))
        draw.line([(0, y), (size, y)], fill=color)
    for _ in range(5):  # random circles
        x, y, r = random.randint(0, size), random.randint(0, size), random.randint(10, 50)
        draw.ellipse([x - r, y - r, x + r, y + r], outline="white", width=3)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@app.post("/generate")
def generate():
    data = generate_image()
    try:
        r = httpx.put(f"{NODE_URL}/files", files={"file": ("image.png", data)}, timeout=10)
        r.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="ipfs-node unavailable")
    return {"cid": r.json()["cid"], "size": len(data)}