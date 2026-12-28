# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Example "ws_chat" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A chat room over WebSockets: the handshake, a login check before the door opens, messages both ways, and close codes.
# pip install "fastapi[standard]" httpx websockets
import asyncio
import json
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx
import websockets

PORT = int(os.environ.get("APP_PORT", "8000"))
MAIN = '''
from typing import Annotated

from fastapi import FastAPI, Header, Query, WebSocket, WebSocketDisconnect, WebSocketException, status
from pydantic import BaseModel, Field, ValidationError

app = FastAPI()
TICKETS = {"t-ann": "ann", "t-bob": "bob"}                 # short lived tickets, handed out by a normal endpoint
OUR_SITE = "https://shop.example"
room: dict[str, WebSocket] = {}


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=200)


async def tell_all(data):
    for ws in list(room.values()):
        await ws.send_json(data)


@app.websocket("/ws/support")
async def support(ws: WebSocket, ticket: Annotated[str, Query()] = "", origin: Annotated[str | None, Header()] = None):
    name = TICKETS.get(ticket)
    if name is None or origin != OUR_SITE:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION)      # before accept: the handshake gets a 403
    await ws.accept()
    room[name] = ws
    await tell_all({"info": f"{name} is here"})
    try:
        while True:
            try:
                msg = Message.model_validate_json(await ws.receive_text())
            except ValidationError as error:
                await ws.send_json({"error": error.errors()[0]["msg"]})
                continue
            await tell_all({"from": name, "text": msg.text})
    except WebSocketDisconnect as gone:                                # raised by receive_text
        print(f"{name} left with code {gone.code}", flush=True)
    finally:
        del room[name]
        await tell_all({"info": f"{name} is gone"})
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log"],
                          cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
for _ in range(100):
    try:
        httpx.get(f"http://127.0.0.1:{PORT}/openapi.json")
        break
    except httpx.ConnectError:
        time.sleep(0.1)


def door(ticket, origin="https://shop.example"):
    return websockets.connect(f"ws://127.0.0.1:{PORT}/ws/support?ticket={ticket}", origin=origin)


async def main():
    for label, ticket, origin in [("wrong ticket", "t-eve", "https://shop.example"), ("page of another site", "t-ann", "https://evil.example")]:
        try:
            async with door(ticket, origin):
                print("this line is never reached")
        except websockets.InvalidStatus as error:
            print(f"{label}: the handshake was answered with {error.response.status_code}")

    async with door("t-ann") as ann:
        print("ann: status", ann.response.status_code, ann.response.reason_phrase, " upgrade =", ann.response.headers["Upgrade"])
        print("ann reads:", json.loads(await ann.recv()))
        async with door("t-bob") as bob:
            print("ann reads:", json.loads(await ann.recv()))
            await bob.recv()
            await ann.send(json.dumps({"text": "Where is my parcel?"}))
            print("bob reads:", json.loads(await bob.recv()))
            await ann.recv()
            await bob.send(json.dumps({"text": ""}))
            print("bob reads:", json.loads(await bob.recv()))
            await bob.send(json.dumps({"text": "In your city, it comes today."}))
            print("ann reads:", json.loads(await ann.recv()))
        print("ann reads:", json.loads(await ann.recv()))


asyncio.run(main())
time.sleep(0.3)
server.send_signal(signal.SIGTERM)
print("server log:")
for line in server.communicate(timeout=10)[0].splitlines():
    print("  ", line)
