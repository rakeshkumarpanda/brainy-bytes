//@note Both app servers run in one Node.js process here, on two ports. Each has a Map of its own, so nothing is shared between them. In production they are two processes on two machines.
// Two app servers, six users, one crash. First the sessions live in the memory of each server, then in Redis.
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import http from "node:http";
import { createClient } from "redis";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const PORTS = [PORT, PORT + 100];
const store = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await store.connect();

async function appServer(port: number, shared: boolean): Promise<http.Server> {
  //@ Each server has a private Map. It dies with the server.
  const memory = new Map<string, string>();
  const server = http.createServer(async (request, response) => {
    const [, what, value] = request.url!.split("/");
    if (what === "login") {                             // value is the user name
      const session = randomUUID();
      if (shared) {
        //@ With a shared store the note goes to Redis and expires after 1,800 seconds, which is 30 minutes.
        await store.set("session:" + session, value, { expiration: { type: "EX", value: 1800 } });
      } else {
        memory.set(session, value);
      }
      response.end(session);
      return;
    }
    //@ A request with a session id: look in Redis or in the private memory.
    const user = shared ? await store.get("session:" + value) : memory.get(value);
    response.writeHead(user ? 200 : 401).end(user ?? "please log in");
  });
  await once(server.listen(port, "127.0.0.1"), "listening");
  return server;
}

function crash(server: http.Server): void {
  server.close();
  server.closeAllConnections();
}

async function ask(port: number, path: string): Promise<{ status: number; text: string }> {
  // without the header fetch would keep the connection and use it again after the server is gone
  const answer = await fetch(`http://127.0.0.1:${port}${path}`, { headers: { connection: "close" } });
  return { status: answer.status, text: await answer.text() };
}

for (const shared of [false, true]) {
  console.log("sessions in", shared ? "Redis, shared by all servers" : "the memory of each server");
  const servers = new Map<number, http.Server>();
  //@ Two servers on two ports, both with the same code.
  for (const port of PORTS) servers.set(port, await appServer(port, shared));
  const users: { name: string; home: number; session: string }[] = [];
  for (const [i, name] of ["asha", "bilal", "chen", "dina", "emil", "farah"].entries()) {
    //@ The load balancer takes turns.
    const home = PORTS[i % 2];
    users.push({ name, home, session: (await ask(home, "/login/" + name)).text });
  }
  //@ The crash: the server stops and its memory is gone.
  crash(servers.get(PORTS[1])!);
  servers.delete(PORTS[1]);
  let out = 0;
  for (const { name, home, session } of users) {
    //@ Users of the dead server are sent to one that is alive.
    const port = servers.has(home) ? home : PORTS[0];
    const { status, text } = await ask(port, "/me/" + session);
    if (status !== 200) out += 1;
    console.log(`  ${name.padEnd(6)} ${port !== home ? "moved" : "stays"}  -> ${status} ${text}`);
  }
  console.log(`  logged out by the crash: ${out} of ${users.length}`);
  for (const server of servers.values()) crash(server);
}
await store.close();
