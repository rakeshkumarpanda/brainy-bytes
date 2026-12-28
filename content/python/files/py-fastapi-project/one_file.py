# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "one_file" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The one file API that works today and hurts later: settings read at import, three error shapes, nothing to swap.
# pip install "fastapi[standard]" httpx
import asyncio
import os

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

os.environ["MAX_COPIES"] = "5"
MAX_COPIES = int(os.environ.get("MAX_COPIES", "5"))           # read once, when Python imports this file
STOCK = {1: 3}
app = FastAPI()


@app.post("/orders")
def order(book_id: int, copies: int):
    if copies > MAX_COPIES:
        return {"error": f"at most {MAX_COPIES} copies"}       # shape 1, and the status is still 200
    if book_id not in STOCK:
        raise HTTPException(404, "no such book")               # shape 2
    if STOCK[book_id] < copies:
        return JSONResponse({"message": "sold out", "code": 17}, 409)   # shape 3
    STOCK[book_id] -= copies
    return {"left": STOCK[book_id]}


async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        for note, params in [("fine", {"book_id": 1, "copies": 2}), ("too many", {"book_id": 1, "copies": 9}),
                             ("unknown book", {"book_id": 8, "copies": 1}), ("sold out", {"book_id": 1, "copies": 2}),
                             ("not a number", {"book_id": 1, "copies": "two"})]:
            r = await client.post("/orders", params=params)
            print(f"{note:13} {r.status_code} keys: {sorted(r.json())}")
        os.environ["MAX_COPIES"] = "50"                        # a test wants another limit
        r = await client.post("/orders", params={"book_id": 1, "copies": 9})
        print("limit changed to 50, the app still says:", r.json())


asyncio.run(main())
