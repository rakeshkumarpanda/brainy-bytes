# Backend engineering 6.2: realtime. Checked against RFC 6455 (WebSocket: handshake, GUID, example key, masking, payload
# length, opcodes, control frames of at most 125 bytes, ping and pong, Origin), the HTML standard and MDN on server-sent
# events (id, Last-Event-ID, 204, comment line about every 15 seconds, six connections without HTTP/2, 100 streams), "Real-time
# Messaging" by Slack (11 April 2023), "Slack's Incident on 2-22-22" (22 February 2022), the Discord gateway documentation
# (heartbeat with jitter, resume, sequence numbers, missed events are replayed), "Maxjourney" by Discord (25 October 2023:
# passive sessions, relays of up to 15,000 sessions, quadratic fan-out), "Instant Messaging at LinkedIn" (server-sent events,
# about 100K connections for each machine, 20 KB for each TLS connection) and "Now You See Me, Now You Don't" by LinkedIn
# (presence with heartbeats every d seconds). The programs ran on redis-server 7.0.15. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-realtime')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


POLL = r'''
# Three pieces of news in three seconds. A client that asks every half second against one whose question stays open.
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
news, arrived, requests = [], threading.Condition(), 0


class Api(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_GET(self):                                          # /news?after=2&wait=10
        global requests
        q = parse_qs(urlparse(self.path).query)
        after, wait = int(q["after"][0]), float(q["wait"][0])
        with arrived:
            requests += 1
            arrived.wait_for(lambda: len(news) > after, timeout=wait)      # wait=0 answers at once
            body = json.dumps(news[after:]).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def writer():                                                  # something happens after 0.7, 1.3 and 2.8 seconds
    for pause, text in ((0.7, "goal"), (0.6, "goal"), (1.5, "end")):
        time.sleep(pause)
        with arrived:
            news.append({"text": text, "at": time.monotonic()})
            arrived.notify_all()                               # wake every open question


def reader(pause, wait):
    global requests
    news.clear()
    requests, seen, delays = 0, 0, []
    threading.Thread(target=writer).start()
    while seen < 3:
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30)
        c.request("GET", f"/news?after={seen}&wait={wait}")
        new = json.loads(c.getresponse().read())
        delays += [time.monotonic() - n["at"] for n in new]
        seen += len(new)
        time.sleep(pause)
    return requests, [round(d, 1) + 0.0 for d in delays]


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()
for name, pause, wait in (("ask every 0.5 s", 0.5, 0), ("ask every 0.1 s", 0.1, 0), ("long polling", 0, 10)):
    count, delays = reader(pause, wait)
    print(f"{name:16s} about {count:2d} requests, the news arrived {delays} s late")
server.shutdown()
'''

SSE = r'''
# Server-sent events over one open HTTP answer. The line breaks once, and the client goes on where it stopped.
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
log = [f"order 12 is {s}" for s in ("paid", "packed", "on the way", "at the door", "delivered")]


class Api(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        start = int(self.headers.get("Last-Event-ID", 0))      # 0 for somebody new
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.close_connection = True
        try:
            self.wfile.write(b"retry: 2000\n\n")                # try again after 2 seconds
            for number in range(start + 1, len(log) + 1):
                time.sleep(0.05)                               # in real life: wait until something happens
                self.wfile.write(f"id: {number}\ndata: {log[number - 1]}\n\n".encode())
            self.wfile.write(b": nothing new, but the line is alive\n\n")
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


def listen(last, stop_after=None):
    s = socket.create_connection(("127.0.0.1", PORT), timeout=5)
    head = f"GET /orders/12/events HTTP/1.1\r\nHost: shop.example\r\nAccept: text/event-stream\r\n"
    s.sendall((head + (f"Last-Event-ID: {last}\r\n" if last else "") + "\r\n").encode())
    lines = s.makefile("r", encoding="utf-8")
    while lines.readline().strip():                            # skip the headers
        pass
    event, got = {}, 0
    for line in lines:
        line = line.rstrip("\n")
        if line.startswith(":"):
            print("   a comment:", line[1:].strip())
        elif line:
            field, _, value = line.partition(": ")
            event[field] = value
        elif "data" in event:                                  # an empty line ends the event
            last = event["id"]
            print(f"   event {last}: {event['data']}")
            event, got = {}, got + 1
            if got == stop_after:
                print("   the tunnel begins, the line is dead")
                break
    s.close()
    return last


server = ThreadingHTTPServer(("127.0.0.1", PORT), Api)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("first connection")
last = listen(None, stop_after=2)
print(f"second connection, with Last-Event-ID: {last}")
last = listen(last)
print("last event seen:", last)
server.shutdown()
'''

WS = r'''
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
'''

GATE = r'''
# Two gateways, four people, one Redis between them. A message must find people who are connected somewhere else.
import asyncio
import json
import os

import redis.asyncio as redis

URL = os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0")


class Person:
    """Stands for one open WebSocket. inbox is what the gateway still has to send on this line."""
    def __init__(self, name, room, slow=False):
        self.name, self.room, self.slow = name, room, slow
        self.inbox, self.got, self.open = asyncio.Queue(maxsize=3), [], True


class Gateway:
    def __init__(self, name):
        self.name, self.rooms, self.r = name, {}, redis.from_url(URL, decode_responses=True)
        self.bus, self.heard = self.r.pubsub(), 0

    async def join(self, person):
        if person.room not in self.rooms:                      # the first one of this room on this gateway
            self.rooms[person.room] = []
            await self.bus.subscribe("room:" + person.room)
        self.rooms[person.room].append(person)

    async def say(self, who, text):                            # any gateway can accept a message
        return await self.r.publish("room:" + who.room, json.dumps({"from": who.name, "text": text}))

    async def listen(self):
        async for event in self.bus.listen():
            if event["type"] != "message":
                continue
            self.heard += 1
            for person in self.rooms[event["channel"].split(":")[1]]:
                try:
                    person.inbox.put_nowait(event["data"])
                except asyncio.QueueFull:                      # this line cannot keep up
                    person.open = False
            await asyncio.sleep(0)

    async def deliver(self, person):
        while True:
            person.got.append(json.loads(await person.inbox.get())["text"])
            await asyncio.sleep(60 if person.slow else 0)


async def main():
    one, two = Gateway("gateway 1"), Gateway("gateway 2")
    asha, ben = Person("Asha", "tea"), Person("Ben", "tea")
    carl, dev = Person("Carl", "tea", slow=True), Person("Dev", "chess")
    for gate, person in ((one, asha), (two, ben), (two, carl), (one, dev)):
        await gate.join(person)
    jobs = [asyncio.create_task(j) for j in (one.listen(), two.listen(), one.deliver(asha), two.deliver(ben), two.deliver(carl), one.deliver(dev))]
    await asyncio.sleep(0.2)
    print("Asha says hello in room tea, gateways that listen there:", await one.say(asha, "hello"))
    print("Dev says check in room chess, gateways that listen there:", await one.say(dev, "check"))
    await asyncio.sleep(0.2)
    print("gateway 1 heard", one.heard, "messages, gateway 2 heard", two.heard)
    for i in range(1, 6):
        await one.say(asha, f"message {i}")
        await asyncio.sleep(0.02)
    await asyncio.sleep(0.2)
    for p in (asha, ben, carl, dev):
        print(f"{p.name:5s} {'open  ' if p.open else 'CLOSED'} got {p.got}")
    for j in jobs:
        j.cancel()
    await one.r.aclose()
    await two.r.aclose()


asyncio.run(main())
'''

PRES = r'''
# Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
BEAT, GRACE = 10, 25                                           # a device may miss one beat and still counts as here

SWEEP = r.register_script("""
-- remove devices that were silent too long, and tell which people have no device left
local gone, dead = {}, redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
for _, device in ipairs(dead) do
  redis.call('ZREM', KEYS[1], device)
  local person = string.match(device, '^[^/]+')
  if redis.call('HINCRBY', KEYS[2], person, -1) == 0 then
    redis.call('HDEL', KEYS[2], person)
    gone[#gone + 1] = person
  end
end
return gone
""")


def beat(device, now):
    if r.zadd("seen", {device: now}):                          # 1 when the device is new
        person = device.split("/")[0]
        if r.hincrby("devices", person, 1) == 1:
            print(f"{now:4d} s  {person} comes online with {device}")


def sweep(now):
    for person in SWEEP(keys=["seen", "devices"], args=[now - GRACE]):
        print(f"{now:4d} s  {person} goes offline")


silent = {"ben/phone": range(20, 35), "asha/phone": range(30, 999), "asha/laptop": range(60, 999)}
for now in range(0, 121):                                      # we play two minutes, second by second
    if now % BEAT == 0:
        for device in ("asha/phone", "asha/laptop", "ben/phone"):
            if now not in silent[device]:
                beat(device, now)
    if now % 5 == 0:
        sweep(now)
    if now == 34:
        print("  34 s  Ben is in a tunnel, last sign", int(r.zscore("seen", "ben/phone")), "s, still shown as online")
print("online at the end:", r.hkeys("devices"))
'''

RESUME = r'''
# Numbers and a short memory: a client that was away for a moment gets exactly what it missed.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
KEEP = 5                                                       # the memory for each user: the last 5 events

ADD = r.register_script("""
local n = redis.call('INCR', KEYS[1])                          -- the next number of this user
redis.call('XADD', KEYS[2], 'MAXLEN', ARGV[2], n .. '-0', 'text', ARGV[1])
return n
""")


def push(user, text):
    return ADD(keys=[f"seq:{user}", f"events:{user}"], args=[text, KEEP])


def resume(user, last):
    newest = int(r.get(f"seq:{user}") or 0)
    if last > newest:
        return "unknown number, load everything", []
    oldest = r.xrange(f"events:{user}", count=1)
    if last < newest and int(oldest[0][0].split("-")[0]) > last + 1:
        return "too long away, load everything", []
    missed = r.xrange(f"events:{user}", min=f"({last}-0")      # everything after the last number
    return "resumed", [(int(i.split("-")[0]), e["text"]) for i, e in missed]


for text in ("hello", "are you there", "see you at 8"):
    push("asha", text)
print("Asha has seen up to number 3, then her line breaks")
for text in ("bring tea", "and cups"):
    push("asha", text)
print("back after a short tunnel:", *resume("asha", 3))
print("nothing was missed:       ", *resume("asha", 5))
for i in range(6, 13):
    push("asha", f"message {i}")
print("back after a long flight: ", *resume("asha", 5))
print("events in memory:", [i.split("-")[0] for i, _ in r.xrange("events:asha")])
print("a number from nowhere:    ", *resume("asha", 99))
'''

K.code('storm', r'''
# A gateway with 60,000 open lines stops. How many clients knock in each second?
import random
from collections import Counter

random.seed(7)
clients = 60_000

def worst_second(spread):                     # each client waits a random time before it comes back
    seconds = Counter(int(random.random() * spread) for _ in range(clients))
    return max(seconds.values())

print("all at once:      ", f"{clients:,}", "in the first second")
for spread in (5, 30, 120):
    print(f"spread over {spread:3d} s:", f"{worst_second(spread):6,}", "in the worst second, on average", f"{clients // spread:,}")

logins = 2_000                                # what the login service can take in a second
print("time the login service needs in any case:", clients // logins, "s")
''', long=True)

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('asking', 'Asking again and again, or letting the question wait', f'''
<h3>The child in the back of the car</h3>
<p>A family drives to the sea, and the child in the back asks every five minutes whether they are there yet. The answer is no, no, no, and in the end yes, but the yes comes up to five minutes after the car has stopped. If the child asks every ten seconds, it learns the news quickly, and the parents go mad. There is a third way. The child asks once, and the mother says: I will answer you as soon as we are there. The question stays open in the air, nobody has to repeat it, and the answer comes at the right moment.</p>
<p>In a system the child is a client, for example the app that shows where your parcel is, and the mother is the server. In the web of the last chapters only the client can begin a conversation. The server cannot call a phone, since the phone has no fixed address and usually sits behind a router that lets nothing in. So the news has to travel as the answer to a question that the client has asked before. The comparison stops at the number of children. A mother has one or two, while a server may have a million of them, and holding a million open questions is an engineering problem of its own. We come to it in the lesson on gateways.</p>
<h3>Short polling, and what it costs</h3>
<p>Asking in a fixed rhythm is called <b>polling</b>, and if the server answers at once in any case, it is short polling. Two numbers describe it. The first is the delay. If the app asks every 10 seconds, news waits between 0 and 10 seconds, so 5 seconds on average. The second is the load. One client that asks every 10 seconds sends 8,640 requests a day. With 100,000 open apps, this makes 10,000 requests in every second, day and night, whether anything happens or not.</p>
<p>And most of the time nothing happens. A parcel changes its state perhaps six times on the whole way. So of 8,640 questions a day at most a few find news, and all others wake up the load balancer, a server and maybe the database, only to hear no. If you want the news faster, you ask more often, and the waste grows by the same factor. The two numbers hang together like the two ends of a seesaw.</p>
<h3>The question that stays open</h3>
<p><b>Long polling</b> cuts this connection. The client sends the same request, but adds how long it is willing to wait, and which piece of news it has seen last. If the server has something newer, it answers at once. If not, it does not answer. It puts the request aside and wakes it up when something happens. After the answer the client asks again right away, with the new number. And if nothing happens for, say, 30 seconds, the server sends an empty answer, so that no machine in between thinks that the line is dead.</p>
<p>In the player you can type the seconds in which something happens. Look first at how the red questions pile up with short polling, and how far each piece of news has to slide to the right before the phone gets it. Then choose long polling.</p>
{viz('sdrpoll')}
<p>With a pause of 4 seconds the phone asked five times, and the news from second 11 and second 12 came with the question in second 12, so one was a second late. With a pause of 1 second nothing is late, but 17 questions were needed for three pieces of news. With long polling the blue bar shows the question that waits. It ends at the moment in which something happens, and a new bar begins there. Four questions were enough, and the fourth is still waiting. The last choice, the stream, is the topic of the next lesson.</p>
<h3>By hand: what the seesaw weighs</h3>
{steps('100,000 apps, six pieces of news a day for each', [
    'Short polling every 10 seconds: 86,400 ÷ 10 = 8,640 requests for each app and day.',
    'For all apps: 8,640 × 100,000 ÷ 86,400 = 10,000 requests in each second.',
    'Long polling with at most 30 seconds of waiting: 86,400 ÷ 30 = 2,880 requests for each app, plus 6 for the news.',
    'For all apps: about 2,886 × 100,000 ÷ 86,400 = 3,340 requests in each second, and no news is late.',
    'The price is on the other side: at each moment 100,000 requests are open, while short polling at 20 ms a request has only 10,000 × 0.02 = 200 open.'])}
<p>So long polling does not make the work disappear. It turns many short requests into few long ones. A server that needs a whole thread with a megabyte of memory for each open request would now need 100,000 threads. A server with an event loop, which keeps only a small note for each waiting request, does not care much. This is why these techniques became common together with event driven servers.</p>
<h3>Real servers, real seconds</h3>
<p>The program starts a server and lets three things happen after 0.7, 1.3 and 2.8 seconds. Then three readers try to learn about them, one after another. The first two ask in a rhythm. The third uses the same address with <code>wait=10</code>. We count the requests, and we measure how late each piece of news arrived.</p>
{real('poll', POLL, at(POLL, ('arrived.wait_for', 'The heart of long polling. The request sleeps here until there is something newer or the time is over. With wait=0 it does not sleep at all.'), ('arrived.notify_all', 'Whoever adds news wakes all waiting requests.'), ('after={seen}', 'The client says what it knows already, so nothing is lost between two requests.')), needs=('http',), why='It starts a web server.')}
<p>Asking every half second needed about 7 requests, and the news came 0.2 to 0.3 seconds late. Asking every tenth of a second brought the delay down to nothing you can see here, but it took about 29 requests. Long polling needed 3 requests, one for each piece of news, and was just as quick. On your machine the counts may differ by one. If you make the pauses in <code>writer</code> ten times longer, the first two numbers grow about ten times, while the third stays 3 as long as nobody has to wait longer than 10 seconds.</p>
<h3>Under the surface: the gap between two questions</h3>
<p>There is a moment in which no question is open, namely after an answer has left the server and before the next request has arrived. Something may happen right then. If the server only wakes those who are waiting at that moment, this piece of news is lost. That is why the client sends <code>after</code>, the number of the last piece it has seen, and why the server looks at the list first and only then goes to sleep. The two steps, look and then sleep, must happen under one lock, or the news slips in between them. The condition variable in the program does exactly that.</p>
<p>A second detail concerns several servers. The waiting request sits on server 3, and the change is written by server 7. Server 3 has to learn about it, so it needs a channel between the servers. The same question returns with streams and sockets, and the lesson on gateways answers it once for all three.</p>
<h3>When which one is right</h3>
<p>Short polling has a bad name, and it does not always deserve it. If the news may be a minute late, if few clients ask, or if the answer comes from a cache with an ETag, polling is the simplest thing that can work. It needs no open lines, it survives every restart, and everybody can debug it. A status page or a report that takes some minutes are good examples. Long polling suits rare news that must arrive quickly, and it passes through every old proxy, because it is an ordinary request. It becomes poor when news comes several times a second, since then each piece costs a full request with its headers again.</p>
<p>In operation, watch out for timeouts that do not fit together. If a load balancer cuts each request after 60 seconds and your server wants to wait 90, every quiet minute ends in an error. You see this as a regular pattern of errors with the status 504, always at the same age. The server must give up first, then the proxy, and the client last.</p>
<p>Many people say that long polling is an old trick that nobody uses any more. Yet a queue that lets its consumer wait up to some seconds for a message does the same, and so do clients that watch a configuration store. The question that waits is not a trick but a small and sturdy idea: ask once, say what you know, and be patient.</p>
''', kw=['polling', 'short polling', 'long polling', 'timeout', 'event loop', 'delay', 'condition variable', 'realtime'])

K.lesson('sse', 'One answer that never ends: server-sent events', f'''
<h3>The match on the radio</h3>
<p>You want to follow a football match. You could call a friend in the stadium every minute, or you could switch on the radio. You switch it on once, and from then on the reporter speaks whenever something happens. You cannot answer him, and for following a match you do not need to. If you drive through a tunnel, the sound is gone for a moment, and after it you have missed a part. A kind station would let you say: the last thing I heard was the goal in minute 31, please continue from there.</p>
<p><b>Server-sent events</b>, short SSE, are this kind station. The client sends one normal GET request. The server begins its answer and simply does not finish it. Each time something happens, it writes a few more lines into the same answer. The speaker is the server, the radio is the page in the browser, and the minute of the last goal is a number that the browser remembers for you. The picture is wrong in one point. A radio station sends the same waves to everybody, whether one or a million listen, while your server has to write each event once for every open line.</p>
<h3>Why a new kind of answer was needed</h3>
<p>Take a page that shows the price of a share, which changes twice a second. With long polling each change ends a request, and the browser starts a new one. The price itself is 20 bytes, while the headers of question and answer are easily 1,000 bytes. So 98 percent of the traffic says nothing, and the server spends its time on reading headers. The line is there all the time anyway. It would be enough to keep on writing.</p>
<p>An HTTP answer does not need to say in the beginning how long it will be. It may come in pieces, and the client can use each piece as soon as it arrives. SSE only adds a small agreement on how the pieces are written, so that both sides know where one event ends and the next begins.</p>
<h3>The format fits on a napkin</h3>
<p>The answer has the media type <code>text/event-stream</code>. An event is a group of lines, and an empty line ends it. The line <code>data:</code> carries the content, mostly JSON. The line <code>id:</code> gives the event a number. The line <code>event:</code> can give it a kind, so that a page can treat a price and a message differently. A line <code>retry:</code> tells the browser how many milliseconds to wait before it connects again. A line that begins with a colon is a comment, which everybody ignores.</p>
{cfg('What travels over the line', """
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-store

retry: 2000

id: 41
event: order
data: {"order": 12, "state": "packed"}

: nothing new, but the line is alive

id: 42
event: order
data: {"order": 12, "state": "on the way"}
""", {2: 'This media type tells the browser to read the answer as a stream of events.', 3: 'No cache may keep it.', 5: 'After a broken line, wait two seconds before connecting again.', 7: 'The browser remembers this number and sends it when it comes back.', 9: 'One line of data. The empty line after it completes the event.', 11: 'A comment. It keeps proxies from closing a quiet line.'}, lang='http')}
<p>In the browser the other side is three lines long. <code>const stream = new EventSource("/orders/12/events")</code> opens the line, <code>stream.addEventListener("order", show)</code> says what to do with an event, and <code>stream.close()</code> ends it. Everything else is built in, above all the most important part, which is coming back.</p>
<h3>Coming back at the right place</h3>
<p>Lines break. The phone changes from the house network to the mobile one, or you deliver a new version of the server. The browser notices the end, waits for a short time and sends the request again. This time it adds the header <code>Last-Event-ID</code> with the last number it has seen. The server reads it and writes first what came after this number, and then what is new. Nobody has to write code for that in the page. But the server has to do its part. If it gives no numbers, or ignores the header, then the browser comes back all the same, and everything that happened in between is silently missing.</p>
{steps('A broken line, by hand', [
    'The server has sent the events 1 to 41. The browser keeps the number 41.',
    'The train enters a tunnel. Events 42 and 43 are written into a line that nobody reads.',
    'The browser notices that the line has ended. It waits 2 seconds, as retry has asked it to.',
    'It sends the same GET again, with Last-Event-ID: 41.',
    'The server finds 42 and 43 in its memory, writes both, and then goes on with 44 as if nothing had happened.'])}
<h3>The whole thing without a library</h3>
<p>The next program is a server and a client. The order of a customer passes through five states. The client breaks the line after the second event, as if a tunnel began, and then connects again. We talk over a bare socket, so that you see that no magic is involved.</p>
{real('sse', SSE, at(SSE, ('Last-Event-ID", 0', 'The place from which this listener wants to go on.'), ('text/event-stream', 'Without a Content-Length, the answer simply goes on.'), ('b": nothing new', 'A comment line. It is a sign of life and not an event.'), ('event ends' if 'event ends' in SSE else 'an empty line ends', 'Here the lines collected so far become one event.')), needs=('http',), why='It starts a web server.')}
<p>The first connection receives the events 1 and 2, then the tunnel begins. The second connection sends the number 2, and the server begins with event 3. No event is missing, and none comes twice. The comment is received as well, but a browser would not tell the page about it. If you delete the line that reads <code>Last-Event-ID</code> and always start with 0, the client receives 1 and 2 again. If you start with the newest event instead, 3 is lost. The number is the whole difference between a stream you can trust and one you cannot.</p>
<h3>Three things that go wrong in real networks</h3>
<p>The first is a proxy that collects. Some proxies wait until an answer is complete, or until a buffer is full, before they pass it on. Your events then arrive in bundles or not at all, although everything worked on your own machine. Switch buffering off for this address, for example with <code>proxy_buffering off</code> in nginx, and test through the real path. The second is a quiet line. Machines in between close connections on which nothing moves for a while, so the HTML standard recommends to send a comment line about every 15 seconds.</p>
<p>The third is the number of lines. With HTTP/1.1 a browser opens at most 6 connections to one domain, and this limit counts for all its tabs together. A user who opens your page in 7 tabs finds that the seventh never loads, because six streams occupy all lines. With HTTP/2 all streams share one connection, and 100 at the same time are the usual default. So serve event streams over HTTP/2 or HTTP/3 only.</p>
<p>When you want to end a stream for good, closing it is not enough, because the browser would come back. Answer the next request with the status 204, which means no content, and it stops.</p>
{story('Chat over server-sent events', 'October 2016', '<p>LinkedIn described how it brought instant messages to its members. It chose server-sent events, because plain HTTP worked through every network, and the messages from the member to the server could go as normal requests. At first a machine held far fewer lines than hoped. The engineers had to raise one limit after another: the queue of new connections, which was 128 long, the number of files that a process may open, which went from 30,000 to 200,000, and the memory, because each encrypted line took about 20 KB. In the end one machine held about 100,000 open lines.</p>', 'https://engineering.linkedin.com/blog/2016/10/instant-messaging-at-linkedin--scaling-to-hundreds-of-thousands-')}
<h3>When a radio is not enough</h3>
<p>SSE speaks in one direction and carries text. For notifications, live scores, progress bars, dashboards and the word by word answers of a language model this is all you need, and what the user does goes back as ordinary requests. If the client itself speaks many times a second, as in a game or when two people draw on one picture, a normal request for each small move is too heavy. That is the case for the next lesson. A small limitation is that <code>EventSource</code> cannot set headers of its own, so the login has to come from a cookie, or you read the stream with <code>fetch</code> and write the reconnecting yourself.</p>
<p>It is often said that WebSockets are the modern way and SSE the poor relative. In truth SSE does something for you that a WebSocket leaves to you, namely to come back and to say where it stopped. So if the news flows only from the server to the client, start with the radio, give every event a number, and send a sign of life when nothing happens.</p>
''', kw=['SSE', 'server-sent events', 'EventSource', 'text/event-stream', 'Last-Event-ID', 'retry', 'proxy buffering', 'HTTP/2', 'stream'])

K.lesson('ws', 'A line on which both may speak: WebSockets', f'''
<h3>From letters to a phone call</h3>
<p>Two people plan a party by letter. Each letter has an envelope, a sender, an address and a stamp, and the text inside may be a single word. After ten letters one of them writes: this is silly, call me at number 482. From the moment the other picks up, nobody writes an address any more. Both can speak whenever they want, even at the same time, and a yes costs one syllable. In return both must keep the receiver at the ear, and if the line goes silent, you do not know whether the other is thinking or has fallen into the pool.</p>
<p>HTTP requests are the letters, and a <b>WebSocket</b> is the call. It begins with one last letter, a normal HTTP request that asks to switch over. If the server agrees, the same TCP connection is used from then on for short messages in both directions. The picture breaks in one place. In a phone call your voice arrives as an endless stream, while a WebSocket delivers complete messages. What was sent as one message also comes out as one.</p>
<h3>The problem it solves</h3>
<p>Think of two people who draw on one sheet. The position of a pen changes 30 times a second, and each position is 10 bytes. As HTTP requests with some hundred bytes of headers each, this is 30 envelopes a second for almost no content, and each has to pass the login check and the routing again. The server also has to send the pen of the other person, for which it needs a way back at any time. With a WebSocket the same 10 bytes need an envelope of 6 bytes from the browser and of 2 bytes from the server.</p>
<h3>The handshake</h3>
<p>The client sends a GET request with the headers <code>Upgrade: websocket</code> and <code>Sec-WebSocket-Key</code>, a random value. The server answers with 101 Switching Protocols and with <code>Sec-WebSocket-Accept</code>. This second value is computed from the key and a constant text that stands in RFC 6455. It is no password and protects no secret, because everybody can compute it. It only proves that the other side really understands this protocol, so that an ordinary web server or a cache does not stumble into it by accident.</p>
<p>After the 101 the rules of HTTP are over. There are no more methods, no status codes and no headers for each message. Everything that HTTP gave you for free, such as errors, caching, a number for each request and the logs of your proxy, you now have to define yourself inside the messages.</p>
<h3>Frames</h3>
<p>A message travels in a <b>frame</b>. The first byte says what kind it is: text, binary data, or one of the control frames close, ping and pong. The second byte gives the length. Up to 125 bytes the length fits right there. For longer messages two or eight more bytes follow. What a client sends is also <b>masked</b>: four random bytes are mixed into the content with the operation XOR, which flips bits, and they are sent along so that the server can undo it. This is not encryption, since the key travels beside the lock. It makes sure that a dishonest page cannot choose which bytes appear on the wire, and so cannot make an old proxy in between believe that it sees a normal HTTP answer that it should cache. Encryption comes from TLS, with addresses that begin with <code>wss://</code>.</p>
{steps('The two letters Hi, by hand', [
    'First byte: 0x81. The 8 means that this frame is the whole message, the 1 means text.',
    'Second byte: 0x82. The 8 means masked, the 2 is the length.',
    'Then four random bytes, here 37 fa 21 3d.',
    'H is 0x48, and 0x48 mixed with 0x37 is 0x7f. The letter i is 0x69, and 0x69 mixed with 0xfa is 0x93.',
    'So eight bytes travel for two letters: 81 82 37 fa 21 3d 7f 93.'])}
<p>The program below speaks this protocol without any library, both as the server and as the client. First a client comes from a foreign page, then the right one. They greet each other, the server sends a ping, and the client says goodbye. Compare the bytes in the output with those you have just built by hand.</p>
{real('ws', WS, at(WS, ('MAGIC =', 'Any server in the world uses this same text.'), ('headers.get("Origin")', 'The browser writes here which page has opened the line. A page cannot fake it.'), ('101 Switching', 'From the next byte on, this connection no longer speaks HTTP.'), ('w.write(frame(PING', 'The server speaks without having been asked.'), ('kind == CLOSE', 'A polite end: the other side answers the close frame, and then the line goes down.'), ('mask=bytes(', 'Real clients take four new random bytes for every frame.')), needs=('http',), why='It opens a port and speaks WebSocket over it.')}
<p>The foreign page got 403, and no line was opened. The second client got 101 with the expected proof. The server read the text Hi and saw that it was masked. Then two frames came back, the answer and a ping, although the client had sent only one. The ping carried the content 42, and the pong brought the same back. The close code 1000 means that all is well and the job is done. The last line shows the overhead: 2 bytes around 100 bytes of content. If you send 200 bytes instead, it becomes 4, because the length no longer fits into the second byte.</p>
<h3>The origin check is not optional</h3>
<p>For normal requests the browser protects a user against foreign pages with the rules called CORS, which decide who may read an answer. They do not apply to WebSockets. Any page on the internet can try to open a line to your server, and the browser may send the cookies of your user along. Without a check, a page with cat pictures could open a line in the name of the visitor and read his messages. So compare the header Origin with a list of your own pages and refuse everything else. In addition, let the client show a token in its first message or a short lived ticket in the address, which your own page fetched just before.</p>
<p>Also remember that the login was checked only at the start, and the line may live for a day. If the user logs out, or loses his rights, the line knows nothing about it. Close it from the server side, or check again every few minutes. And treat every single message as a request from outside, with a limit on its size, a limit on how many may come, and a check whether this user may do this.</p>
<h3>Is the other side still there?</h3>
<p>If a phone falls into the pool, no packet tells you so. TCP only notices a dead partner when it tries to send, and even then it can take minutes. So one side sends a ping every 20 or 30 seconds, and if no pong comes back, the line counts as dead and is closed. Browsers answer pings by themselves, but a page cannot send any. Therefore many systems send a small message of their own, called a <b>heartbeat</b>, from the client, which also keeps the proxies in between from closing a quiet line.</p>
<h3>How to choose</h3>
{versus('Four ways to bring news', ['', 'Short polling', 'Long polling', 'SSE', 'WebSocket'], [
    ['Who can speak', 'Client asks', 'Client asks', 'Server', 'Both'],
    ['Delay', 'Up to the pause', 'Almost none', 'Almost none', 'Almost none'],
    ['Cost of one piece of news', 'Many empty requests', 'One request', 'A few bytes', 'A few bytes'],
    ['Coming back after a break', 'By itself', 'By itself', 'Built in, with a number', 'You build it'],
    ['Open lines on the server', 'None', 'One for each client', 'One for each client', 'One for each client']],
    'Take the simplest one that is fast enough. Only a client that speaks often needs a WebSocket.')}
<p>In words, start on the left and move to the right only when something hurts. If news may be late, poll. If it must be quick and flows from the server to the client, take SSE. If both sides speak often, or if you send binary data such as sound, take a WebSocket, and plan the time to build numbering, reconnecting and error messages yourself. A mixed form is common and good: news comes over a socket, but what the user does is sent as a normal POST request, which gives you status codes, retries and idempotency keys as in the last chapter.</p>
<p>A frequent mistake is to believe that a WebSocket is faster than HTTP by nature. A single message needs the same time through the same cable. What you save is the opening of new lines and the envelopes, and this counts only when many small messages flow. If they do, the call beats the letters. If they do not, you hold the receiver all day for one syllable.</p>
''', kw=['WebSocket', 'handshake', 'frame', 'masking', 'Origin', 'ping', 'pong', 'heartbeat', '101', 'RFC 6455', 'wss'])

K.lesson('gateways', 'A hundred machines and one conversation: connection gateways', f'''
<h3>The switchboard of a hotel chain</h3>
<p>A hotel chain has a hundred houses, and in the lobby of each sits an operator with a switchboard. The operator knows which guest is in which room of the own house, and can ring any of them. The operator knows nothing about the other houses. Now the manager wants to tell all members of the chess club that the evening begins at eight. The members sleep in thirty different houses. The manager does not call every room of every house. She calls a central office and says: news for the chess club. The office knows which houses have asked for news about the chess club, and calls only these. The operator there looks at the own board and rings the right rooms.</p>
<p>An operator is a <b>connection gateway</b>, a server whose only job is to hold open lines. The rooms are the sockets, the club is a topic or a chat room, and the central office is a message <b>bus</b> between the servers. The comparison is too kind in one respect. An operator who rings a room where nobody picks up simply goes on. A gateway that writes to a phone with a poor network can get stuck, or run out of memory, if you do not decide beforehand what shall happen.</p>
<h3>Why the simple picture breaks</h3>
<p>With one server everything is easy. It keeps a list of who sits in which room, and when a message for the room arrives, it goes through the list and writes to each socket. One machine can hold a lot: LinkedIn reported about 100,000 lines on one. But suppose you have 1 million users online. You need at least ten machines, and in practice more, so that the loss of one does not hurt. Asha is connected to machine 1 and Ben to machine 7, because the load balancer spread them out. Asha writes to Ben, and machine 1 finds nobody with this name in its list.</p>
<p>You could try to bring everybody who talks to each other onto the same machine. But Asha is also in a group with Carl, who is in a group with Dev, and soon everybody is linked to everybody. So the machines must talk to each other.</p>
<h3>The bus in the middle</h3>
<p>Each gateway tells the bus which topics it is interested in. It does this when the first member of a room connects to it, and takes it back when the last one leaves. Whoever has a message publishes it on the bus under the name of the room. The bus copies it to all gateways that have subscribed. This method is called <b>publish and subscribe</b>, and the sender does not need to know who the receivers are, or how many.</p>
<p>Follow one message in the player. Capital letters are people in the room. Change who sits where, and then let the bus send to every gateway without asking for interest.</p>
{viz('sdrgate')}
<p>In the first setting the message goes up once, comes down as two copies, and then leaves over three lines. Gateway 3 never hears about it. In the second setting it gets a copy, looks through its lines and finds nobody. With three gateways this is a small waste. With 200 gateways and rooms of five people, up to 195 of 200 copies would be for nothing, and every gateway would have to read the traffic of the whole system. The subscriptions are what makes the system grow. In the third setting they no longer help, because a very large room has members everywhere.</p>
<h3>Two kinds of fan-out, by hand</h3>
{steps('One message in a room with 5,000 people online, 50 gateways', [
    'The sender writes 1 message to its gateway, and this one publishes it once.',
    'The bus makes one copy for each gateway with members, at most 50.',
    'Each gateway writes to its own members, on average 5,000 ÷ 50 = 100 sockets.',
    'So one message became 5,000 writes, but the bus carried only 50 of them.',
    'If every one of the 5,000 writes one message a minute, it is 5,000 × 5,000 = 25 million writes a minute.'])}
<p>The last line shows the danger. The number of deliveries grows with the square of the size of the room, because more people write and each message goes to more people. No gateway design can beat a square for long. Large systems therefore reduce the work itself: they send only to people who have the room open on their screen, and to the others only a counter that something is new.</p>
{story('One server with a million people online', '25 October 2023', '<p>Discord wrote about communities that had grown to more than a million members online at the same time. If 1,000 people are online and each says one thing, there are 1 million notifications. If 100,000 do so, there are 10 billion. One helpful fact was that about 90 percent of the connections to a large community only had it in the background, so they could be treated as passive and get much less. In addition relays were placed between the process of the community and the lines, each responsible for up to 15,000 of them, so that one process no longer had to do all the handing out.</p>', 'https://discord.com/blog/maxjourney-pushing-discords-limits-with-a-million-plus-online-users-in-a-single-server')}
<h3>Two gateways and a real Redis</h3>
<p>We now build this with Redis, whose commands PUBLISH and SUBSCRIBE are a simple bus. There are four people on two gateways. Asha and Ben are in the room tea on different gateways, Dev plays chess, and Carl is in the tea room too, but his network is terrible. Each person has an <b>outbox</b> with room for three messages that still have to be written. Watch what happens to Carl.</p>
{real('gate', GATE, at(GATE, ('maxsize=3', 'The limit for each line. Without it, one slow phone could fill the memory of the whole gateway.'), ('await self.bus.subscribe', 'Only once for each room, not for each person.'), ('return await self.r.publish', 'Redis answers with the number of gateways that got a copy.'), ('except asyncio.QueueFull', 'The decision about slow clients: close the line. The client will come back and ask for what it missed.')), needs=('redis',), why='It needs a Redis between the two gateways.')}
<p>The greeting reached 2 gateways, while the chess move reached 1, since nobody on gateway 2 plays. That is why gateway 1 heard 2 messages and gateway 2 only 1 at this point. Then Asha wrote five more. Asha, Ben and nobody else have all six. Carl got the first message, and while his phone was still busy with it, three more fitted into his outbox. The fourth did not, so the gateway closed the line. If you raise <code>maxsize</code> to 10, he stays open, and the messages wait in memory. With one Carl this is harmless. With 50,000 Carls after a mobile network has a bad minute, it is the end of the gateway.</p>
<h3>Slow readers, and the choice you have</h3>
<p>There are three honest answers to a line that cannot keep up. You can close it, as we did, and rely on resuming. You can drop the older messages if only the newest counts, which is right for a price or a position on a map. Or you can combine them, so that ten changes of a counter become one. What you cannot do is to wait, because the loop that waits for Carl also serves everybody else.</p>
<h3>Under the surface: what Redis does not promise</h3>
<p>Publishing in Redis is like speaking in a room. Who is there hears it, and who comes in a second later does not. If a gateway loses its connection to Redis for two seconds, the messages of these two seconds are gone for all its users, and no error tells you so. So the bus must never be the only place where a message exists. First store the message in the database or in a log, then publish it as a hint. The number of each message, which the lesson after next introduces, lets a client notice a hole and fetch the rest.</p>
<p>Gateways also behave differently from web servers when you deliver a new version. A web server is empty after a second. A gateway holds its lines for hours. So take it out of the load balancer first, then close its lines slowly, some hundred each second, and let the clients settle on other machines. This is called <b>draining</b>. Keep the gateway simple, without business rules, because then it rarely needs a new version. And balance by the number of open lines, since a new machine that gets only every tenth new connection stays empty for a long time.</p>
{story('How a message crosses the world', '11 April 2023', '<p>Slack described its real-time machines. Gateway servers in many regions hold the connections of the users close to them. Behind them channel servers each look after a share of the channels, about 16 million on one host at busy times, chosen by consistent hashing. A message goes from the web application to the right channel server, from there to every gateway that has subscribed to the channel, and then to the users. All this reaches the whole world in about half a second. When a channel server fails, another one takes its place in less than 20 seconds.</p>', 'https://slack.engineering/real-time-messaging/')}
<h3>When you need none of this</h3>
<p>If all your users fit on two machines, let every machine read all messages and forget about subscriptions. If you do not want to hold lines at all, rent a service that does it, and send it your events. The costs of your own gateways are not in the code that you have just read. They are in the operation: limits of the operating system, memory for each line, deployments that take an hour. In your dashboards watch the open lines for each machine, the number of closed slow readers, the length of the outboxes and the age of messages when they are written to a socket.</p>
<p>A common belief is that the sockets are the hard part, and that a machine that can hold a million of them solves the problem. Holding quiet lines is cheap. The work comes from messages multiplied by listeners, and from the moment when many lines break together. Let the gateways hold lines, let the bus connect them, and decide in advance what happens to those who cannot keep up.</p>
''', kw=['connection gateway', 'publish subscribe', 'pub/sub', 'Redis', 'fan-out', 'slow consumer', 'backpressure', 'draining', 'bus', 'topic'])

K.lesson('presence', 'The green dot: who is here right now', f'''
<h3>The light in the window</h3>
<p>In a village people see from the light in a window whether a neighbour is at home. It works well, because the light is on as long as somebody is there. Now imagine that nobody can see the windows, and that each neighbour rings a small bell every ten minutes to say: I am here. When the bell is silent, what does it mean? The neighbour may have left. He may be in the cellar. Or the wind was too loud. You have to decide how long you will wait before you say that he is gone, and whatever you choose, you will sometimes be wrong.</p>
<p>The green dot beside a name in a chat is this light, and it is called <b>presence</b>. The bell is a small message from the device, the heartbeat from the last lesson, and the silence is all the server ever learns about a phone without a battery. There is one more difference to the village. If the light of one neighbour goes on, everybody looks out of the window by himself, while your server has to tell every friend, each over a line of their own. This turns a tiny fact into a great deal of traffic.</p>
<h3>Why the obvious way fails</h3>
<p>The first idea is a column <code>online</code> in the table of users. When the line opens, write true, and when it closes, write false. It works on your own machine. In real life a gateway crashes with 60,000 lines, and nobody is left to write false, so 60,000 people stay green for ever. Or a person has a phone and a laptop. He closes the laptop, and the dot turns grey, although he is still typing on the phone. Or a train passes through ten short tunnels, and all his friends see him go and come ten times.</p>
<p>So three rules are needed. Being online must be something that ends by itself if nobody renews it. It must be counted for each device and only then for the person. And short gaps must be forgiven.</p>
<h3>A sign of life that wears off</h3>
<p>The device sends a heartbeat every few seconds, and the server writes down the time of the last one. Online means that the last sign is not older than a certain limit. We call this limit the patience. Nobody has to report a departure, because time does it. This idea is the same as the lease in the chapter on consensus: a right that disappears if it is not renewed.</p>
<p>The patience should be longer than the pause between two signs, or everybody would flicker. With a sign every 10 seconds and a patience of 25, one sign may get lost, and the second one still comes in time. In the player Ben drives through two tunnels. Look at the lowest bar, which counts how often his friends have to be told something.</p>
{viz('sdrpres')}
<p>With a patience of 15 seconds Ben goes offline and online twice, which makes four changes, and with 200 friends 800 messages, for a man who only sat in a train. With 35 seconds nothing is seen, and his friends are not bothered. In the third setting the tunnel is longer than any reasonable patience, so he goes offline once. You also see the price. If Ben had really switched off his phone at second 15, his friends would have seen the green dot for another half minute. More patience means fewer false alarms and later truth, and no setting gives you both.</p>
<h3>By hand: what the bells cost</h3>
{steps('1 million people online, a sign every 10 seconds', [
    '1,000,000 ÷ 10 = 100,000 small writes arrive in every second.',
    'Each person has 1.5 devices on average, so it is really 150,000.',
    'If the sign comes every 30 seconds instead, it is 50,000 a second, and the patience must grow to about 75 seconds.',
    'Now the way out: 1 person in 100 changes the state each minute, which is 10,000 changes a minute.',
    'With 200 friends each, of whom 20 are online, this is 200,000 messages a minute, or 3,333 a second.'])}
<p>The writes are many but tiny, and nobody needs them after a minute. So they belong into memory, for example into Redis, and never into the main database. The messages to the friends look harmless here. They explode when the network of a whole city fails and comes back, because then not one but all of 100 change at once.</p>
<h3>Two people and three devices</h3>
<p>The program plays two minutes of life on a real Redis. Asha has a phone and a laptop, Ben has a phone. All devices send a sign every 10 seconds, except when they are silent. Ben is in a tunnel from second 20 to second 34. Asha's phone runs out of battery before second 30, and she closes her laptop before second 60. Every 5 seconds a sweep looks for devices that were silent for 25 seconds or longer. It runs as a script inside Redis, so that nothing can come between looking and removing.</p>
{real('pres', PRES, at(PRES, ('BEAT, GRACE', 'The patience is two and a half pauses, so one lost sign does no harm.'), ("redis.call('ZRANGEBYSCORE'", 'A sorted set with the time as its score. All devices with an old last sign are found in one step.'), ("redis.call('HINCRBY'", 'Count the devices of the person. Only when the last one is gone, the person is gone.'), ('if r.zadd("seen"', 'ZADD answers 1 for a new entry and 0 for a renewed one, so we know whether this is a change.')), needs=('redis',), why='It keeps the signs of life in Redis.')}
<p>Both come online at second 0. When Asha's laptop sends its first sign in the same second, no line is printed, because she is already here. At second 34 Ben's last sign is from second 10, so he has been silent for 24 seconds and is still green. One second later the patience is over, and he goes offline. At second 40 his phone sends the next sign, and he is back. This tunnel was just a little too long. Asha's phone falls silent and nobody notices, because the laptop goes on. Its last sign comes at second 50, and at 75 she goes offline. If you set <code>GRACE</code> to 35, the two lines about Ben disappear, and Asha goes offline at 85.</p>
<h3>Telling the friends</h3>
<p>The dot itself is simple. The expensive question is who has to know. The straight answer, all friends at once, means that a person with 5,000 contacts causes 5,000 messages by opening a laptop. Good systems turn the question round. The client says whose dots are visible on the screen right now, perhaps 20, and only these are subscribed. When the user scrolls, the subscriptions change. In the story about Slack in the last lesson, a separate kind of server keeps presence in memory, and a user receives changes only for the people who can be seen on the screen.</p>
<p>A second relief is to wait a moment before saying anything. When somebody goes offline, hold the news back for some seconds and forget it if he returns. When somebody comes online, tell it at once, because that is good news and people wait for it. A third one is to send the changes in bundles, once every few seconds.</p>
{story('Now you see me, now you do not', 'January 2018', '<p>LinkedIn described the machine behind its green dots. A connected device sends a heartbeat in a fixed rhythm. The entry in the store expires a little after the next heartbeat should have come, and a delayed trigger, set a bit later still, checks whether the person has really gone before anybody is told. This filters out the short breaks of mobile networks. The changes are handed out with the same publish and subscribe system that the instant messages use, and 99 percent of the presence requests were answered in less than 200 ms.</p>', 'https://engineering.linkedin.com/blog/2018/01/now-you-see-me--now-you-dont--linkedins-real-time-presence-platf')}
<h3>What can go wrong, and what presence may tell</h3>
<p>If the store with the signs is lost, everybody looks offline, and after one round of heartbeats everything is right again. So it needs no backup, and you should make sure that the rest of the product works without it. The dangerous moment is the return, when a million changes appear in ten seconds. Switch the messages about changes off for a minute then, and let the clients load the dots of their screen once.</p>
<p>Also think of the people. The dot tells others when somebody sleeps, when he works and when he does not answer. Offer a switch to hide it, and round the text last seen to something like recently. Apply blocking lists before you send a dot, and not in the app, because the app can be changed by its owner.</p>
<p>Many people treat the dot as a fact and build on it, for example by not sending a mail to somebody who is online. But green only means that a sign came some seconds ago, and grey only means that none came. Use presence as a hint for people and never as a condition for something that must not be lost. A sign that wears off, counted for each device and with some patience, is as near to the truth as a network lets you come.</p>
''', kw=['presence', 'heartbeat', 'online', 'grace period', 'sorted set', 'TTL', 'fan-out', 'last seen', 'flapping'])

K.lesson('resume', 'After the tunnel: resuming, and the crowd at the door', f'''
<h3>The numbered letters of a sailor</h3>
<p>A sailor writes home every week, and he puts a number on each letter. When number 14 is followed by number 17, his sister knows at once that two are missing. She writes back: the last one I have in a row is 14. The sailor keeps copies of his last twenty letters in a drawer, takes out 15 and 16 and sends them again. If she had been silent for a year, the drawer would no longer reach back far enough. Then he would not copy old letters but write one new one that tells how things stand today.</p>
<p>The letters are the events for one user, the number is a <b>sequence number</b>, the drawer is a short memory on the server, and the new letter is a complete load of the present state. The comparison fails where the sister writes back only after noticing a hole. A phone cannot rely on that, since after a hole there may be no later message for hours. So it tells its number each time it connects, whether it knows of a hole or not.</p>
<h3>What is lost without numbers</h3>
<p>Mobile lines break many times a day, in lifts, on the way from wireless to mobile network, and when the phone goes to sleep. A new line is quickly opened. But look at the time between. The line breaks at 12:00:00. The server notices it at 12:00:25, when a heartbeat is missing. Until then it writes messages into a dead line and believes that all is well. The phone is back at 12:00:30. Everything between 12:00:00 and 12:00:30 is missing, and what comes afterwards looks perfectly normal. The user sees a chat in which somebody answers a question that he cannot find.</p>
<p>One repair is to load everything again after each break. For one user this is fine. For a million users with five breaks a day it is the largest load on your database, and most of it brings what the phones have already. The numbers make the difference between the two states small and exact.</p>
<h3>Number, memory and three answers</h3>
<p>The server counts for each user, or for each room, and gives every event the next number. It keeps the newest events in a short memory, for example the last 500 or those of the last five minutes. The client stores the last number it has worked through. When it connects, it names this number, and the server has exactly three answers. If the number is the newest, nothing was missed. If the memory still holds everything after this number, it sends that. If the memory begins later, there is a hole that it cannot fill, and it says so. Then the client loads the present state and starts from its number.</p>
<p>Play all three cases. In the first one two messages are missed. In the second the phone was away for too long. The third shows what happens if the phone says nothing on its return.</p>
{viz('sdrresume')}
<p>In the first case the phone names 3, the memory reaches from 2 to 5, and the arrows show 4 and 5 on their way. In the second case the memory holds 5 to 8, while the phone needs 3, so it receives the present state as a whole. It would be a bad mistake to send 5 to 8 and to stay silent about 3 and 4. The third case has no error message at all. The question marks are messages that nobody will ever look for.</p>
<h3>The same with a real Redis</h3>
<p>Redis has a data type made for this, the stream, which is a list of entries with increasing numbers. The option MAXLEN cuts off the oldest ones. The counting and the adding happen in one script, so that two events never get the same number. Asha has seen up to number 3 when her line breaks.</p>
{real('resume', RESUME, at(RESUME, ('KEEP = 5', 'The drawer holds five events. Real systems choose some minutes.'), ("redis.call('INCR'", 'The next number of this user.'), ('if last > newest', 'The client knows more than we do. That happens when the server has lost its data and began to count again.'), ('> last + 1', 'The first one she needs is older than the oldest we have.'), ('min=f"({last}-0"', 'The round bracket means: greater than this number, without it.')), needs=('redis',), why='It keeps the last events of a user in a Redis stream.')}
<p>After the short tunnel she gets the events 4 and 5. When she asks again with 5, the list is empty, and this empty list is a valuable answer, because it proves that nothing is missing. Then seven more events arrive, and the memory holds only 8 to 12. She still needs 6, so she is told to load everything. The last line is a case that people forget. A client names 99, although only 12 numbers exist. If you simply answered that nothing was missed, this client would wait for number 100 and ignore everything until then. If you set <code>KEEP</code> to 7, the memory holds 6 to 12, and the long flight can be resumed as well.</p>
<h3>Under the surface: twice is better than never</h3>
<p>When should the phone store the new number, before or after it has shown the event? If it stores 5 first and then crashes, event 5 is lost for ever. If it shows it first and then crashes, event 5 comes a second time. As in the chapter on delivery, choose the second and throw away doubles by their number. This is easy here: ignore every number that is not larger than the last one. If a number jumps from 5 to 7, ask for 6.</p>
<p>One number for each user is simple, but then every message to a group must be written into the memory of each member. One number for each room needs only one write, but the client must keep and name one number for each room it is in. Small groups lean to the first way and huge rooms to the second. Where the order across several servers comes from is a question of its own, and we treated it in the chapter on time and order.</p>
<h3>Everybody comes back at once</h3>
<p>So far one phone was in a tunnel. Now one of your gateways crashes, and 60,000 phones lose their line in the same second. They are well written, so they connect again immediately, all of them. Each connection costs a TLS handshake, a login check and a resume. The machine that answers first is overrun and fails too, and its lines join the crowd. The repair that every client knows by heart has become the attack. This is a <b>reconnect storm</b>, or a thundering herd.</p>
<p>The cure is chance. Each client waits for a random time before its first attempt, and after each failure for a longer random time. The program shows how the worst second changes when 60,000 clients spread over 5, 30 or 120 seconds.</p>
{run('storm')}
<p>Without waiting, 60,000 knock in the first second. Spread over 5 seconds, the worst second still has 12,131. Over 30 seconds it is 2,097, close to the average of 2,000. The last line tells you which number to choose. If the login service can take 2,000 in a second, it needs 30 seconds in any case, so spreading over less only fills queues and causes timeouts, and these cause more attempts. Choose the spread from what your weakest part can take, and let the server announce it, so that you can change it without a new version of the app.</p>
{story('Too many starts at once', '22 February 2022', '<p>On this morning a routine upgrade of an agent on Slack machines removed cache servers from service, just when many people opened the program for the day. Starting a client needs a lot of data, and with an empty cache these questions fell on the databases. The databases were too busy to fill the cache, so the load did not go away by itself. The team limited how many clients could start, so that those already working were left alone, repaired the most expensive query, and then raised the limit in small steps until all were back.</p>', 'https://slack.engineering/slacks-incident-on-2-22-22/')}
<p>The story shows the second half of the cure. The server must be able to say not now. Put a limit in front of new connections and of complete loads, answer with a time to wait, and let those who have a line keep it. Resuming helps here as well, because a client that needs only two events is a hundred times cheaper than one that loads everything. If the memory of events lives on the gateway itself, it dies together with it, exactly when 60,000 clients want to resume. So keep it in a shared store.</p>
{field('a system with a million open lines', [
    ['Waves of new connections every hour', 'Something cuts lines at a fixed age, often a proxy or a token that ends. Close lines at random ages yourself.'],
    ['Messages are missing, no errors', 'Compare the newest number on the server with the number each client reports in its heartbeat.'],
    ['A deployment makes the databases red', 'Lines are closed too fast. Drain more slowly, and count how many clients resume and how many load everything.'],
    ['Batteries drain quickly', 'Heartbeats wake up the radio of the phone. In the background close the line and use the push service of the phone maker.']])}
<h3>What it costs, and when to skip it</h3>
<p>The memory of 500 events of 300 bytes is 150 KB for each user, and with a million users this is 150 GB of RAM, so keep the time short and the events small. If your messages are only hints, such as reload this list, you need no memory at all. After a reconnect the client loads the list once. And if only the newest value counts, as with a price, send the present value upon connecting and forget the rest.</p>
<p>Many people believe that TCP takes care of all this, because it delivers bytes in order and repeats what is lost. It does so for one connection. When the connection dies, TCP does not know what the application on the other side has worked through, and the next connection knows nothing of the last one. The number has to live above the connection. Give every event a number, remember the newest ones for a while, tell the truth when the memory is too short, and never let everybody knock at the same moment.</p>
''', kw=['resume', 'sequence number', 'reconnect', 'jitter', 'thundering herd', 'reconnect storm', 'Redis stream', 'snapshot', 'backoff', 'deduplication'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Short polling</b>: ask in a rhythm. Simple and sturdy, but either late or wasteful.',
    '<b>Long polling</b>: the question waits on the server. Always say what you have seen last.',
    '<b>SSE</b>: one HTTP answer that never ends, with numbers and an automatic return through Last-Event-ID.',
    '<b>WebSocket</b>: both sides speak in small frames. Check the Origin, check rights for every message, and build errors and resuming yourself.',
    '<b>Gateways</b>: they hold lines and nothing else. A bus connects them, and slow readers are closed, thinned out or combined.',
    '<b>Presence</b>: a sign of life that wears off, counted for each device, with some patience.',
    '<b>Resume</b>: a number for each event, a short memory, and an honest answer when it is too short.',
    '<b>Storms</b>: spread returns by chance, and choose the spread from what the weakest part can take.'],
    'Next: how a server finds out who is on the other side, from the password to the login with another company.')}
{ladder('Servers cannot call phones. So the phone keeps a line open, and the server speaks into it when something happens.',
        'Long polling, SSE and WebSockets, heartbeats, reconnecting with random pauses, sequence numbers and a bounded replay buffer.',
        'A fleet of connection gateways with a subscription bus, bounded outboxes and a policy for slow consumers, draining, interest management for presence, admission control for reconnect storms.',
        'Open questions concern fan-out that grows with the square of the audience, order and exactly one effect across regions, and moving live connections between machines without the client noticing.')}
{setup('the tools of this chapter', [
    ('Python packages', 'All systems: <code>python -m pip install redis</code>. Everything else in this chapter uses the standard library.'),
    ('Redis', 'macOS: <code>brew install redis</code>. Linux: <code>sudo apt install redis-server</code>. Windows: inside WSL, or with Docker: <code>docker run -p 6379:6379 redis</code>.'),
    ('curl for streams', 'The option <code>-N</code> prints each piece at once: <code>curl -N</code> <code>http://127.0.0.1:8601/orders/12/events</code>. On Windows use <code>curl.exe</code>.'),
    ('Browser tools', 'Press F12 and open the network tab. A stream has a tab called EventStream, and a WebSocket has a tab with its messages.')])}
{lab('a live order page', '<p>Take <code>sse.py</code>, replace the last line by <code>input()</code> and let it also answer GET / with a small HTML page that opens an <code>EventSource</code> and appends each event to a list. The page and the stream must come from the same address. Open it in the browser, then stop the server for ten seconds and start it again. Watch in the network tab how the browser returns by itself, and find the header Last-Event-ID in the new request. Then remove the line with the id from the server and repeat the test.</p>')}
{files('Two tasks: decide what a returning client gets, and find out who is online from a list of signs of life.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does the server do with a long polling request when there is no news?', ['It answers with an error', 'It answers at once with an empty list', 'It keeps the request open and answers later', 'It calls the client back on a new line'], 2, 'The mother in the car.', 'The question waits until something happens or the time is over. Answering at once is short polling. Calling back is impossible, because the client has no address that can be reached.')
K.quiz('e', 'In which direction do server-sent events carry news?', ['Only from the server to the client', 'Only from the client to the server', 'In both directions', 'Between two clients'], 0, 'Think of a radio.', 'The stream is one long answer. What the client wants to say goes as a normal request. Both directions on one line is what a WebSocket offers.')
K.quiz('e', 'What does a heartbeat tell the server?', ['How fast the network is', 'That the device was there a moment ago', 'That the user reads the messages', 'That the device will be there in the next minute'], 1, 'A sign from the past.', 'It proves only that this device could send some moments ago. It says nothing about the future, and nothing about a person in front of the screen.')
K.quiz('e', 'A WebSocket begins with which kind of message?', ['A ping frame', 'An email', 'A database query', 'A normal HTTP request'], 3, 'One last letter before the call.', 'The client sends a GET request with the header Upgrade, and the server answers 101. Only afterwards frames such as ping can be used.')
K.quiz('m', 'A browser returns to an event stream and sends Last-Event-ID: 41. What should the server send?', ['Event 41 and everything after it', 'Everything after event 41', 'Only the newest event', 'All events from the beginning'], 1, 'The client has already seen this one.', 'The number names the last event that arrived. Beginning with 41 would show it twice, and sending only the newest one leaves a hole.')
K.quiz('m', 'A page works in one tab, but the seventh tab never loads. The page uses SSE over HTTP/1.1. Why?', ['The server has no memory left', 'The cookie is too large', 'The browser opens at most 6 connections to one domain', 'EventSource works only once for each user'], 2, 'Which limit counts across tabs?', 'Six streams occupy all connections. With HTTP/2 the streams share one connection. A server without memory would also trouble other users.')
K.quiz('m', 'Why must a server check the Origin header of a WebSocket request?', ['Browsers let any page open such a line, and cookies may be sent along', 'The frames could not be read otherwise', 'It contains the password', 'It tells the language of the user'], 0, 'CORS does not help here.', 'A foreign page could use the login of its visitor. The proof in the handshake does not protect against this, because everybody can compute it.')
K.quiz('m', 'The outbox of one client on a gateway is full. Which reaction is wrong?', ['Close the line and let the client resume', 'Drop old values if only the newest counts', 'Combine several changes into one', 'Let the loop wait until the client has read'], 3, 'Who else is served by this loop?', 'Waiting stops the messages for all other clients of this gateway. The other three are honest decisions, and which one fits depends on what the messages mean.')
K.quiz('h', 'A gateway loses its connection to Redis pub/sub for 3 seconds. What happens to the messages of these seconds?', ['Redis sends them later', 'They are lost for the users of this gateway unless a number and a stored copy exist', 'They come twice', 'The publisher gets an error'], 1, 'Speaking in a room.', 'Pub/sub keeps nothing. The publisher only sees a smaller number of receivers. Sending later is what a log or a stream does, and that is why the message must be stored first.')
K.quiz('h', 'A client names the number 99, but the server has only counted to 12. What is the best answer?', ['Nothing was missed', 'Send events 1 to 12', 'Tell it to load the present state and use the new numbers', 'Close the line for ever'], 2, 'The two are not counting the same thing.', 'The server has probably lost its counter. If it says that nothing was missed, the client ignores everything up to 99. Sending 1 to 12 does not help either, because the client throws away small numbers.')
K.quiz('h', 'A device sends a sign every 10 s, and the patience is 10 s. What do you see?', ['A steady green dot', 'Offline people are noticed at once', 'Nobody ever appears online', 'Dots flicker because of small delays'], 3, 'The next sign is never exactly on time.', 'A sign that comes after 10.2 s is already too late. The patience must be longer than the pause, better two or three times as long.')
K.quiz('x', 'A room has 2,000 members online on 40 gateways. Now it grows to 20,000, and each member writes as often as before. How does the number of socket writes change?', ['Ten times as many', 'Twenty times as many', 'A hundred times as many', 'It stays the same, only the bus has more work'], 2, 'More writers, and more readers for each message.', 'Ten times as many messages, each to ten times as many people. The bus is the part that grows least, because it makes at most one copy for each gateway.')
K.quiz('x', 'Your login service can handle 1,500 connections in a second. A gateway with 90,000 lines dies. Over which time should the clients at least spread?', ['5 s', '15 s', '60 s', '600 s'], 2, 'Divide.', '90,000 ÷ 1,500 = 60 s. A shorter spread only builds queues and timeouts. 600 s also works, but the users wait for ten times longer than needed.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', '50,000 apps ask every 20 seconds whether there is something new. How many requests arrive in each second?', '2500', 'All apps, divided by the pause.', ['Each app sends 1 request in 20 s.', '50,000 ÷ 20.', eq('2,500 requests in each second')], check=2500)
K.calc('e', 'An app polls every 30 seconds. How many seconds late is a piece of news on average?', '15', 'It can happen at any moment of the pause.', ['At best it happens just before a question: 0 s.', 'At worst just after one: 30 s.', eq('(0 + 30) ÷ 2 = 15 s')], check=15)
K.calc('m', 'A room has 3,000 people online, and each writes 2 messages in an hour. How many socket writes are made in an hour, if the writer also gets a copy?', '18000000', 'Messages times receivers.', ['3,000 × 2 = 6,000 messages in an hour.', 'Each goes to 3,000 sockets.', eq('6,000 × 3,000 = 18,000,000')], check=18000000)
K.calc('m', 'Events are 400 bytes long. The server keeps the last 200 events for each of 500,000 users. How many GB of memory is this (1 GB = 10<sup>9</sup> bytes)?', '40', 'Multiply all three.', ['200 × 400 = 80,000 bytes for each user.', '80,000 × 500,000 = 40,000,000,000 bytes.', eq('40 GB')], check=40)
K.calc('m', 'A WebSocket frame from the browser with a payload of 50 bytes has 6 bytes of overhead. An HTTP request has 700 bytes of headers. How many times more bytes does the HTTP request need for the same payload? (one digit after the point)', '13.4', 'Compare the totals.', ['HTTP: 700 + 50 = 750 bytes.', 'Frame: 6 + 50 = 56 bytes.', eq('750 ÷ 56 = 13.4')], check=13.4, tol=0.05)
K.calc('m', 'A gateway with 48,000 lines shall be emptied, closing 200 lines in each second. How many minutes does it take?', '4', 'First in seconds.', ['48,000 ÷ 200 = 240 s.', '240 ÷ 60.', eq('4 minutes')], check=4)
K.calc('h', 'Heartbeats come at 0, 15, 30, 45 s and so on. The patience is 40 s, and a sweep runs every 10 s, at 0, 10, 20 and so on. The phone dies at 50 s. At which second is it declared offline, if the sweep removes devices that were silent for 40 s or longer?', '90', 'When was the last sign?', ['The last sign came at 45 s.', 'It is 40 s old at 85 s.', 'The next sweep after that runs at 90 s.', eq('90 s, which is 40 s after the death of the phone')], check=90)
K.calc('h', '1,000,000 lines are spread over 25 gateways. You want to survive the loss of one without any machine holding more than 50,000 lines. By how many machines can the fleet shrink?', '4', 'What must the rest be able to carry?', ['After a loss, the remaining machines must hold 1,000,000 lines.', '1,000,000 ÷ 50,000 = 20 machines are needed for that.', 'Plus the one that may fail: 21.', eq('25 − 21 = 4')], check=4)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('resume', 'm', 'What does the returning client get?',
         '<p>Write <code>resume(memory, newest, last)</code>. <code>memory</code> is a list of pairs <code>(number, text)</code> in rising order without holes. It holds the newest events and can be empty. <code>newest</code> is the highest number ever given, and <code>last</code> is the last number the client has worked through. Return the text <code>"load"</code> if the client must load the present state, because it names a number that does not exist yet, or because something it needs is no longer in the memory. Otherwise return the list of texts it has missed, which may be empty.</p>',
         """
def resume(memory, newest, last):
    # your code here
    return []
""", [('resume([(4, "d"), (5, "e")], 5, 3)', ['d', 'e']), ('resume([(4, "d"), (5, "e")], 5, 5)', []), ('resume([(4, "d"), (5, "e")], 5, 2)', 'load'),
      ('resume([(4, "d"), (5, "e")], 5, 9)', 'load'), ('resume([], 5, 5)', []), ('resume([], 5, 4)', 'load'), ('resume([(4, "d"), (5, "e")], 5, 4)', ['e'])],
         """
def resume(memory, newest, last):
    if last > newest:
        return "load"
    missed = [text for number, text in memory if number > last]
    if len(missed) != newest - last:            # there must be exactly this many
        return "load"
    return missed
""", 'How many events lie between last and newest? Do you have all of them?', '<p>The solution does not look at the oldest number at all. It knows how many events the client needs, namely newest minus last, and checks that it found as many. This also covers the empty memory, which is the case after a restart of the store and the one that most first attempts get wrong. The fourth test catches those who forget the client from the future.</p>')
K.assign('online', 'm', 'Who has a green dot?',
         '<p>Write <code>online(signs, now, patience)</code>. <code>signs</code> is a list of triples <code>(second, person, device)</code> in any order. Signs from the future, with a second greater than <code>now</code>, must be ignored. A device is there if its last sign is less than <code>patience</code> seconds old. A person is online if at least one device is there. Return the sorted list of pairs <code>(person, number of devices that are there)</code>, only for people who are online.</p>',
         """
def online(signs, now, patience):
    # your code here
    return []
""", [('online([(0, "asha", "phone"), (5, "asha", "laptop"), (5, "ben", "phone")], 10, 25)', [('asha', 2), ('ben', 1)]), ('online([(0, "asha", "phone"), (20, "asha", "laptop"), (5, "ben", "phone")], 30, 25)', [('asha', 1)]),
      ('online([(20, "ben", "phone"), (0, "ben", "phone")], 30, 25)', [('ben', 1)]), ('online([(50, "ben", "phone")], 30, 25)', []), ('online([], 30, 25)', [])],
         """
def online(signs, now, patience):
    last = {}
    for second, person, device in signs:
        if second <= now:
            key = (person, device)
            last[key] = max(second, last.get(key, second))
    count = {}
    for (person, device), second in last.items():
        if now - second < patience:
            count[person] = count.get(person, 0) + 1
    return sorted(count.items())
""", 'First find the last sign of each device, then count the devices of each person.', '<p>The third test gives the signs in the wrong order, as networks do. If you simply overwrite the last sign with whatever comes later in the list, Ben is offline. Signs from the future sound strange, but devices with a wrong clock send them, and one such sign would keep a dot green for hours. The safest way is to use the clock of the server and never the one of the device.</p>')

K.must('Choosing', 'News may be late: poll. News flows only to the client: SSE. Both sides speak often: WebSocket.')
K.must('Long polling', 'The client names what it has seen. The server looks first and then waits, under one lock. Server timeout below proxy timeout.')
K.must('SSE', 'text/event-stream, an empty line ends an event, id and Last-Event-ID, a comment about every 15 s, HTTP/2, no buffering in the proxy.')
K.must('WebSocket', '101, frames, clients mask. Check Origin, size and rights for each message. Ping and pong find dead lines.')
K.must('Gateway', 'It knows only its own lines. One subscription for each room, bounded outboxes, drain before stopping.')
K.must('Presence', 'Online = last sign younger than the patience, for at least one device. Tell only those who can see the dot.')
K.must('Resume', 'Nothing missed, send the missing ones, or load everything. Never stay silent about a hole.')
K.must('Reconnect storm', 'Random pause before the first try. Spread = clients ÷ what the weakest part takes in a second.')

T = K.topic(
    slug='sd-realtime', topic='sd-realtime', step=(1, 'Talking to clients and knowing them', 'sd-e1', 'The interfaces a backend offers, news that is pushed to clients, logins, rights between services, and many customers on one system.', 'Advanced'),
    title='Realtime: long polling, SSE, WebSockets and presence', short='Realtime', badge='6.2', minutes=140,
    lead='A server cannot call a phone, and yet a message arrives in the blink of an eye. You let a question wait, keep an HTTP answer open for ever, speak the WebSocket protocol byte by byte, connect two gateways through a real Redis, build the green dot, and bring back a client that was in a tunnel without losing a message.',
    desc='realtime, polling, long polling, server-sent events, SSE, EventSource, Last-Event-ID, WebSocket, RFC 6455, handshake, frame, masking, Origin, heartbeat, connection gateway, pub/sub, fan-out, slow consumer, draining, presence, resume, sequence number, reconnect storm, jitter',
    summary='Long polling, server-sent events and WebSockets by hand, connection gateways over Redis, presence with heartbeats, and resuming with sequence numbers.',
    keywords=['realtime', 'WebSocket', 'SSE', 'long polling', 'presence', 'connection gateway', 'pub/sub', 'heartbeat', 'resume', 'fan-out', 'reconnect storm'],
    recap='<p>Keep one line open, number everything you send, forgive short silences, and never let everybody come back at once.</p>',
    added='2026-12-25')
