//@note The function ask opens a connection for one question and gives null when the server does not answer. The client of Node.js would normally wait and connect again, so this is switched off here.
// The lock on five independent Redis servers, step by step, and two bad days.
import { spawn, type ChildProcess } from "node:child_process";
import { randomUUID } from "node:crypto";
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const BASE = Number(process.env.SD_HTTP_PORT ?? "8500");
const PORTS = [1, 2, 3, 4, 5].map(n => BASE + n);
const running = new Map<number, ChildProcess>();

const connect = (port: number) => createClient({
  url: `redis://127.0.0.1:${port}`,
  commandOptions: { timeout: 50 },             // a server that needs longer than 50 ms counts as dead
  socket: { connectTimeout: 50, reconnectStrategy: false },
}).on("error", () => {});                      // the caller sees the error too, as an answer that is null
type Redis = ReturnType<typeof connect>;

async function ask<T>(port: number, question: (r: Redis) => Promise<T>): Promise<T | null> {
  const r = connect(port);
  try {
    await r.connect();
    return await question(r);
  } catch {
    return null;
  } finally {
    if (r.isOpen) r.destroy();
  }
}

async function start(port: number): Promise<void> {
  running.set(port, spawn("redis-server", ["--port", String(port), "--save", "", "--loglevel", "warning"], { stdio: "ignore" }));
  while ((await ask(port, r => r.ping())) === null) await sleep(20);
}

async function stop(port: number): Promise<void> {
  running.get(port)?.kill("SIGKILL");
  running.delete(port);
  await sleep(50);
}

//@ The five steps from the documentation, one server after the other to keep it readable.
/** Steps 1 to 5: note the time, ask all, count, subtract the time that is gone, give back on failure. */
async function lock(name: string, ttl: number, unreachable: number[] = []): Promise<boolean> {
  const secret = `${name}-${randomUUID()}`, begin = performance.now();
  const got: number[] = [];
  for (const [i, port] of PORTS.entries()) {
    if (unreachable.includes(i + 1)) continue;
    const answer = await ask(port, r => r.set("room", secret, { condition: "NX", expiration: { type: "PX", value: ttl } }));
    if (answer === "OK") got.push(i + 1);
  }
  //@ What is left of the life of the lock, minus one percent and 2 ms for the drift of the clocks.
  const left = ttl - (performance.now() - begin) - (ttl * 0.01 + 2);
  if (got.length >= 3 && left > 0) {
    console.log(`   ${name} holds the lock with servers [${got.join(", ")}]`);
    return true;
  }
  for (const port of PORTS) {
    await ask(port, async r => {
      //@ Give back only what is ours. In production this check and the delete must be one step.
      if ((await r.get("room")) === secret) await r.del("room");
    });
  }
  console.log(`   ${name} gets only servers [${got.join(", ")}] and gives them back`);
  return false;
}

async function fresh(): Promise<void> {
  for (const port of PORTS) await ask(port, r => r.flushAll());
}

try {
  for (const port of PORTS) await start(port);
  console.log("a good day");
  await lock("Asha", 10_000);
  await lock("Bilal", 10_000);

  console.log("two servers are dead");
  await fresh();
  await stop(PORTS[3]);
  await stop(PORTS[4]);
  await lock("Asha", 10_000);
  await start(PORTS[3]);
  await start(PORTS[4]);

  console.log("Asha cannot reach 4 and 5, and server 3 restarts without a disk");
  await fresh();
  await lock("Asha", 10_000, [4, 5]);
  await stop(PORTS[2]);
  await start(PORTS[2]);
  await lock("Bilal", 10_000);

  console.log("the same, but server 3 stays away until every old lock is over");
  await fresh();
  //@ A short life, so that we can wait for its end.
  await lock("Asha", 1_000, [4, 5]);
  await stop(PORTS[2]);
  await lock("Bilal", 1_000);
  await sleep(1000);
  await start(PORTS[2]);
  await lock("Bilal", 1_000);
} finally {
  for (const server of running.values()) server.kill("SIGKILL");
}
