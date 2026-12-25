# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Program "ws.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A WebSocket by hand: the handshake, one frame in each direction, a ping and a polite goodbye.
import asyncio
import base64
import hashlib
import os
import secrets
import struct

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"                 # a constant from RFC 6455
TEXT, CLOSE, PING, PONG = 1, 8, 9, 10


def accept(key):
    return base64.b64encode(hashlib.sha1((key + MAGIC).encode()).digest()).decode()


def frame(kind, data, mask=None):
    size = len(data)
    first = bytes([0x80 | kind])                               # 0x80: this frame is the whole message
    bit = 0x80 if mask else 0
    if size < 126:
        head = first + bytes([bit | size])
    elif size < 65536:
        head = first + bytes([bit | 126]) + struct.pack(">H", size)
    else:
        head = first + bytes([bit | 127]) + struct.pack(">Q", size)
    if mask:
        data = mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    return head + data


async def read_frame(r):
    a, b = await r.readexactly(2)
    size = b & 127
    if size == 126:
        size, = struct.unpack(">H", await r.readexactly(2))
    elif size == 127:
        size, = struct.unpack(">Q", await r.readexactly(8))
    mask = await r.readexactly(4) if b & 0x80 else bytes(4)
    data = await r.readexactly(size)
    return a & 15, bytes(x ^ mask[i % 4] for i, x in enumerate(data)), bool(b & 0x80)


async def server(r, w):
    lines = (await r.readuntil(b"\r\n\r\n")).decode().split("\r\n")
    headers = dict(l.split(": ", 1) for l in lines[1:] if l)
    if headers.get("Origin") != "https://shop.example":        # a browser says which page wants to connect
        w.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
        return w.close()
    w.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
             f"Sec-WebSocket-Accept: {accept(headers['Sec-WebSocket-Key'])}\r\n\r\n").encode())
    while True:
        kind, data, masked = await read_frame(r)
        if kind == TEXT:
            print(f"server got {data.decode()!r}, masked: {masked}")
            w.write(frame(TEXT, f"You said {data.decode()}".encode()))
            w.write(frame(PING, b"42"))                        # nobody asked, the server just speaks
        elif kind == PONG:
            print("server got a pong with", data)
        elif kind == CLOSE:
            w.write(frame(CLOSE, data))
            return w.close()


async def hello(origin):
    r, w = await asyncio.open_connection("127.0.0.1", PORT)
    key = "dGhlIHNhbXBsZSBub25jZQ=="                           # random in real life, here the example of the RFC
    w.write((f"GET /chat HTTP/1.1\r\nHost: shop.example\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
             f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nOrigin: {origin}\r\n\r\n").encode())
    answer = (await r.readuntil(b"\r\n\r\n")).decode()
    print(answer.split("\r\n")[0], "|", *[l for l in answer.split("\r\n") if "Accept" in l])
    return r, w, answer


async def main():
    s = await asyncio.start_server(server, "127.0.0.1", PORT)
    _, w, _ = await hello("https://evil.example")
    w.close()
    r, w, _ = await hello("https://shop.example")
    raw = frame(TEXT, b"Hi", mask=bytes([0x37, 0xFA, 0x21, 0x3D]))
    print("client sends the bytes", raw.hex(" "))
    w.write(raw)
    print("client gets", (await read_frame(r))[:2])
    kind, data, _ = await read_frame(r)
    print("client gets a ping with", data)
    w.write(frame(PONG, data, mask=secrets.token_bytes(4)))
    w.write(frame(CLOSE, struct.pack(">H", 1000), mask=secrets.token_bytes(4)))
    kind, data, _ = await read_frame(r)
    print("client gets a close with code", *struct.unpack(">H", data))
    print("overhead of a frame with 100 bytes from the server:", len(frame(TEXT, b"x" * 100)) - 100, "bytes")
    s.close()


asyncio.run(main())
