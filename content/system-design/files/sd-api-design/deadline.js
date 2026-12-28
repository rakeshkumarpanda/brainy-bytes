// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "deadline" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install @grpc/grpc-js @grpc/proto-loader.
// Run it with node deadline.js (Node.js 22 or newer).

// Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
import * as grpc from "@grpc/grpc-js";
import * as protoLoader from "@grpc/proto-loader";
import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

const contract = path.join(await mkdtemp(path.join(tmpdir(), "shop-")), "shop.proto");
await writeFile(contract, `
syntax = "proto3";
package shop;
message StockRequest { int32 product = 1; }
message StockReply { int32 pieces = 1; }
service Stock { rpc Check (StockRequest) returns (StockReply); }
`);
const { shop } = grpc.loadPackageDefinition(await protoLoader.load(contract)) ;
const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
let log = [];

const say = (who, text) => log.push(`${who.padEnd(9)} ${text}`);
const about = (ms) => `about ${(ms / 1000).toFixed(1)} s`;
const timeLeft = (call) => Number(call.getDeadline()) - Date.now();

function check(client, product, deadline) {      // the callback becomes a promise
  return new Promise((resolve, reject) => {
    client.makeUnaryRequest("/shop.Stock/Check", shop.Stock.service.Check.requestSerialize, shop.Stock.service.Check.responseDeserialize,
      { product }, { deadline }, (error, reply) => (error ? reject(error) : resolve(reply )));
  });
}

async function warehouse(call) {              // the last one: slow work in five pieces
  const left = timeLeft(call);
  say("warehouse", left === Infinity ? "has no deadline at all" : `has ${about(left)} left`);
  for (let piece = 1; piece <= 5; piece++) {
    if (call.cancelled) {                                               // nobody waits any more
      say("warehouse", `stops before piece ${piece} of 5, the caller is gone`);
      return { pieces: 0 };
    }
    await sleep(200);
  }
  say("warehouse", "did all 5 pieces");
  return { pieces: 7 };
}

function middle(client, passesOn) {               // calls the warehouse, passes the deadline on or forgets it
  return async (call) => {
    await sleep(200);                                                   // its own work
    say("middle", `has ${about(timeLeft(call))} left`);
    return check(client, call.request.product, passesOn ? Number(call.getDeadline()) : undefined);
  };
}

async function serve(handler, port) {
  const server = new grpc.Server();
  server.addService(shop.Stock.service, {
    Check(call, answer) {
      handler(call).then((reply) => answer(null, reply), (error) => answer(error));
    },
  });
  await new Promise((resolve, reject) => {
    server.bindAsync(`127.0.0.1:${port}`, grpc.ServerCredentials.createInsecure(), (error) => (error ? reject(error) : resolve()));
  });
  return [server, new shop.Stock(`127.0.0.1:${port}`, grpc.credentials.createInsecure())];
}

const [warehouseServer, toWarehouse] = await serve(warehouse, PORT);
const [politeServer, toPolite] = await serve(middle(toWarehouse, true), PORT + 1);
const [carelessServer, toCareless] = await serve(middle(toWarehouse, false), PORT + 2);

const cases = [
  ["deadline 2 s, passed on", toPolite, 2000],
  ["deadline 0.7 s, passed on", toPolite, 700],
  ["deadline 0.7 s, forgotten on the way", toCareless, 700],
];
for (const [name, client, ms] of cases) {
  log = [];
  console.log(name);
  const start = performance.now();
  try {
    say("client", `gets ${(await check(client, 5, Date.now() + ms)).pieces} pieces`);
  } catch (error) {
    say("client", `gets ${grpc.status[(error ).code]} after ${about(performance.now() - start)}`);
  }
  await sleep(1200);                                                    // let the servers finish what they do
  console.log("  " + log.join("\n  "));
}

const wire = shop.Stock.service.Check.requestSerialize({ product: 5 });
const json = JSON.stringify({ product: 5 });
console.log("the request on the wire:", wire.toString("hex").replace(/..(?=.)/g, "$& "), `(${wire.length} bytes), as JSON`, json, `(${json.length} bytes)`);
for (const client of [toWarehouse, toPolite, toCareless]) client.close();
for (const server of [warehouseServer, politeServer, carelessServer]) server.forceShutdown();
