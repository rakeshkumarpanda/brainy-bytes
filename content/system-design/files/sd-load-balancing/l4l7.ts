// 2.1 Load balancers, proxies and gateways
// Program "l4l7" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node l4l7.ts (Node.js 22.18 or newer).

// The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
import { once } from "node:events";
import http from "node:http";
import net from "node:net";
import { text } from "node:stream/consumers";

const FRONT = Number(process.env.SD_HTTP_PORT ?? "8601");
const APPS = [FRONT + 100, FRONT + 200];

function app(name: string): http.Server {
  return http.createServer((request, response) => {
    const client = request.headers["x-forwarded-for"] ?? "unknown, only the balancer";
    response.end(`${name} sees client ${client}`);
  });
}

function layer4(): net.Server {                        // decides once per connection, never reads the content
  let turn = 0;
  return net.createServer(client => {
    const server = net.connect(APPS[turn % 2], "127.0.0.1");
    turn += 1;
    client.pipe(server);
    server.pipe(client);
  });
}

function layer7(): http.Server {                       // reads each request and decides again
  let turn = 0;
  return http.createServer(async (request, response) => {
    const port = APPS[turn % 2];
    turn += 1;
    const headers = { "X-Forwarded-For": request.socket.remoteAddress };
    response.end(await get({ port, path: request.url, headers }));
  });
}

function get(options: http.RequestOptions): Promise<string> {
  return new Promise((resolve, reject) => {
    http.get({ host: "127.0.0.1", ...options }, answer => resolve(text(answer))).on("error", reject);
  });
}

async function client(title: string): Promise<void> {
  console.log(title);
  for (const n of [1, 2]) {
    const agent = new http.Agent({ keepAlive: true, maxSockets: 1 });
    for (const r of [1, 2, 3]) {
      console.log(`  connection ${n}, request ${r}: ${await get({ port: FRONT, path: "/menu", agent })}`);
    }
    agent.destroy();
  }
}

const start = (server: net.Server, port: number) => once(server.listen(port, "127.0.0.1"), "listening");

const apps = [app("A"), app("B")];
await start(apps[0], APPS[0]);
await start(apps[1], APPS[1]);

const listener = layer4();
await start(listener, FRONT);
await client("layer 4 balancer");
listener.close();
await once(listener, "close");

const front = layer7();
await start(front, FRONT);
await client("layer 7 balancer");
for (const server of [front, ...apps]) server.close();
