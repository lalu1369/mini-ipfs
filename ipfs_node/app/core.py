def chunks(data, size: int):
    if size <= 0:
         raise ValueError("size should be > 0 ")
    for i in range(0, len(data), size):
        yield data[i:i + size]

