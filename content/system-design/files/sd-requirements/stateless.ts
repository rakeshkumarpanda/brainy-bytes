// 1.4 Requirements, availability and scalability
// Program "stateless" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node stateless.ts (Node.js 22.18 or newer).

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
  const memory = new Map<string, string>();
  const server = http.createServer(async (request, response) => {
    const [, what, value] = request.url!.split("/");
    if (what === "login") {                             // value is the user name
      const session = randomUUID();
      if (shared) {
        await store.set("session:" + session, value, { expiration: { type: "EX", value: 1800 } });
      } else {
        memory.set(session, value);
      }
      response.end(session);
      return;
    }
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
  for (const port of PORTS) servers.set(port, await appServer(port, shared));
  const users: { name: string; home: number; session: string }[] = [];
  for (const [i, name] of ["asha", "bilal", "chen", "dina", "emil", "farah"].entries()) {
    const home = PORTS[i % 2];
    users.push({ name, home, session: (await ask(home, "/login/" + name)).text });
  }
  crash(servers.get(PORTS[1])!);
  servers.delete(PORTS[1]);
  let out = 0;
  for (const { name, home, session } of users) {
    const port = servers.has(home) ? home : PORTS[0];
    const { status, text } = await ask(port, "/me/" + session);
    if (status !== 200) out += 1;
    console.log(`  ${name.padEnd(6)} ${port !== home ? "moved" : "stays"}  -> ${status} ${text}`);
  }
  console.log(`  logged out by the crash: ${out} of ${users.length}`);
  for (const server of servers.values()) crash(server);
}
await store.close();
