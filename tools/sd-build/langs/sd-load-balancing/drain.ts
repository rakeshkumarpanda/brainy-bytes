//@note Node.js runs all eight users in one thread. They take turns at each await, so the counters need no lock. The times are in milliseconds, and the 0.3 seconds of the text are the number 300 here.
// A release: server B is replaced while eight users keep sending requests that take 50 ms each.
// First B is simply switched off. Then it is drained: no new requests, finish the old ones, stop.
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const BASE = Number(process.env.SD_HTTP_PORT ?? "8601");
const A = BASE + 100, B = BASE + 200;

async function start(port: number): Promise<http.Server> {
  const server = http.createServer(async (request, response) => {
    await sleep(50);
    response.end("ok");
  });
  await once(server.listen(port, "127.0.0.1"), "listening");
  return server;
}

function switchOff(server: http.Server): void {
  server.close();
  //@ The process is gone. Every open connection breaks, also those that still wait for an answer.
  server.closeAllConnections();
}

async function release(polite: boolean): Promise<{ ok: number; failed: number }> {
  const serverA = await start(A), serverB = await start(B);
  let pool = [A, B];                                   // where the balancer sends new requests
  const openOn = { [A]: 0, [B]: 0 };
  const result = { ok: 0, failed: 0 };
  const stop = Date.now() + 1500;

  async function user(n: number): Promise<void> {
    for (let i = n; Date.now() < stop; i++) {
      //@ The balancer picks a server from the pool, in turn.
      const port = pool[i % pool.length];
      openOn[port] += 1;
      try {
        const answer = await fetch(`http://127.0.0.1:${port}/`, { headers: { connection: "close" } });
        await answer.text();
        result.ok += 1;
      } catch {
        //@ A refused or broken connection is a failed request for the user.
        result.failed += 1;
        await sleep(50);
      }
      openOn[port] -= 1;
    }
  }

  const users = [0, 1, 2, 3, 4, 5, 6, 7].map(user);    // all eight start now
  await sleep(400);
  if (polite) {
    //@ Step 1 of the polite way: leave the pool, so no new request comes.
    pool = [A];
    //@ Step 2: wait until nothing is open on B.
    while (openOn[B] > 0) await sleep(5);
  }
  //@ Step 3: now it can stop.
  switchOff(serverB);
  if (!polite) {
    //@ The rude way: the pool is corrected only after the checks have noticed.
    await sleep(300);                                  // the health check needs a moment to notice
    pool = [A];
  }
  await Promise.all(users);
  switchOff(serverA);
  return result;
}

for (const polite of [false, true]) {
  const r = await release(polite);
  const about = Math.round((r.ok + r.failed) / 10) * 10;
  console.log(polite ? "drained first" : "switched off ", "-> failed requests:", r.failed || "none", "of about", about);
}
