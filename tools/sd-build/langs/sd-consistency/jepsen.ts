//@note Everything in this file runs in one thread. Each socket has its own loop with await, so the proxy carries bytes while the clients wait. A client of the package redis sends its commands over one connection in the right order.
// A tiny test in the style of Jepsen: real Redis servers, a slow line between them, and a check of the recorded history.
import { spawn } from "node:child_process";
import { once } from "node:events";
import net from "node:net";
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const BASE = Number(process.env.SD_HTTP_PORT ?? "8500");
const FIRST = BASE + 1, SECOND = BASE + 2, LINE = BASE + 3;
const line = { delay: 0, cut: false };

async function start(port: number, ...more: string[]) {
  const server = spawn("redis-server", ["--port", String(port), "--save", "", "--loglevel", "warning", ...more], { stdio: "ignore" });
  const redis = createClient({ url: `redis://127.0.0.1:${port}` });
  redis.on("error", () => {});                 // the server is not up yet, and the client tries again by itself
  await redis.connect();
  return { server, redis };
}

type Redis = Awaited<ReturnType<typeof start>>["redis"];

//@ The network that we control. A delay, or a cut that keeps the bytes back.
async function carry(from: net.Socket, to: net.Socket): Promise<void> {
  try {
    for await (const data of from) {
      await sleep(line.delay);
      while (line.cut) await sleep(10);
      to.write(data);
    }
  } catch {
    // the connection is gone, there is nothing left to carry
  }
}

const proxy = net.createServer(a => {
  const b = net.connect(FIRST, "127.0.0.1");
  carry(a, b);
  carry(b, a);
});

type Op = { who: string; kind: "read" | "write"; value: string; start: number; end: number };

//@ The search from the lesson on linearizability, a little shorter.
function linearizable(todo: Op[], value = "0"): boolean {
  if (todo.length === 0) return true;
  const firstEnd = Math.min(...todo.map(op => op.end));
  return todo.some(op => op.start <= firstEnd && (op.kind === "write" || op.value === value)
    && linearizable(todo.filter(o => o !== op), op.value));
}

async function test(name: string, readFrom: [Redis, Redis], pause: number): Promise<void> {
  await first.set("x", "0");
  //@ Both servers begin with the same value.
  await first.wait(1, 3000);
  const history: Op[] = [];
  const begin = performance.now();

  type Step = [wait: number, server: Redis, write?: string];
  async function client(who: string, steps: Step[]): Promise<void> {
    for (const [wait, server, write] of steps) {
      await sleep(wait);
      //@ The bar of an operation: from here until the answer is there.
      const t = performance.now();
      if (write) await server.set("x", write);
      const value = write ?? (await server.get("x")) ?? "nothing";
      history.push({ who, kind: write ? "write" : "read", value, start: Math.round(t - begin), end: Math.round(performance.now() - begin) });
    }
  }

  await Promise.all([
    client("writer", [[50, first, "1"], [300, first, "2"]]),
    client("reader", [[100, readFrom[0]], [pause, readFrom[1]], [500, readFrom[1]]]),
  ]);
  const told = history.toSorted((a, b) => a.start - b.start).map(op => `${op.who} ${op.kind}s ${op.value}`);
  console.log(`${name}: ${told.join(", ")}`);
  console.log("   linearizable:", linearizable(history));
}

const { server: p1, redis: first } = await start(FIRST);
await once(proxy.listen(LINE, "127.0.0.1"), "listening");
const { server: p2, redis: second } = await start(SECOND, "--replicaof", "127.0.0.1", String(LINE), "--repl-diskless-sync-delay", "0");
while (!(await second.info("replication")).includes("master_link_status:up")) await sleep(50);
try {
  line.delay = 150;
  await test("all reads from the primary ", [first, first], 50);
  await test("reads from both servers    ", [first, second], 50);

  await first.set("n", "0");
  await first.wait(1, 3000);
  line.cut = true;                             // the line breaks, and the primary goes on confirming
  let confirmed = 0;
  for (let n = 1; n <= 10; n++) if (await first.rPush("orders", String(n))) confirmed += 1;
  //@ The failover. The old primary is not asked, because nobody can reach it.
  await second.sendCommand(["REPLICAOF", "NO", "ONE"]);    // an operator, or a watchman, makes the replica the new primary
  const kept = await second.lRange("orders", 0, -1);
  console.log(`failover during a cut: ${confirmed} orders confirmed, ${kept.length} on the new primary`);
} finally {
  line.cut = false;
  proxy.close();
  first.destroy();
  second.destroy();
  p1.kill();
  p2.kill();
}
