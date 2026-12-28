# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Program "gate.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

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
