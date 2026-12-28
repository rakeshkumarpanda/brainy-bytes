//@note The module node:net gives plain connections for layer 4, and node:http gives requests for layer 7. All servers live in one process without threads. Each await gives the others a chance to work.
// The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
import { once } from "node:events";
import http from "node:http";
import net from "node:net";
import { text } from "node:stream/consumers";

const FRONT = Number(process.env.SD_HTTP_PORT ?? "8601");
const APPS = [FRONT + 100, FRONT + 200];

//@ Two app servers with the same code. Only the name is different.
function app(name: string): http.Server {
  return http.createServer((request, response) => {
    //@ The app reads the client address from a header, because the connection itself comes from the balancer.
    const client = request.headers["x-forwarded-for"] ?? "unknown, only the balancer";
    response.end(`${name} sees client ${client}`);
  });
}

function layer4(): net.Server {                        // decides once per connection, never reads the content
  let turn = 0;
  return net.createServer(client => {
    //@ One decision for each connection: the first goes to A, the second to B.
    const server = net.connect(APPS[turn % 2], "127.0.0.1");
    turn += 1;
    //@ The heart of layer 4: copy the bytes in both directions, look at nothing.
    client.pipe(server);
    server.pipe(client);
  });
}

function layer7(): http.Server {                       // reads each request and decides again
  let turn = 0;
  //@ The layer 7 balancer is itself a web server for the client.
  return http.createServer(async (request, response) => {
    //@ The balancer changes server on every request.
    const port = APPS[turn % 2];
    turn += 1;
    //@ It is also a client, and it tells the app who the real client was.
    const headers = { "X-Forwarded-For": request.socket.remoteAddress };
    response.end(await get({ port, path: request.url, headers }));
  });
}

function get(options: http.RequestOptions): Promise<string> {
  return new Promise((resolve, reject) => {
    http.get({ host: "127.0.0.1", ...options }, answer => resolve(text(answer))).on("error", reject);
  });
}

//@ The same client code talks to both balancers. An agent with one socket is one connection that stays open.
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
