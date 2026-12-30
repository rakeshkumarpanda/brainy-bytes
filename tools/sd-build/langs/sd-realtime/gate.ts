//@note An outbox is a simple array with a limit. A connection of the package redis that listens cannot send other commands, so every gateway has a second one for it.
// Two gateways, four people, one Redis between them. A message must find people who are connected somewhere else.
import { createClient } from "redis";
import { setTimeout as sleep } from "node:timers/promises";

const url = process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0";

/** Stands for one open WebSocket. inbox is what the gateway still has to send on this line. */
class Person {
  readonly name: string;
  readonly room: string;
  readonly slow: boolean;
  readonly inbox: string[] = [];
  readonly got: string[] = [];
  open = true;
  busy = false;

  constructor(name: string, room: string, slow = false) {
    this.name = name;
    this.room = room;
    this.slow = slow;
  }

  accept(data: string): boolean {
    //@ The limit for each line. Without it, one slow phone could fill the memory of the whole gateway.
    if (this.inbox.length >= 3) return false;
    this.inbox.push(data);
    if (!this.busy) void this.deliver();
    return true;
  }

  async deliver(): Promise<void> {
    this.busy = true;
    while (this.inbox.length > 0) {
      this.got.push(JSON.parse(this.inbox.shift()!).text);
      await sleep(this.slow ? 60_000 : 0, undefined, { ref: false });      // ref false: the program may end during this wait
    }
    this.busy = false;
  }
}

class Gateway {
  readonly rooms = new Map<string, Person[]>();
  readonly redis = createClient({ url });
  readonly bus = createClient({ url });
  heard = 0;

  async start(): Promise<this> {
    await Promise.all([this.redis.connect(), this.bus.connect()]);
    return this;
  }

  async join(person: Person): Promise<void> {
    const people = this.rooms.get(person.room);
    if (people) {
      people.push(person);
      return;
    }
    this.rooms.set(person.room, [person]);                  // the first one of this room on this gateway
    //@ Only once for each room, not for each person.
    await this.bus.subscribe("room:" + person.room, (data) => this.hear(person.room, data));
  }

  say(who: Person, text: string): Promise<number> {         // any gateway can accept a message
    //@ Redis answers with the number of gateways that got a copy.
    return this.redis.publish("room:" + who.room, JSON.stringify({ from: who.name, text }));
  }

  hear(room: string, data: string): void {
    this.heard += 1;
    for (const person of this.rooms.get(room) ?? []) {
      //@ The decision about slow clients: close the line. The client will come back and ask for what it missed.
      if (!person.accept(data)) person.open = false;        // this line cannot keep up
    }
  }

  async stop(): Promise<void> {
    await Promise.all([this.redis.close(), this.bus.close()]);
  }
}

const one = await new Gateway().start(), two = await new Gateway().start();
const asha = new Person("Asha", "tea"), ben = new Person("Ben", "tea");
const carl = new Person("Carl", "tea", true), dev = new Person("Dev", "chess");
await one.join(asha);
await two.join(ben);
await two.join(carl);
await one.join(dev);
console.log("Asha says hello in room tea, gateways that listen there:", await one.say(asha, "hello"));
console.log("Dev says check in room chess, gateways that listen there:", await one.say(dev, "check"));
await sleep(200);
console.log("gateway 1 heard", one.heard, "messages, gateway 2 heard", two.heard);
for (let i = 1; i < 6; i++) {
  await one.say(asha, `message ${i}`);
  await sleep(20);
}
await sleep(200);
for (const p of [asha, ben, carl, dev]) {
  console.log(`${p.name.padEnd(5)} ${p.open ? "open  " : "CLOSED"} got [${p.got.join(", ")}]`);
}
await one.stop();
await two.stop();
