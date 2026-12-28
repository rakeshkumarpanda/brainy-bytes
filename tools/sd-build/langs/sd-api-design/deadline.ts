//@note The library is @grpc/grpc-js. proto-loader reads the contract while the program runs and makes the client and the server from it. A handler asks call.cancelled whether anybody is still waiting.
// Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
import * as grpc from "@grpc/grpc-js";
import * as protoLoader from "@grpc/proto-loader";
import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

type StockRequest = { product: number };
type StockReply = { pieces: number };
type Call = grpc.ServerUnaryCall<StockRequest, StockReply>;

const contract = path.join(await mkdtemp(path.join(tmpdir(), "shop-")), "shop.proto");
await writeFile(contract, `
syntax = "proto3";
package shop;
message StockRequest { int32 product = 1; }
message StockReply   { int32 pieces = 1; }
service Stock { rpc Check (StockRequest) returns (StockReply); }
`);
//@ Reads the contract and makes the client and the description of the service.
const { shop } = grpc.loadPackageDefinition(await protoLoader.load(contract)) as unknown as { shop: { Stock: grpc.ServiceClientConstructor } };
const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
let log: string[] = [];

const say = (who: string, text: string) => log.push(`${who.padEnd(9)} ${text}`);
const about = (ms: number) => `about ${(ms / 1000).toFixed(1)} s`;
//@ The library keeps the deadline as a moment in time. Without one it is Infinity.
const timeLeft = (call: Call) => Number(call.getDeadline()) - Date.now();

function check(client: grpc.Client, product: number, deadline?: number): Promise<StockReply> {      // the callback becomes a promise
  return new Promise((resolve, reject) => {
    client.makeUnaryRequest("/shop.Stock/Check", shop.Stock.service.Check.requestSerialize, shop.Stock.service.Check.responseDeserialize,
      { product }, { deadline }, (error, reply) => (error ? reject(error) : resolve(reply as StockReply)));
  });
}

async function warehouse(call: Call): Promise<StockReply> {              // the last one: slow work in five pieces
  const left = timeLeft(call);
  //@ Without a deadline the remaining time has no end.
  say("warehouse", left === Infinity ? "has no deadline at all" : `has ${about(left)} left`);
  for (let piece = 1; piece <= 5; piece++) {
    //@ The server asks before each piece whether anybody is still waiting.
    if (call.cancelled) {                                               // nobody waits any more
      say("warehouse", `stops before piece ${piece} of 5, the caller is gone`);
      return { pieces: 0 };
    }
    await sleep(200);
  }
  say("warehouse", "did all 5 pieces");
  return { pieces: 7 };
}

function middle(client: grpc.Client, passesOn: boolean) {               // calls the warehouse, passes the deadline on or forgets it
  return async (call: Call): Promise<StockReply> => {
    await sleep(200);                                                   // its own work
    //@ gRPC has already subtracted the time that is gone.
    say("middle", `has ${about(timeLeft(call))} left`);
    //@ Pass on the rest, or forget it.
    return check(client, call.request.product, passesOn ? Number(call.getDeadline()) : undefined);
  };
}

async function serve(handler: (call: Call) => Promise<StockReply>, port: number): Promise<[grpc.Server, grpc.Client]> {
  const server = new grpc.Server();
  server.addService(shop.Stock.service, {
    Check(call: Call, answer: grpc.sendUnaryData<StockReply>) {
      handler(call).then((reply) => answer(null, reply), (error) => answer(error));
    },
  });
  await new Promise<void>((resolve, reject) => {
    server.bindAsync(`127.0.0.1:${port}`, grpc.ServerCredentials.createInsecure(), (error) => (error ? reject(error) : resolve()));
  });
  return [server, new shop.Stock(`127.0.0.1:${port}`, grpc.credentials.createInsecure())];
}

const [warehouseServer, toWarehouse] = await serve(warehouse, PORT);
const [politeServer, toPolite] = await serve(middle(toWarehouse, true), PORT + 1);
const [carelessServer, toCareless] = await serve(middle(toWarehouse, false), PORT + 2);

const cases: [string, grpc.Client, number][] = [
  ["deadline 2 s, passed on", toPolite, 2000],
  ["deadline 0.7 s, passed on", toPolite, 700],
  ["deadline 0.7 s, forgotten on the way", toCareless, 700],
];
for (const [name, client, ms] of cases) {
  log = [];
  console.log(name);
  const start = performance.now();
  try {
    //@ The deadline of the whole journey.
    say("client", `gets ${(await check(client, 5, Date.now() + ms)).pieces} pieces`);
  } catch (error) {
    say("client", `gets ${grpc.status[(error as grpc.ServiceError).code]} after ${about(performance.now() - start)}`);
  }
  await sleep(1200);                                                    // let the servers finish what they do
  console.log("  " + log.join("\n  "));
}

const wire: Buffer = shop.Stock.service.Check.requestSerialize({ product: 5 });
const json = JSON.stringify({ product: 5 });
console.log("the request on the wire:", wire.toString("hex").replace(/..(?=.)/g, "$& "), `(${wire.length} bytes), as JSON`, json, `(${json.length} bytes)`);
for (const client of [toWarehouse, toPolite, toCareless]) client.close();
for (const server of [warehouseServer, politeServer, carelessServer]) server.forceShutdown();
