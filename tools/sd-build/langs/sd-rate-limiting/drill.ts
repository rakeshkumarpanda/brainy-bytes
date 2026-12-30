//@note The client for the dead Redis has a short timeout and does not connect again by itself. By default the package redis would keep the commands in a queue and wait for the server, and for a limiter that is the wrong thing.
// Two parts of the drill: fewer trips to Redis with small loans of tokens, and what happens when Redis is gone.
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const LIMIT = 1000;                                     // requests per minute for one customer

// An app server that borrows tokens in packets and spends them from its own memory.
class Server {
  packet: number;
  mine: number;
  trips: number;

  constructor(packet: number) {
    this.packet = packet;
    this.mine = 0;
    this.trips = 0;
  }

  async allow(customer: string): Promise<boolean> {
    if (this.mine === 0) {
      this.trips += 1;
      //@ Take a whole packet in one step.
      const taken = await r.incrBy(`minute:${this.packet}:${customer}`, this.packet);
      //@ Near the limit only a part of the packet is really free.
      this.mine = Math.max(0, Math.min(this.packet, LIMIT - (taken - this.packet)));
    }
    //@ The normal case: no network at all.
    if (this.mine === 0) return false;
    this.mine -= 1;
    return true;
  }
}

console.log("packet   allowed of 990   trips to Redis   tokens left unused in servers");
for (const packet of [1, 10, 100]) {
  const fleet = Array.from({ length: 8 }, () => new Server(packet));
  let allowed = 0;
  for (let i = 0; i < 990; i++) {
    if (await fleet[i % 8].allow("asha")) allowed += 1;
  }
  const trips = fleet.reduce((sum, s) => sum + s.trips, 0), left = fleet.reduce((sum, s) => sum + s.mine, 0);
  console.log(String(packet).padStart(6), ...[allowed, trips, left].map((n) => String(n).padStart(16)));
}

//@ A Redis that does not exist, with a short timeout and no retries.
const gone = createClient({ socket: { host: "127.0.0.1", port: 1, connectTimeout: 50, reconnectStrategy: false } });
gone.on("error", () => {});                             // the error is handled in guarded()

async function guarded(customer: string): Promise<[boolean, string]> {
  try {
    if (!gone.isOpen) await gone.connect();
    return [(await gone.incr(`minute:${customer}`)) <= LIMIT, "decided by Redis"];
  } catch (error) {
    //@ Any error of the limiter lets the request pass.
    return [true, `let through, ${(error as NodeJS.ErrnoException).code}`];     // fail open, and count it for the alarm
  }
}

const start = performance.now();
console.log("Redis is gone:", ...(await guarded("asha")), "  in less than 60 ms:", performance.now() - start < 60);
await r.close();
