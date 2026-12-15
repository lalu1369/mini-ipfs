import io
import os
import random

import httpx
from fastapi import FastAPI
from PIL import Image, ImageDraw

NODE_URL = os.getenv("IPFS_NODE", "http://localhost:8000")
app = FastAPI(title="uploader")


def generate_image() -> bytes:
    color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
    img = Image.new("RGB", (256, 256), color)
    draw = ImageDraw.Draw(img)
    for _ in range(3):  # draw 3 white circles at random positions
        x = random.randint(0, 256)
        y = random.randint(0, 256)
        draw.ellipse([x - 30, y - 30, x + 30, y + 30], outline="white", width=3)
    buffer = io.BytesIO()  # a "file" that lives in memory
    img.save(buffer, format="PNG")
    return buffer.getvalue()


@app.post("/generate")
def generate():
    data = generate_image()
    r = httpx.put(f"{NODE_URL}/files", files={"file": ("image.png", data)})
    return r.json()