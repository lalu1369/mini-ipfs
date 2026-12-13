FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ipfs_node ipfs_node

ENV DATA_DIR=/data
EXPOSE 8000
CMD ["uvicorn", "ipfs_node.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
