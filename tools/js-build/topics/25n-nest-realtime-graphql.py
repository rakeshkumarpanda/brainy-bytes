# Chapter: open lines and GraphQL in NestJS 12. Server-sent events with resume, a WebSocket gateway on ws with rooms and a
# lock at the door, several servers with Redis, dead lines, then GraphQL code first with Apollo, DataLoader and a budget.
# Every program is compiled and run. Widgets: assets/nodeviz3.js (ndpoll, ndresume, ndrooms, ndloader, ndbudget).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}
CODES['setup'] = show(r'''
npm install @nestjs/websockets@12.7.6 @nestjs/platform-ws@12.7.6 ws@8.23.4 ioredis@6.2.0
npm install @nestjs/graphql@14.3.0 @nestjs/apollo@14.3.0 @apollo/server@5.5.5 @as-integrations/express5@1.1.2
npm install graphql@16.15.0 dataloader@2.2.3 graphql-ws@6.4.3
npm install --save-dev @types/ws@8.18.2

# try a stream by hand, -N shows every line at once (in PowerShell write curl.exe)
curl -N http://localhost:3000/orders/7/stream
''', 'The packages for this chapter', lang='bash', note='The same commands work on Windows, macOS and Linux',
    result='The PostgreSQL and the Redis are the ones from the last chapters. Nothing else has to be installed.')

CODES['poll'] = nest({'src/orders.controller.ts': r'''
import { Controller, Get, type MessageEvent, Param, Post, Sse } from "@nestjs/common";
import { concat, filter, map, type Observable, of, Subject } from "rxjs";

@Controller("orders")
export class OrdersController {
  private readonly states = new Map([["7", "cooking"]]);
  private readonly changes = new Subject<{ id: string; state: string }>();   // a bell inside of this process
  asked = 0;

  @Get(":id") state(@Param("id") id: string) { this.asked++; return { state: this.states.get(id) }; }

  @Sse(":id/stream") stream(@Param("id") id: string): Observable<MessageEvent> {
    const now = of(this.states.get(id)!);                                    // first how it is now
    const later = this.changes.pipe(filter(c => c.id === id), map(c => c.state));   // then every change
    return concat(now, later).pipe(map(state => ({ type: "state", data: { state } })));
  }

  @Post(":id/ready") ready(@Param("id") id: string) {
    this.states.set(id, "ready");
    this.changes.next({ id, state: "ready" });
    return { asked: this.asked };
  }
}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { OrdersController } from "./orders.controller.js";

@Module({ controllers: [OrdersController] })
class AppModule {}
const app = await NestFactory.create(AppModule);
await app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
const base = process.env.BASE + "/orders/7", sleep = ms => new Promise(done => setTimeout(done, ms));
let readyAt;
const late = () => `${Math.round((Date.now() - readyAt) / 100) / 10} s late`;

const poller = (async () => {
  for (let n = 1; ; n++) {
    const { state } = await (await fetch(base)).json();
    if (state === "ready") return console.log(`asking every second: ${n} questions, ${n - 1} for nothing, ${late()}`);
    await sleep(1000);
  }
})();
const listener = (async () => {
  const res = await fetch(base + "/stream");
  console.log("the stream is open:", res.status, res.headers.get("content-type"));
  let text = "";
  for await (const piece of res.body.pipeThrough(new TextDecoderStream())) {
    text += piece;
    if (text.includes("ready")) break;                                       // leaving the loop closes the line
  }
  console.log(`listening: 1 question, 0 for nothing, ${late()}`);
  console.log(text.trim().replace(/^/gm, "  | "));
})();
await sleep(3400);
readyAt = Date.now();
await fetch(base + "/ready", { method: "POST" });
await listener; await poller;
'''}, 'Asking every second, and listening', client='node client.mjs', show=['src/orders.controller.ts', 'client.mjs'])

CODES['resume'] = nest({'src/orders.controller.ts': r'''
import { Controller, Headers, type MessageEvent, Param, Post, Sse } from "@nestjs/common";
import { concat, from, map, type Observable, Subject, take } from "rxjs";

interface Change { id: number; dish: string }

@Controller("kitchen")
export class KitchenController {
  private readonly log: Change[] = [];                                       // in a real service this is a table
  private readonly changes = new Subject<Change>();

  @Post("done/:dish") done(@Param("dish") dish: string) {
    const change = { id: this.log.length + 1, dish };
    this.log.push(change);
    this.changes.next(change);
    return change;
  }
  @Sse("forgetful") forgetful() { return this.send(this.changes); }

  @Sse("careful") careful(@Headers("last-event-id") last?: string) {
    const missed = last ? this.log.filter(c => c.id > Number(last)) : [];    // everything after the last one he has seen
    return this.send(concat(from(missed), this.changes));
  }
  private send(changes: Observable<Change>): Observable<MessageEvent> {
    return changes.pipe(
      take(2),                                                               // the line breaks after two events
      map(c => ({ id: String(c.id), data: c.dish, retry: 500 })),            // come back after half a second
    );
  }
}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { KitchenController } from "./orders.controller.js";

@Module({ controllers: [KitchenController] })
class AppModule {}
const app = await NestFactory.create(AppModule);
await app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
const sleep = ms => new Promise(done => setTimeout(done, ms));
const done = dish => fetch(`${process.env.BASE}/kitchen/done/${dish}`, { method: "POST" });

for (const way of ["forgetful", "careful"]) {
  console.log("---", way);
  const screen = new EventSource(`${process.env.BASE}/kitchen/${way}`);      // the class that every browser has
  screen.onmessage = e => console.log(`event ${e.lastEventId}: ${e.data}`);
  screen.onerror = () => console.log("line broken, the screen tries again by itself");
  await sleep(300);
  await done("Idli"); await done("Vada");
  await sleep(100);
  await done("Dosa");                                                        // nobody is listening at this moment
  await sleep(900);
  await done("Tea");
  await sleep(200);
  screen.close();
}
'''}, 'A screen that loses its line', client='node --experimental-eventsource --no-warnings client.mjs',
    show=['src/orders.controller.ts', 'client.mjs'])

TICKETS = r'''
import { randomUUID } from "node:crypto";
import type { IncomingMessage } from "node:http";

export interface User { id: number; name: string; role: "guest" | "kitchen" }
const open = new Map<string, { user: User; until: number }>();
export const ORIGINS = ["https://menu.test"];                                // the pages that may open a line

export function newTicket(user: User) {                                      // asked for with the normal token over HTTP
  const ticket = randomUUID();
  open.set(ticket, { user, until: Date.now() + 30_000 });
  return ticket;
}
export function verifyClient({ req, origin }: { req: IncomingMessage & { user?: User }; origin: string }) {
  const ticket = new URL(req.url!, "http://x").searchParams.get("ticket") ?? "";
  const found = open.get(ticket);
  open.delete(ticket);                                                       // good for one line only
  if (!ORIGINS.includes(origin) || !found || found.until < Date.now()) return false;
  req.user = found.user;
  return true;                                                               // false answers 401, and no line is opened
}
'''
CODES['room'] = nest({'src/tickets.ts': TICKETS, 'src/live.gateway.ts': r'''
import { type OnGatewayConnection, type OnGatewayDisconnect, ConnectedSocket, MessageBody, SubscribeMessage, WebSocketGateway, WsException } from "@nestjs/websockets";
import type { IncomingMessage } from "node:http";
import type { WebSocket } from "ws";
import { z } from "zod";
import { type User, verifyClient } from "./tickets.js";

const Join = z.object({ order: z.int().positive() });
const OWNER: Record<number, number> = { 1: 7, 2: 12 };                       // order 1 belongs to Ravi

@WebSocketGateway({ path: "/live", verifyClient })
export class LiveGateway implements OnGatewayConnection, OnGatewayDisconnect {
  private readonly users = new Map<WebSocket, User>();
  private readonly rooms = new Map<string, Set<WebSocket>>();

  handleConnection(client: WebSocket, req: IncomingMessage & { user: User }) { this.users.set(client, req.user); }

  handleDisconnect(client: WebSocket) {                                      // without this, the rooms fill up with the dead
    this.users.delete(client);
    for (const [name, room] of this.rooms) if (room.delete(client) && room.size === 0) this.rooms.delete(name);
  }

  @SubscribeMessage("join") join(@ConnectedSocket() client: WebSocket, @MessageBody() body: unknown) {
    const parsed = Join.safeParse(body);
    if (!parsed.success) throw new WsException("order must be a positive number");
    const user = this.users.get(client)!, { order } = parsed.data;
    if (user.role !== "kitchen" && OWNER[order] !== user.id) throw new WsException("this is not your order");
    const name = `order:${order}`;
    this.rooms.set(name, (this.rooms.get(name) ?? new Set()).add(client));
    return { event: "joined", data: name };
  }

  tell(room: string, event: string, data: unknown) {
    const text = JSON.stringify({ event, data });                            // made once, sent many times
    for (const client of this.rooms.get(room) ?? []) if (client.readyState === client.OPEN) client.send(text);
  }
}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { Controller, Module, Param, ParseIntPipe, Post } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { WsAdapter } from "@nestjs/platform-ws";
import { LiveGateway } from "./live.gateway.js";
import { newTicket, type User } from "./tickets.js";

const PEOPLE: Record<string, User> = { ravi: { id: 7, name: "Ravi", role: "guest" }, meena: { id: 9, name: "Meena", role: "kitchen" } };

@Controller()
class AppController {
  constructor(private readonly live: LiveGateway) {}
  @Post("ticket/:who") ticket(@Param("who") who: string) { return { ticket: newTicket(PEOPLE[who]!) }; }   // stands for a login
  @Post("orders/:id/ready") ready(@Param("id", ParseIntPipe) id: number) {
    this.live.tell(`order:${id}`, "state", { order: id, state: "ready" });
  }
}
@Module({ controllers: [AppController], providers: [LiveGateway] })
class AppModule {}
const app = await NestFactory.create(AppModule);
app.useWebSocketAdapter(new WsAdapter(app));
await app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { WebSocket } from "ws";                                              // like the one in the browser, but it can set the origin

const base = process.env.BASE, sleep = ms => new Promise(done => setTimeout(done, ms));
const post = async path => (await fetch(base + path, { method: "POST" })).text();
const ticket = async who => JSON.parse(await post("/ticket/" + who)).ticket;

async function line(name, ticket, origin = "https://menu.test") {
  const ws = new WebSocket(`${base.replace("http", "ws")}/live?ticket=${ticket}`, { origin });
  ws.on("message", text => console.log(`  ${name} hears`, String(text)));
  const how = await new Promise(done => ws.on("open", () => done("open")).on("error", e => done(e.message)));
  console.log(`${name}: ${how}`);
  return (event, data) => { ws.send(JSON.stringify({ event, data })); return sleep(50); };
}
await line("a stranger", "guessed");
await line("Ravi on a strange page", await ticket("ravi"), "https://free-prizes.test");
const used = await ticket("ravi");
const ravi = await line("Ravi", used);
await line("the same ticket again", used);
const meena = await line("Meena", await ticket("meena"));

await ravi("join", { order: 1 });
await ravi("join", { order: 2 });
await ravi("join", { order: "all" });
await meena("join", { order: 2 });
console.log("order 1 is ready"); await post("/orders/1/ready"); await sleep(50);
console.log("order 2 is ready"); await post("/orders/2/ready"); await sleep(50);
process.exit(0);
'''}, 'A door with a lock, and two rooms', client='node client.mjs', show=['src/tickets.ts', 'src/live.gateway.ts', 'client.mjs'])

CODES['gate'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { WsAdapter } from "@nestjs/platform-ws";
import { type OnGatewayConnection, SubscribeMessage, WebSocketGateway } from "@nestjs/websockets";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { WebSocket } from "ws";

@WebSocketGateway({ path: "/live" })
class LateLock implements OnGatewayConnection {
  async handleConnection(client: WebSocket) {
    await sleep(100);                                                        // asks the database who this is
    console.log("server: this is a stranger, close the line");
    client.close(4401, "please log in");
  }
  @SubscribeMessage("takings") takings() {
    console.log("server: somebody asks for the takings, here they are");
    return { event: "takings", data: 48200 };
  }
}
@Module({ providers: [LateLock] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
app.useWebSocketAdapter(new WsAdapter(app));
await app.listen(0);

const stranger = new WebSocket((await app.getUrl()).replace("http", "ws").replace("[::1]", "localhost") + "/live");
stranger.on("message", text => console.log("stranger:", String(text)));
await once(stranger, "open");
stranger.send(JSON.stringify({ event: "takings" }));
const [code, reason] = await once(stranger, "close");
console.log("stranger: the line was closed,", code, String(reason));
await app.close();
'''}, 'A lock that comes too late')

CODES['many'] = nest({'src/news.ts': r'''
import { type OnApplicationShutdown, Injectable } from "@nestjs/common";
import { Redis } from "ioredis";

type Listener = (news: { room: string; text: string }) => void;

@Injectable()
export class News implements OnApplicationShutdown {
  private readonly out = new Redis(process.env.REDIS_URL!);
  private readonly in = new Redis(process.env.REDIS_URL!);                   // a connection that listens can do nothing else
  private readonly listeners: Listener[] = [];

  async listen(fn: Listener) {
    this.listeners.push(fn);
    this.in.on("message", (_channel, json) => fn(JSON.parse(json)));
    await this.in.subscribe("news");
  }
  onlyHere(room: string, text: string) { this.listeners.forEach(fn => fn({ room, text })); }
  everywhere(room: string, text: string) { return this.out.publish("news", JSON.stringify({ room, text })); }

  onApplicationShutdown() { this.out.disconnect(); this.in.disconnect(); }
}
''', 'src/server.ts': r'''
import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { WsAdapter } from "@nestjs/platform-ws";
import { ConnectedSocket, MessageBody, type OnGatewayInit, SubscribeMessage, WebSocketGateway } from "@nestjs/websockets";
import type { WebSocket } from "ws";
import { News } from "./news.js";

const rooms = new Map<string, Set<WebSocket>>();

@WebSocketGateway({ path: "/live" })
class LiveGateway implements OnGatewayInit {
  constructor(private readonly news: News) {}
  async afterInit() {
    await this.news.listen(({ room, text }) => rooms.get(room)?.forEach(c => c.send(JSON.stringify({ event: "news", data: text }))));
  }
  @SubscribeMessage("join") join(@ConnectedSocket() client: WebSocket, @MessageBody() room: string) {
    rooms.set(room, (rooms.get(room) ?? new Set()).add(client));
    return { event: "joined", data: room };
  }
}
@Module({ providers: [LiveGateway, News] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
app.useWebSocketAdapter(new WsAdapter(app));
await app.listen(0);
const news = app.get(News);
process.on("message", (m: { way: "onlyHere" | "everywhere"; text: string }) => void news[m.way]("kitchen", m.text));
process.send!(app.getHttpServer().address().port);
''', 'run.mjs': r'''
import { fork } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";

const servers = [fork("dist/server.js"), fork("dist/server.js")];
const ports = await Promise.all(servers.map(async s => (await once(s, "message"))[0]));
const heard = [];
for (const [i, name] of ["screen A", "screen B", "screen C", "screen D"].entries()) {
  const ws = new WebSocket(`ws://localhost:${ports[i % 2]}/live`);           // the load balancer deals them out in turn
  await once(ws, "open");
  ws.send(JSON.stringify({ event: "join", data: "kitchen" }));
  await once(ws, "message");
  ws.onmessage = () => heard.push(name);
  console.log(name, "is on server", i % 2 + 1);
}
for (const way of ["onlyHere", "everywhere"]) {
  heard.length = 0;
  servers[0].send({ way, text: "new order for table 4" });                   // the order came in on server 1
  await sleep(200);
  console.log(way.padEnd(10), "heard by", heard.sort().join(", "));
}
servers.forEach(s => s.kill("SIGKILL"));
process.exit(0);
'''}, 'Four screens on two servers', redis=True, show=['src/news.ts', 'run.mjs'])
CODES['many'].update(pre='tsc -p . && node run.mjs', shown_cmd='$ npx tsc -p .\n$ node run.mjs')

CODES['dead'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { WsAdapter } from "@nestjs/platform-ws";
import { type OnGatewayConnection, type OnGatewayDisconnect, WebSocketGateway, WebSocketServer } from "@nestjs/websockets";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { WebSocket, type WebSocketServer as Server } from "ws";

@WebSocketGateway({ path: "/live" })
class LiveGateway implements OnGatewayConnection, OnGatewayDisconnect {
  @WebSocketServer() readonly server!: Server;
  private readonly answered = new WeakSet<WebSocket>();

  handleConnection(client: WebSocket) {
    this.answered.add(client);
    client.on("pong", () => this.answered.add(client));                      // a browser answers a ping by itself
  }
  handleDisconnect() { console.log("  server: one line closed"); }

  knock() {                                                                  // every 30 seconds in a real service
    for (const client of this.server.clients) {
      if (!this.answered.delete(client)) client.terminate();                 // silent since the last round
      else client.ping();
    }
  }
}
@Module({ providers: [LiveGateway] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
app.useWebSocketAdapter(new WsAdapter(app));
await app.listen(0);
const live = app.get(LiveGateway), url = (await app.getUrl()).replace("http", "ws").replace("[::1]", "localhost") + "/live";

const alive = new WebSocket(url), lost = new WebSocket(url, { autoPong: false });   // like a phone that drove into a tunnel
await Promise.all([once(alive, "open"), once(lost, "open")]);
await sleep(50);
console.log("lines that the server believes in:", live.server.clients.size);
for (const round of [1, 2]) {
  live.knock(); await sleep(100);
  console.log(`after round ${round}:`, live.server.clients.size);
}
alive.terminate();
await app.close();
'''}, 'Knock, and close the lines that stay silent')

GQL_MAIN = r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule);
app.enableShutdownHooks();
await app.listen(Number(process.env.PORT ?? 3000));
'''
CODES['gql'] = nest({'src/models.ts': r'''
import { Field, Int, ObjectType } from "@nestjs/graphql";

@ObjectType()
export class Dish {
  @Field(() => Int) id!: number;
  @Field() name!: string;
  @Field(() => Int, { description: "in whole rupees" }) price!: number;
  cost!: number;                                                             // no @Field, so nobody outside can ask for it
}
@ObjectType()
export class Order {
  @Field(() => Int) id!: number;
  @Field() guest!: string;
  @Field(() => Int) count!: number;
  dishId!: number;
}
''', 'src/orders.resolver.ts': r'''
import { Args, Int, Mutation, Parent, Query, ResolveField, Resolver } from "@nestjs/graphql";
import { GraphQLError } from "graphql";
import { Dish, Order } from "./models.js";

const dishes: Dish[] = [{ id: 1, name: "Idli", price: 60, cost: 18 }, { id: 2, name: "Masala dosa", price: 120, cost: 41 }];
const orders: Order[] = [{ id: 1, guest: "Ravi", count: 2, dishId: 2 }];

@Resolver(() => Order)
export class OrdersResolver {
  @Query(() => [Dish]) menu() { console.log("  menu() runs"); return dishes; }

  @Query(() => Order, { nullable: true }) order(@Args("id", { type: () => Int }) id: number) {
    console.log("  order() runs");
    return orders.find(o => o.id === id) ?? null;
  }
  @ResolveField(() => Dish) dish(@Parent() order: Order) {                   // called only if somebody asks for the dish
    console.log("  dish() runs");
    return dishes.find(d => d.id === order.dishId);
  }
  @Mutation(() => Order) placeOrder(@Args("guest") guest: string, @Args("dishId", { type: () => Int }) dishId: number,
    @Args("count", { type: () => Int, defaultValue: 1 }) count: number) {
    if (!dishes.some(d => d.id === dishId)) throw new GraphQLError(`there is no dish ${dishId}`, { extensions: { code: "NOT_FOUND" } });
    const order = { id: orders.length + 1, guest, count, dishId };
    orders.push(order);
    return order;
  }
}
''', 'src/app.module.ts': r'''
import { ApolloDriver, type ApolloDriverConfig } from "@nestjs/apollo";
import { Module } from "@nestjs/common";
import { GraphQLModule } from "@nestjs/graphql";
import { OrdersResolver } from "./orders.resolver.js";

@Module({
  imports: [GraphQLModule.forRoot<ApolloDriverConfig>({ driver: ApolloDriver, autoSchemaFile: "schema.gql", sortSchema: true })],
  providers: [OrdersResolver],
})
export class AppModule {}
''', 'src/main.ts': GQL_MAIN, 'client.mjs': r'''
import { readFileSync } from "node:fs";

const ask = async query => {
  console.log("\n" + query);
  const res = await fetch(process.env.BASE + "/graphql", {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ query }),
  });
  const { data, errors } = await res.json();
  console.log(res.status, JSON.stringify(data), errors ? "| " + errors.map(e => `${e.extensions.code}: ${e.message}`).join() : "");
};
console.log(readFileSync("schema.gql", "utf8").split("\n").slice(4).join("\n").trim());   // Nest wrote this file at the start
await ask("{ menu { name } }");
await ask("{ order(id: 1) { guest } }");
await ask("{ order(id: 1) { guest count dish { name price } } menu { name } }");
await ask("{ menu { name cost } }");
await ask('mutation { placeOrder(guest: "Asha", dishId: 1) { id dish { name } } }');
await ask('mutation { placeOrder(guest: "Asha", dishId: 9) { id } }');
'''}, 'One address, and the guest chooses the fields', client='node client.mjs', show=['src/models.ts', 'src/orders.resolver.ts', 'src/app.module.ts', 'client.mjs'],
    log=True, log_replace=[(r'(?m)^LOG .*\n', ''), (r'(?s)(ERROR [^\n]*).*', r'\1')])

LOADER_MOD = r'''
import { ApolloDriver, type ApolloDriverConfig } from "@nestjs/apollo";
import { Module } from "@nestjs/common";
import { GraphQLModule } from "@nestjs/graphql";
import { Db } from "./db.js";
import { dishLoader } from "./dish.loader.js";
import { OrdersResolver } from "./orders.resolver.js";

@Module({ providers: [Db], exports: [Db] })
class DbModule {}

@Module({
  imports: [DbModule, GraphQLModule.forRootAsync<ApolloDriverConfig>({
    driver: ApolloDriver, imports: [DbModule], inject: [Db],
    useFactory: (db: Db) => ({
      autoSchemaFile: true,
      context: () => ({ dishes: dishLoader(db) }),                           // a new loader for every request
    }),
  })],
  providers: [OrdersResolver],
})
export class AppModule {}
'''
CODES['loader'] = nest({'src/db.ts': r'''
import { Injectable, type OnModuleDestroy, type OnModuleInit } from "@nestjs/common";
import pg from "pg";

@Injectable()
export class Db implements OnModuleInit, OnModuleDestroy {
  private readonly pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
  count = 0;

  async query<T extends pg.QueryResultRow>(sql: string, values: unknown[] = []) {
    this.count++;
    if (this.count <= 4) console.log("  " + sql, JSON.stringify(values));
    return (await this.pool.query<T>(sql, values)).rows;
  }
  async onModuleInit() {
    await this.pool.query(`create table dishes (id int primary key, name text not null, price int not null);
      insert into dishes values (1, 'Idli', 60), (2, 'Vada', 40), (3, 'Masala dosa', 120);
      create table orders (id int primary key, guest text not null, dish_id int not null references dishes);
      insert into orders select n, 'guest ' || n, 1 + n % 3 from generate_series(1, 50) n`);
  }
  async onModuleDestroy() { await this.pool.end(); }
}
''', 'src/dish.loader.ts': r'''
import DataLoader from "dataloader";
import type { Db } from "./db.js";
import type { Dish } from "./orders.resolver.js";

export const dishLoader = (db: Db) => new DataLoader<number, Dish | null>(async ids => {
  const rows = await db.query<Dish>("select * from dishes where id = any($1)", [ids]);
  const byId = new Map(rows.map(dish => [dish.id, dish]));
  return ids.map(id => byId.get(id) ?? null);                                // same length and same order as the ids
});
''', 'src/orders.resolver.ts': r'''
import { Args, Context, Field, Int, ObjectType, Parent, Query, ResolveField, Resolver } from "@nestjs/graphql";
import type DataLoader from "dataloader";
import { Db } from "./db.js";

@ObjectType() export class Dish { @Field(() => Int) id!: number; @Field() name!: string; @Field(() => Int) price!: number }
@ObjectType() export class Order { @Field(() => Int) id!: number; @Field() guest!: string; dish_id!: number }

@Resolver(() => Order)
export class OrdersResolver {
  constructor(private readonly db: Db) {}

  @Query(() => [Order]) orders(@Args("first", { type: () => Int }) first: number) {
    return this.db.query<Order>("select * from orders order by id limit $1", [first]);
  }
  @ResolveField(() => Dish) async slowDish(@Parent() order: Order) {
    return (await this.db.query<Dish>("select * from dishes where id = $1", [order.dish_id]))[0];
  }
  @ResolveField(() => Dish) dish(@Parent() order: Order, @Context("dishes") dishes: DataLoader<number, Dish>) {
    return dishes.load(order.dish_id);                                       // a wish, answered together with the others
  }
  @Query(() => Int) queriesSoFar() { const n = this.db.count; this.db.count = 0; return n; }
}
''', 'src/app.module.ts': LOADER_MOD, 'src/main.ts': GQL_MAIN, 'client.mjs': r'''
const ask = async query => (await (await fetch(process.env.BASE + "/graphql", {
  method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ query }),
})).json()).data;

for (const field of ["slowDish", "dish"]) {
  const { orders } = await ask(`{ orders(first: 50) { guest ${field} { name } } }`);
  const { queriesSoFar } = await ask("{ queriesSoFar }");
  console.log(`${field}: ${orders.length} orders, first ${orders[0].guest} with ${orders[0][field].name}, ${queriesSoFar} queries`);
}
'''}, 'Fifty orders and their dishes', client='node client.mjs', db=True, log=True, log_replace=[(r'(?m)^LOG .*\n', '')],
    show=['src/orders.resolver.ts', 'src/dish.loader.ts', 'src/app.module.ts'])

BUDGET_TS = r'''
import { type FieldNode, type GraphQLSchema, getArgumentValues, getNamedType, GraphQLError, isObjectType, type OperationDefinitionNode, type FragmentDefinitionNode, type SelectionSetNode, type GraphQLObjectType, type DocumentNode } from "graphql";

/** One point for each object that may be fetched. A list with first: 50 counts its inside 50 times. */
export function price(schema: GraphQLSchema, document: DocumentNode, operation: OperationDefinitionNode, variables: Record<string, unknown>) {
  const parts = new Map(document.definitions.filter((d): d is FragmentDefinitionNode => d.kind === "FragmentDefinition").map(d => [d.name.value, d]));

  const inside = (set: SelectionSetNode, type: GraphQLObjectType): number => set.selections.reduce((sum, node) => {
    if (node.kind === "InlineFragment") return sum + inside(node.selectionSet, type);
    if (node.kind === "FragmentSpread") return sum + inside(parts.get(node.name.value)!.selectionSet, type);
    return sum + field(node, type);
  }, 0);
  const field = (node: FieldNode, type: GraphQLObjectType): number => {
    const def = type.getFields()[node.name.value];
    if (!def || !node.selectionSet) return 0;                                // a plain value such as a name is free
    const target = getNamedType(def.type), times = Number(getArgumentValues(def, node, variables).first ?? 1);
    return isObjectType(target) ? times * (1 + inside(node.selectionSet, target)) : 1;
  };
  return inside(operation.selectionSet, schema.getRootType(operation.operation)!);
}
export function check(points: number, limit: number) {
  if (points > limit) throw new GraphQLError(`this question costs ${points} points, ${limit} are allowed`, { extensions: { code: "TOO_EXPENSIVE" } });
}
'''
CODES['budget'] = nest({'src/budget.ts': BUDGET_TS, 'src/budget.plugin.ts': r'''
import type { ApolloServerPlugin, BaseContext, GraphQLRequestListener } from "@apollo/server";
import { Plugin } from "@nestjs/apollo";
import { check, price } from "./budget.js";

@Plugin()
export class BudgetPlugin implements ApolloServerPlugin {
  async requestDidStart(): Promise<GraphQLRequestListener<BaseContext>> {
    return {
      async didResolveOperation({ schema, document, operation, request, contextValue }) {   // after the check, before any resolver
        const points = price(schema, document, operation!, request.variables ?? {});
        if ((contextValue as { limited: boolean }).limited) check(points, 1000);
      },
    };
  }
}
''', 'src/app.module.ts': r'''
import { ApolloDriver, type ApolloDriverConfig } from "@nestjs/apollo";
import { Module } from "@nestjs/common";
import { Args, Field, GraphQLModule, Int, ObjectType, Query, ResolveField, Resolver } from "@nestjs/graphql";
import type { Request } from "express";
import { BudgetPlugin } from "./budget.plugin.js";

export const made = { objects: 0 };
const some = (n: number) => Array.from({ length: n }, (_, i) => { made.objects++; return { id: i + 1 }; });

@ObjectType() class Dish { @Field(() => Int) id!: number }
@ObjectType() class Order { @Field(() => Int) id!: number }

@Resolver(() => Dish) class DishResolver {
  @Query(() => [Dish]) menu(@Args("first", { type: () => Int }) first: number) { return some(first); }
  @ResolveField(() => [Order]) orders(@Args("first", { type: () => Int }) first: number) { return some(first); }
}
@Resolver(() => Order) class OrderResolver {
  @ResolveField(() => [Dish]) dishes(@Args("first", { type: () => Int }) first: number) { return some(first); }
}
@Module({
  imports: [GraphQLModule.forRoot<ApolloDriverConfig>({
    driver: ApolloDriver, autoSchemaFile: true,
    context: ({ req }: { req: Request }) => ({ limited: req.headers["x-limit"] !== "off" }),   // only for this experiment
  })],
  providers: [DishResolver, OrderResolver, BudgetPlugin],
})
export class AppModule {}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule, made } from "./app.module.js";

const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(0);
const url = (await app.getUrl()).replace("[::1]", "localhost") + "/graphql";

async function ask(name: string, query: string, limit: "on" | "off") {
  made.objects = 0;
  const res = await fetch(url, { method: "POST", headers: { "content-type": "application/json", "x-limit": limit }, body: JSON.stringify({ query }) });
  const text = await res.text(), { errors } = JSON.parse(text);
  console.log(`${name.padEnd(9)} limit ${limit.padEnd(4)} question ${String(query.length).padStart(3)} letters, objects ${String(made.objects).padStart(6)}, answer ${Math.round(text.length / 1000)} kB`, errors ? "| " + errors[0].message : "");
}
const honest = "{ menu(first: 20) { id orders(first: 5) { id } } }";
const deep = "{ menu(first: 40) { orders(first: 40) { dishes(first: 40) { id } } } }";
const twins = `{ ${Array.from({ length: 30 }, (_, i) => `a${i}: menu(first: 40) { id }`).join(" ")} }`;
await ask("honest", honest, "on");
await ask("deep", deep, "off");
await ask("deep", deep, "on");
await ask("30 twins", twins, "on");
await app.close();
'''}, 'A short question with a long answer', show=['src/budget.ts', 'src/budget.plugin.ts', 'src/main.ts'])

CODES['mask'] = nest({'src/app.module.ts': r'''
import { unwrapResolverError } from "@apollo/server/errors";
import { ApolloDriver, type ApolloDriverConfig } from "@nestjs/apollo";
import { HttpException, Module } from "@nestjs/common";
import { type FieldMiddleware, Field, GraphQLModule, Int, ObjectType, Query, Resolver } from "@nestjs/graphql";
import type { Request } from "express";
import { GraphQLError, type GraphQLFormattedError } from "graphql";

const kitchenOnly: FieldMiddleware = async ({ context, info }, next) => {
  if (context.role !== "kitchen") throw new GraphQLError(`${info!.fieldName} is not for guests`, { extensions: { code: "FORBIDDEN" } });
  return next();
};
@ObjectType() class Dish {
  @Field() name!: string;
  @Field(() => Int, { nullable: true, middleware: [kitchenOnly] }) cost?: number;
}
@Resolver()
class MenuResolver {
  @Query(() => [Dish]) menu() { return [{ name: "Idli", cost: 18 }, { name: "Vada", cost: 11 }]; }
  @Query(() => Int, { nullable: true }) takings(): number { throw new Error("connect ECONNREFUSED 10.0.3.17:5432, user menu_admin"); }
}
function hide(shown: GraphQLFormattedError, error: unknown): GraphQLFormattedError {
  const cause = unwrapResolverError(error);
  const wanted = cause instanceof HttpException || shown.extensions?.code !== "INTERNAL_SERVER_ERROR";
  if (wanted) return shown;
  console.log("  for our own log:", (cause as Error).message);
  return { message: "something went wrong on our side", path: shown.path, extensions: { code: "INTERNAL_SERVER_ERROR" } };
}
const graphql = (careful: boolean) => GraphQLModule.forRoot<ApolloDriverConfig>({
  driver: ApolloDriver, autoSchemaFile: true, includeStacktraceInErrorResponses: false,
  context: ({ req }: { req: Request }) => ({ role: req.headers["x-role"] }),   // stands for the user of a checked token
  introspection: !careful, ...(careful && { formatError: hide }),
});
@Module({ imports: [graphql(false)], providers: [MenuResolver] }) export class OpenModule {}
@Module({ imports: [graphql(true)], providers: [MenuResolver] }) export class CarefulModule {}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { CarefulModule, OpenModule } from "./app.module.js";

for (const [name, module] of Object.entries({ OpenModule, CarefulModule })) {
  console.log("---", name);
  const app = await NestFactory.create(module, { logger: false });
  await app.listen(0);
  const url = (await app.getUrl()).replace("[::1]", "localhost") + "/graphql";
  const ask = async (role: string, query: string) => {
    const res = await fetch(url, { method: "POST", headers: { "content-type": "application/json", "x-role": role }, body: JSON.stringify({ query }) });
    const { data, errors } = await res.json();
    console.log(role.padEnd(7), res.status, JSON.stringify(data ?? null), errors ? `| ${errors.length} error, ${errors[0].extensions.code}: ${errors[0].message}` : "");
  };
  await ask("guest", "{ menu { name cost } }");
  await ask("kitchen", "{ menu { name cost } }");
  await ask("guest", "{ takings }");
  await ask("guest", "{ __schema { queryType { name } } }");
  await app.close();
}
'''}, 'Who may see a field, and what an error tells', show=['src/app.module.ts'])

# assignments
CODES['expire'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { JwtModule, JwtService } from "@nestjs/jwt";
import { WsAdapter } from "@nestjs/platform-ws";
import { type OnGatewayConnection, MessageBody, ConnectedSocket, SubscribeMessage, WebSocketGateway, WsException } from "@nestjs/websockets";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { WebSocket } from "ws";

@WebSocketGateway({ path: "/live" })
class LiveGateway implements OnGatewayConnection {
  private readonly ends = new Map<WebSocket, NodeJS.Timeout>();
  constructor(private readonly jwt: JwtService) {}

  handleConnection(client: WebSocket) {
    this.allowUntil(client, Date.now() + 500);                               // half a second to show a token
    client.on("close", () => { clearTimeout(this.ends.get(client)); this.ends.delete(client); });
  }
  @SubscribeMessage("token") async token(@ConnectedSocket() client: WebSocket, @MessageBody() token: string) {
    const { sub, exp } = await this.jwt.verifyAsync<{ sub: string; exp: number }>(token).catch(() => { throw new WsException("bad token"); });
    this.allowUntil(client, exp * 1000);
    return { event: "welcome", data: sub };
  }
  private allowUntil(client: WebSocket, end: number) {
    clearTimeout(this.ends.get(client));                                     // the newest token counts
    this.ends.set(client, setTimeout(() => client.close(4401, "token has run out"), end - Date.now()));
  }
}
@Module({ imports: [JwtModule.register({ secret: "only-for-this-example-0123456789ab" })], providers: [LiveGateway] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
app.useWebSocketAdapter(new WsAdapter(app));
await app.listen(0);
const url = (await app.getUrl()).replace("http", "ws").replace("[::1]", "localhost") + "/live", jwt = app.get(JwtService);

async function guest(name: string, tokens: number) {
  const ws = new WebSocket(url), send = () => ws.send(JSON.stringify({ event: "token", data: jwt.sign({ sub: name }, { expiresIn: 2 }) }));
  await once(ws, "open");
  const from = Date.now(), closed = once(ws, "close");
  for (let i = 0; i < tokens; i++) { send(); await sleep(1500); }
  const [code, reason] = await closed;
  const seconds = (Date.now() - from) / 1000;
  console.log(`${name}: ${tokens} token, closed with ${code} "${reason}" after ${seconds < 1 ? "less than 1" : seconds < 2.5 ? "about 2" : "more than 2.5"} s`);
}
await Promise.all([guest("nobody", 0), guest("Ravi", 1), guest("Meena", 2)]);
await app.close();
'''}, 'A line that lives as long as its token')

CODES['courier'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Controller, type MessageEvent, Module, Param, Sse } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { map, type Observable, Subject, throttleTime } from "rxjs";
import { setTimeout as sleep } from "node:timers/promises";

const positions = new Subject<{ metre: number }>();

@Controller("courier")
class CourierController {
  @Sse(":way") where(@Param("way") way: string): Observable<MessageEvent> {
    const calm = way === "calm" ? positions.pipe(throttleTime(250, undefined, { leading: true, trailing: true })) : positions;
    return calm.pipe(map(data => ({ data })));
  }
}
@Module({ controllers: [CourierController] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(0);
const url = (await app.getUrl()).replace("[::1]", "localhost");

const stop = new AbortController();
const watch = async (way: string) => {
  const res = await fetch(`${url}/courier/${way}`, { signal: stop.signal }), got: number[] = [];
  const done = (async () => {
    try { for await (const text of res.body!.pipeThrough(new TextDecoderStream())) for (const m of text.matchAll(/"metre":(\d+)/g)) got.push(Number(m[1])); } catch {}
  })();
  return async () => { await done; console.log(`${way}: ${got.length < 10 ? "fewer than 10" : got.length} messages, the last one says metre ${got.at(-1)}`); };
};
const ends = [await watch("all"), await watch("calm")];
for (let metre = 1; metre <= 50; metre++) { positions.next({ metre }); await sleep(20); }   // one second of driving
await sleep(400);
stop.abort();
for (const end of ends) await end();
await app.close();
'''}, 'Fifty positions in a second')

CODES['sub'] = nest({'src/app.module.ts': r'''
import { ApolloDriver, type ApolloDriverConfig } from "@nestjs/apollo";
import { Module } from "@nestjs/common";
import { Args, Field, GraphQLModule, Int, Mutation, ObjectType, Query, Resolver, Subscription } from "@nestjs/graphql";
import { EventEmitter, on } from "node:events";

@ObjectType() class Change { @Field(() => Int) order!: number; @Field() state!: string }
const bell = new EventEmitter();                                             // for several servers this has to be Redis

@Resolver(() => Change)
class OrdersResolver {
  @Query(() => String) hello() { return "a schema needs at least one query"; }

  @Mutation(() => Change) setState(@Args("order", { type: () => Int }) order: number, @Args("state") state: string) {
    const change = { order, state };
    bell.emit("change", change);
    return change;
  }
  @Subscription(() => Change, { filter: (p: { changed: Change }, args: { order: number }) => p.changed.order === args.order })
  async *changed(@Args("order", { type: () => Int }) _order: number) {
    for await (const [change] of on(bell, "change")) yield { changed: change };
  }
}
@Module({
  imports: [GraphQLModule.forRoot<ApolloDriverConfig>({
    driver: ApolloDriver, autoSchemaFile: true,
    subscriptions: { "graphql-ws": { onConnect: ({ connectionParams }) => connectionParams?.token === "let-me-in" } },
  })],
  providers: [OrdersResolver],
})
export class AppModule {}
''', 'src/main.ts': GQL_MAIN, 'client.mjs': r'''
import { createClient } from "graphql-ws";

const url = process.env.BASE + "/graphql", sleep = ms => new Promise(done => setTimeout(done, ms));
const open = token => createClient({ url: url.replace("http", "ws"), connectionParams: { token }, retryAttempts: 0 });
const change = (order, state) => fetch(url, {
  method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ query: "mutation ($order: Int!, $state: String!) { setState(order: $order, state: $state) { order } }", variables: { order, state } }),
});
const query = "subscription { changed(order: 1) { state } }";
open("guessed").subscribe({ query }, { next() {}, complete() {}, error: e => console.log("wrong token:", e.code, e.reason) });
await sleep(200);

const client = open("let-me-in");
client.subscribe({ query }, { next: r => console.log("order 1:", r.data.changed.state), complete() {}, error: console.error });
await sleep(300);
await change(1, "cooking"); await change(2, "cooking"); await change(1, "ready");
await sleep(200);
await client.dispose();
'''}, 'A question that stays open', client='node client.mjs', show=['src/app.module.ts', 'client.mjs'])

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>This chapter has two halves. In the first one, the server speaks without being asked. In the second one, the guest decides what is in the answer. The first half needs the package <code>ws</code> and the Redis from {{ch:nest-queues}}. The second half needs GraphQL and the PostgreSQL from before.</p>
[[setup]]
<p>You have built a small WebSocket server without a framework in {{ch:js-workers-realtime}}. If you have not read it, you can still follow this page. Every word is explained again where it is needed.</p>
''', kw=['install', '@nestjs/websockets', '@nestjs/platform-ws', '@nestjs/graphql', '@nestjs/apollo', 'curl -N', 'Windows', 'macOS', 'Linux']),

    part('speak', '📻', 'The server speaks first', '''
<p>A family drives to the sea. The child in the back asks if they are there yet. A minute later it asks again. After two hours the parents have answered 120 times, and 119 times the answer was no. The next year the father says at the start that he will call out as soon as he can see the water. The child looks out of the window, and he calls once. Nothing about the journey has changed. Only the side that speaks has changed.</p>
<p>With HTTP, the guest is always the child. He asks, the server answers, and that is the end of it. If Ravi wants to know whether his dosa is ready, his page has to ask again and again. This is called <b>polling</b>. In our picture the car is the open connection, and the father is the kitchen. There is one thing that the picture hides. The father has one child. A server has ten thousand, and it must keep a place in its memory for each of them.</p>
<h3>One answer that does not end</h3>
<p>The simplest way to turn this around needs no new protocol. The guest sends a normal GET. The server answers with status 200 and the first line, and then it does not finish. The connection stays open, and whenever something happens, the server writes a few more lines of text. This is named <b>server-sent events</b>, short SSE. Each event is a block of lines with a name in front, and an empty line ends it. Every browser has a class for it, called <code>EventSource</code>.</p>
<p>In Nest, a route becomes such a stream with <code>@Sse</code>. It does not return a value. It returns an <b>Observable</b>, an object from the library RxJS that can give out many values over time. You met it with interceptors in {{ch:nest-pipeline}}. A <b>Subject</b> is an Observable into which you can put values yourself. It works like the bell from the last chapter.</p>
[[poll]]
<h3>What the two guests have seen</h3>
<p>Both begin at the same time, and the food is ready after about three and a half seconds. The one who asks every second needs five questions. Four of them were for nothing. And since his next question came at the full second, he heard the news about half a second late. The other one asked once and knew it at once.</p>
<p>Below you see the text as it came over the wire. <code>event</code> is the name, <code>data</code> the content as JSON, and <code>id</code> a number. The first event says <i>cooking</i>. It was sent right at the start by <code>of(...)</code>, and only then come the changes. Do not forget this first event. A page that opens the stream after the food is ready would otherwise wait for a change that has already happened. This mistake is easy to make and hard to see, because on your own computer you always open the page first.</p>
<h3>Count it for a full evening</h3>
<p>Take 100 guests who each wait for 304 seconds. If they ask every 2 seconds, each one sends 153 questions, and together they are 15,300. The server answers no 15,200 times. With a pause of 30 seconds there are only 1,200 questions, but the guest hears the news 26 seconds late. This is the choice with polling. You can be late, or you can be a nuisance. With an open line there are 100 requests in all.</p>
<div class="viz" data-viz="ndpoll"></div>
<p>Set the guests to 1 and look at the numbers again. For one person, polling is harmless. It becomes heavy through the number of people, and through the time during which nothing happens. If the news come every second anyway, each question brings something, and the open line saves much less.</p>
<h3>What stays open, and where it can break</h3>
<p>While the line is open and nothing happens, Node.js does no work. It holds a socket and a few kilobytes of memory. That is why one process can hold thousands of them. When the guest closes the page, Nest notices it and ends the subscription of the Observable. If you have opened something yourself, such as a cursor in the database, close it in <code>finalize</code>.</p>
<p>Between you and the guest there are other machines, and some of them do not like silence. Many proxies close a connection after 60 seconds without a byte. So send something every 20 or 30 seconds. SSE has comments for this, lines that begin with a colon. Nest sends one if you give it <code>{ comment: "still here" }</code>. Another habit of proxies is to collect the answer until it is complete. For this stream that would be never. Nest sends the header <code>X-Accel-Buffering: no</code> by itself, and nginx respects it.</p>
<p>A browser opens at most six connections to one address with HTTP/1.1. If somebody has the page open in seven tabs, <a href="https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events" target="_blank" rel="noopener">the seventh waits for ever</a>, and normal requests wait as well. With HTTP/2 this limit is about a hundred. In production there should be a proxy that speaks HTTP/2 with the browser.</p>
<h3>When you should not use it</h3>
<p>If the news may be a minute late, ask once a minute and keep your server simple. A report that is made at night does not need an open line. SSE goes in one direction only. The guest can still send normal POST requests beside it, and for most pages this is all that is needed. A wrong belief is that everything live needs a WebSocket. A status, a price, a progress bar or the text of a language model go in one direction, and for these SSE is easier to build, to test with curl and to repair.</p>
''', qa=True, qa_why='Open the page after the change has happened, not before. Then you find out whether the first event tells the present state.',
        kw=['server-sent events', 'SSE', '@Sse', 'EventSource', 'polling', 'Observable', 'Subject', 'text/event-stream', 'keep-alive', 'X-Accel-Buffering', 'six connections', 'HTTP/2', 'live status']),

    part('resume', '🔖', 'When the line breaks', '''
<p>You talk to a friend on the phone, and he tells you about his holiday. The train goes into a tunnel. After a minute you hear him again, and he is in the middle of a sentence about a doctor. Something happened in between, but he does not know that you were gone. If you say nothing, you will never understand the story. So you say that the last thing you heard was the bit with the boat. And he starts again from there.</p>
<p>An open line will break. The phone moves from the house network to the mobile one. The laptop sleeps. You deploy a new version, and all lines end at the same moment. So the question is not whether, but what happens to the news in between. In our picture the friend knows the whole story and can go back. A server can do this only if it has kept the events. That is the part of the work that people forget.</p>
<h3>The browser does half of it</h3>
<p><code>EventSource</code> comes back by itself. When the connection ends, it waits a few seconds and opens a new one. You can choose the pause with the field <code>retry</code>. And it remembers the <code>id</code> of the last event. With the new request it sends this number in the header <code>Last-Event-ID</code>. This is the sentence about the boat. All that is left for us is to listen to it.</p>
<p>The next program has two routes. Both cut the line after two events, to play the tunnel. The dish that is ready during the gap is Dosa. One route is forgetful, and the other one reads the header.</p>
[[resume]]
<h3>Find the missing number</h3>
<p>In the forgetful run, the events are 1, 2 and 4. Event 3 is missing. Look for an error message about it, and there is none. The screen in the kitchen shows Idli, Vada and Tea, and somebody at table 4 waits for his dosa. In the careful run, the numbers are 5, 6, 7 and 8. The third dish was cooked while the line was down in the same way. After the reconnection the server found one event with a number above 6 and sent it first.</p>
<p>The careful version differs by two lines of code. But look at what they need. There must be a list of the past events, and each event must have a number that only grows. In our program this is an array. In a real service it is a table, and the number is the id of the row. The outbox from the last chapter is such a table, and it can serve for this as well.</p>
<h3>A trap with the numbers from Nest</h3>
<p>If you do not give an <code>id</code>, Nest counts for you. You saw 1 and 2 in the first program. This looks helpful and is dangerous. The counter belongs to the connection. After a reconnection it starts at 1 again. The browser would send back number 2, and for your table this number means something else. So if you want to resume, set the <code>id</code> yourself, from the database.</p>
<h3>Trace it by hand</h3>
<p>The screen has seen the events 1 to 4. During the break three more happen, 5, 6 and 7. If the server keeps everything, it looks for numbers above 4 and sends all three. If it keeps only the last five, it has 3 to 7, and this is enough. Now let eight events happen, 5 to 12. The server still has 8 to 12. It sends these, and 5, 6 and 7 are lost. The screen has a gap, although both sides did everything right.</p>
<div class="viz" data-viz="ndresume"></div>
<p>Try these two cases in the animation. In the second one, the server could have noticed it. The oldest number that it has is 8, and the screen asked for everything after 4. There is a gap between 4 and 8. A good server then sends an event of its own, for example <code>reload</code>, and the page fetches the whole state once with a normal request. This is the emergency exit, and every page with live data should have it.</p>
<h3>The gap between looking and listening</h3>
<p>There is a second, smaller hole. Suppose you read the past events from the database first, and then you start to listen. An event that happens between these two steps is in neither. In our program nothing can come between them, because the list is in memory and JavaScript does not stop in the middle. With <code>await</code> it can. The cure is to do it the other way round. Start to listen and collect. Then read the past. Then send the past, and after it the collected ones with a higher number. Some events are now seen twice, and the number makes this harmless, as in the last chapter.</p>
<h3>All come back at once</h3>
<p>Imagine 20,000 guests with open lines, and you restart the server. All of them come back after the same three seconds. Each opens a connection, shows its token and asks for what it missed. That is far more work than on a quiet evening, and it all falls into one second. A server that was just about to get up is pushed down again. So let the pause differ. The server can send another <code>retry</code> to each guest, for example <code>3000 + Math.random() * 7000</code>. Then they are spread over seven seconds, about 2,900 in each. It is the same idea as the jitter for jobs.</p>
<h3>State or story</h3>
<p>Before you build all this, ask what the page really needs. If it shows only the present state of one order, it does not need the story. When the line is back, send the state as it is now. All that was between is out of date anyway. This was the first program, with its first event. Only if each event counts by itself, such as a chat message or a slip for the kitchen, do you need numbers and a list.</p>
<p>The wrong belief is that a green light for <i>connected</i> means that nothing was lost. It only says how it is at this moment. Another one is that TCP takes care of it, since TCP repeats lost packets. It does so within one connection. A new connection knows nothing about the old one.</p>
''', qa=True, qa_why='Cut the network for ten seconds while something happens, and compare the page with the database afterwards. Do it in the middle of a deploy as well.',
        kw=['Last-Event-ID', 'reconnect', 'retry', 'event id', 'missed events', 'resume', 'replay', 'gap', 'thundering herd', 'snapshot', 'jitter', 'offline']),

    part('room', '🚪', 'A line in both directions', '''
<p>Letters go back and forth between two offices. Each one has an envelope with the sender, the address and a stamp. One day the offices are connected with a pipe through the wall. Now a slip of paper is enough. It needs no envelope, since the pipe has only two ends. Both sides can put something in at any time. This is quick and pleasant. But somebody has to be careful when the pipe is built, because after that nobody looks at an envelope any more.</p>
<p>The letters are HTTP requests, each with its headers and its token. The pipe is a <b>WebSocket</b>. It begins as a normal GET with the header <code>Upgrade</code>. The server answers with 101, and from then on the connection is no longer HTTP. Both sides send <b>messages</b>. There are no status codes, no headers and no paths. Unlike a pipe in a wall, thousands of them end in the same room, and we have to keep them apart ourselves.</p>
<h3>Check the guest at the door</h3>
<p>In Nest the class for this is a <b>gateway</b>. It is a provider with <code>@WebSocketGateway</code>, and <code>@SubscribeMessage("join")</code> marks the method for messages with this name. Between Nest and the library there is an adapter. With <code>WsAdapter</code> it is <code>ws</code>, and messages are JSON with <code>event</code> and <code>data</code>. There is another adapter for socket.io, a larger library with rooms and reconnection of its own. It needs its own client in the browser.</p>
<p>How does the guest show his token. In a browser, <code>new WebSocket(url)</code> cannot set a header. Some people put the token into the address. But addresses are written into logs, and this token would be good for ten minutes. A cleaner way is a <b>ticket</b>. The page asks for one over HTTP, with its normal token. The ticket is random, good for thirty seconds, and good for one line. If somebody finds it in a log, it is worthless.</p>
[[room]]
<h3>Read the output from the top</h3>
<p>A stranger guesses a ticket and gets a 401. The check is in <code>verifyClient</code>, and it runs before the upgrade. No line is opened, and no gateway hears of it. The second line is more interesting. Ravi's ticket is good, but the page that opens the line comes from <code>free-prizes.test</code>. The browser writes this into the header <code>Origin</code>, and a page cannot change it. We only accept our own page.</p>
<p>This check is not decoration. The rules that protect <code>fetch</code> between two sites, CORS, do not apply to WebSockets. If the login is a cookie, a strange page can open a line to your server, and the browser may add the cookie. In February 2023, researchers of Snyk showed this with Gitpod, a service for programming in the browser. The server did not check the origin. <a href="https://labs.snyk.io/resources/gitpod-remote-code-execution-vulnerability-websockets/" target="_blank" rel="noopener">A single visit to a prepared page</a> could give away the account. The report says that it was repaired within one working day.</p>
<p>Then Ravi comes in with a fresh ticket, and the same ticket fails at the second use. Meena from the kitchen comes in as well. Now there are two open lines, and the server knows who sits at the other end of each.</p>
<h3>Rooms, and a check for each message</h3>
<p>A <b>room</b> is nothing but a list of lines with a name. <code>order:1</code> is a <code>Map</code> entry with a <code>Set</code> of sockets. Ravi joins the room of his order, and the answer is <code>joined</code>. Then he tries order 2 and is refused. He is logged in, but this order is not his. It is the same mistake as with the addresses in {{ch:nest-auth}}, and it is made more often here, because people think that everything is safe behind the door.</p>
<p>The third message has the word <i>all</i> where a number should be. A schema catches it. A <code>WsException</code> does not become a status code, since there are none. Nest sends an event named <code>exception</code>. In <code>cause</code> you find the message that was to blame, so the page can match them. At the end, the news about order 1 reaches only Ravi, and the news about order 2 only Meena.</p>
<h3>A lock that comes too late</h3>
<p>You will find many examples that check the token in <code>handleConnection</code>. It looks natural. The method is called when somebody comes, and you can ask the database there. The <a href="https://docs.nestjs.com/websockets/gateways" target="_blank" rel="noopener">documentation</a> has a warning about it, and here is what it means.</p>
[[gate]]
<p>The stranger does not wait. He sends his question right after the opening. Nest does not wait either. While <code>handleConnection</code> is asking the database for 100 milliseconds, the message is handled as usual, and the takings are on their way. After that the stranger is thrown out, politely and with a reason. The order of the lines tells the whole story. So check in the handshake, as above, or let a guard check each message.</p>
<h3>Under the surface</h3>
<p>The messages travel in <b>frames</b>. A small one costs two to six bytes more than its content. A request with cookies and headers often costs more than 500. For a game with twenty messages per second this matters. For an order that changes three times it does not. Nest limits what a client may do. A message may have 1 MiB, and a client can have 1,000 messages in work at a time. Both limits are options of the <code>WsAdapter</code>.</p>
<h3>By hand, what an evening costs</h3>
<p>A message with the state has about 50 bytes. For one order there are 4 of them, so 200 bytes. With 3,000 orders this is 600 kilobytes in an evening, less than one photo. The memory for the lines is larger. If each needs 20 kilobytes with all that belongs to it, 2,000 open lines take 40 megabytes. Measure this for your own service, since the rooms and users that you store count as well.</p>
<h3>When not to use it</h3>
<p>A WebSocket needs everything twice. You write the check of the user, the validation and the error messages once for HTTP and once more for the line. Load balancers, logs and tools for testing understand it less well. Take it when both sides talk often, as in a chat, a game or a shared document. The wrong belief is that it is always the modern choice. For a page that only listens, SSE does the same with less.</p>
''', qa=True, qa_why='Try to join a room that belongs to another user, and open the line from another origin. These two tests find most of the serious mistakes in live features.',
        kw=['WebSocket', '@WebSocketGateway', '@SubscribeMessage', 'WsAdapter', 'ws', 'socket.io', 'room', 'handshake', 'verifyClient', 'Origin', 'cross-site WebSocket hijacking', 'ticket', 'WsException', 'handleConnection', 'Upgrade 101']),

    part('servers', '📡', 'Several servers, and lines that are dead', '''
<p>A hotel has two reception desks, one in each wing. A guest in the east wing asks to be called when his taxi comes. The taxi driver walks into the west wing. The man at the west desk looks at his list. There is no such guest, so he shrugs. Nobody has made a mistake. The two desks just never talk to each other. The hotel then puts a loudspeaker into both wings. Whatever is announced at one desk is heard at the other, and each looks at its own list.</p>
<p>The desks are our server processes, and each list is the <code>Map</code> with the rooms. A line is tied to the process that accepted it. It cannot be put into a database, because it is an open socket. In contrast to the hotel, we often do not even know in which wing we are. The load balancer sends each guest somewhere, and tomorrow it will be somewhere else.</p>
<h3>Four screens and one order</h3>
<p>The program starts two real servers and puts four kitchen screens on them in turn. Then an order arrives at server 1. First the news stay in its memory. After that they go through Redis.</p>
[[many]]
<h3>Half of the kitchen</h3>
<p>In the first run, only the screens A and C hear the news. B and D are on server 2 and stay dark. The code is the same that worked in the last part. With one server, everything was right. So this mistake appears on the day when you start a second one, and it looks like chance. One cook says that it works, and the other says that it does not. After a reload it may be the other way round.</p>
<p>In the second run, server 1 does not write to its lines at all. It publishes the text on a channel in Redis. Both servers have subscribed to this channel, also server 1. Each gets the text and gives it to its own lines. All four screens hear it, and each only once. This function of Redis is called <b>pub/sub</b>, from publish and subscribe. Note that the class has two connections. A connection that has subscribed cannot send other commands.</p>
<div class="viz" data-viz="ndrooms"></div>
<p>Set the servers to three and choose the memory of one server. Two of the four kitchen screens hear it. Then look at the news for table 4. With three servers, nobody hears it at all, and this is the more dangerous case, since nobody complains about news that he does not know of.</p>
<h3>Redis forgets at once</h3>
<p>Pub/sub is a loudspeaker and not a letterbox. If server 2 is just restarting, the news are gone for it. Nothing is kept. So pub/sub is good for telling the servers that something has changed, and the truth stays in PostgreSQL. A line that comes back asks for what it has missed, as in the part before. The two belong together. The loudspeaker is for speed, and the table is for safety.</p>
<p>You can also save Redis, if you have only a few servers. PostgreSQL has the same function under the names <code>LISTEN</code> and <code>NOTIFY</code>. A message there may have up to 8,000 bytes, so send only the id. I would start with this if there is no Redis in the project yet.</p>
<h3>The phone in the tunnel</h3>
<p>Now to the other problem. If a guest closes the page, his computer says goodbye, and the server hears it. If his phone drives into a tunnel or its battery dies, nobody says goodbye. For the server the line looks open. It can stay like this for a very long time, because TCP only notices a dead partner when it wants to send something. Until then this guest is in all rooms, and the page of the staff says that he is online.</p>
[[dead]]
<h3>Knock and wait for an answer</h3>
<p>WebSocket has two tiny messages for this, <b>ping</b> and <b>pong</b>. A browser answers a ping by itself, without any code on the page. In the program there are two lines. One of them does not answer, and it plays the phone in the tunnel. In round 1, the server sends a ping to both and takes away their mark. Both lines are still there. The good one answers and gets its mark back. In round 2, one line has no mark. The server ends it with <code>terminate</code>, which does not wait for a goodbye. One line is left.</p>
<p>In a real service there are about 30 seconds between two rounds. A dead line is then found after 60 seconds at the latest, and after a bit more than 30 at best. The ping also keeps proxies from closing a quiet line. The page itself cannot see the pings. If it wants to know whether the server is alive, let the server send a small normal message as well, and reconnect if it does not come for a minute.</p>
<h3>The slow listener</h3>
<p>Between alive and dead there is a third kind. A guest with a bad connection reads slower than you write. What he has not read is collected in the memory of your server. Suppose you send 50 kilobytes per second, and he takes 10. After an hour, 144 megabytes are waiting for one person. A hundred such guests are the end of the process. The property <code>bufferedAmount</code> of a socket shows how much is waiting. The <code>WsAdapter</code> ends a line with more than 128 MiB, and an <code>@Sse</code> route drops one with more than 4 million characters. Better is to send less. Of ten positions of a courier, only the newest is interesting. An assignment at the end does this.</p>
<h3>A deploy with open lines</h3>
<p>When a server stops, its lines must go somewhere. Let new ones go to the other server first. Then close the old ones with the code 1001, which means that the server is going away. The option <code>gracefulShutdown</code> of the adapter does this, and it lets messages in work finish. The pages come back after pauses of different length. If you deploy five times a day, each guest loses his line five times a day. So this case is no exception. It is a normal part of the day, and the page should show nothing alarming.</p>
<p>The wrong belief here is that a load balancer with <b>sticky sessions</b> solves the problem. It sends the same guest to the same server each time. This helps the first version of socket.io, which needs several requests for one line. It does not help a cook on server 2 to hear about an order on server 1.</p>
''', qa=True, qa_why='Always test live features with two servers, two users on different servers, and one device whose network you switch off without closing the page.',
        kw=['Redis pub/sub', 'horizontal scaling', 'several servers', 'LISTEN NOTIFY', 'heartbeat', 'ping pong', 'terminate', 'bufferedAmount', 'backpressure', 'slow client', 'gracefulShutdown', '1001', 'sticky session', 'load balancer']),

    part('graphql', '🍽️', 'The guest writes the plate', '''
<p>In one restaurant there are fixed menus. Number 4 is rice, two curries, a salad and a dessert. Whoever wants only the rice gets everything and leaves the rest. Whoever wants a second curry has to order number 4 and number 7. In the restaurant next door there is a sheet of paper on the table. You write down what you want, and exactly that comes on one plate. This is pleasant for the guest. In the kitchen, nobody knows any more what will be asked for tonight.</p>
<p>The fixed menus are the routes of a REST API. <code>GET /orders/1</code> always brings the same fields. The page of the phone needs three of them, and the page of the office needs thirty and the dishes as well. The sheet of paper is <b>GraphQL</b>. It is a language for questions about data, and it has one address and one strict rule. Nobody can write something on the sheet that is not on the list. The list is the <b>schema</b>. It names all types and all fields. Here the comparison is even too weak, because the schema is checked by a program and can never be out of date.</p>
<h3>The words</h3>
<p>A <b>query</b> is a question, and a <b>mutation</b> changes something. For each field there can be a <b>resolver</b>, a function that brings its value. In Nest you write classes with <code>@ObjectType</code> and <code>@Field</code>, and Nest makes the schema from them. This way is named <i>code first</i>. The other way starts with a file in the language of GraphQL and is named <i>schema first</i>. I use the first one, since types and schema then cannot drift apart.</p>
[[gql]]
<h3>Start with the schema</h3>
<p>The first block of the output was written by Nest. An exclamation mark says that a value is always there. <code>[Dish!]!</code> means that there is always a list, and no hole in it. <code>order</code> has no exclamation mark, because an order that does not exist gives <code>null</code>. This is what we said with <code>nullable: true</code>. The words <i>in whole rupees</i> come from our code as well. Tools show them while somebody types a question.</p>
<p>Look for <code>cost</code>, the price that the restaurant pays itself. It is in the class but has no <code>@Field</code>. So it is not in the schema. In {{ch:nest-validate-config}} a field slipped out because nobody had removed it. Here a field stays inside until somebody lets it out.</p>
<h3>Follow the questions</h3>
<p>The first question wants the names on the menu, and gets only names. The second asks for the guest of order 1. In the log of the server you see <code>order() runs</code> and nothing else. The third question wants the order with its dish, and the menu too. One request brings two things that would have needed three routes. Now <code>dish()</code> runs as well. It is called only when somebody asks for the dish. The answer has the same shape as the question, and this is what makes it comfortable for the page.</p>
<p>The fourth question wants <code>cost</code>. The answer is a 400, and it says that the type <code>Dish</code> has no such field. No resolver ran. A typing mistake is found before anything happens. The mutation then places an order for Asha and asks for the number and the name of the dish in the same breath.</p>
<h3>An error with a 200</h3>
<p>The last mutation orders dish 9. There is no dish 9. Look at the status. It is 200, <code>data</code> is <code>null</code>, and a list named <code>errors</code> says what happened. The HTTP request was fine, and only a part of the answer failed. With two questions in one request, one can succeed and the other one fail, and a single status could not say this. So a page must look into <code>errors</code>, and so must your monitoring. A chart of status codes will be green while nobody can order anything. The word for the program is <code>extensions.code</code>. We set <code>NOT_FOUND</code> ourselves. If you throw a normal error, the code is <code>INTERNAL_SERVER_ERROR</code>.</p>
<h3>How a question is worked off</h3>
<p>The text is turned into a tree. The tree is checked against the schema. Then the program walks from the top to the leaves. For each field it calls the resolver with the object above it, <code>@Parent()</code>. If there is no resolver, it takes the property with the same name. Fields beside each other run at the same time. Only the top fields of a mutation run one after the other.</p>
<p>A small calculation shows where this is going. Fifty orders, each with its dish. The resolver <code>orders</code> runs once and <code>dish</code> runs fifty times. If each run asks the database, that is 51 questions. You know this number from {{ch:nest-data}}. The next part is about it.</p>
<h3>What you gain, and what you pay</h3>
<p>You gain when many different pages need different parts of the same data, and when the people who build the pages do not want to wait for a new route. Phones on slow networks gain, since there is one request in place of four. You pay with caches. A GET with an address can be kept by the browser and by every proxy. A POST with a text cannot. Files, streams and downloads fit badly. And the limits and locks need new thinking, as you will see.</p>
<p>For a service with one page and one team I would stay with REST. A wrong belief is that GraphQL replaces the database, or makes it possible to ask for anything. It is only a door. Behind it you still write every query yourself, and it can bring only what you have built a resolver for.</p>
''', qa=True, qa_why='Test a mutation that must fail, and look at the errors and not at the status. Test tools that only check for 200 will be green for every error.',
        kw=['GraphQL', '@nestjs/graphql', 'Apollo', 'code first', 'schema', 'resolver', '@ResolveField', '@Query', '@Mutation', '@ObjectType', 'nullable', 'over-fetching', 'errors with 200', 'REST or GraphQL']),

    part('loader', '🧺', 'One walk for all', '''
<p>In a shared flat live five people. In the evening each one needs something from the shop. The first goes and brings milk. The second goes and brings bread. The third goes for milk again, since he has not seen the first bottle. All of them are friendly and quick. But the way takes ten minutes. If one of them had waited at the door for a moment and asked around, he would have gone once, with one list, and milk would have been on it one time.</p>
<p>This is what the resolvers do. Each of the fifty orders asks for its dish and knows nothing about the others. The way to the shop is the way to the database. The helper at the door is the <b>DataLoader</b>, a small library that first came from Facebook. It collects wishes, strikes out the doubles and goes once. One detail is different in a program. The waiting at the door takes no time that you could measure. It is only a moment between two steps of the event loop.</p>
<h3>Count before you believe it</h3>
<p>The class <code>Db</code> counts all queries. There are two resolvers for the same thing. <code>slowDish</code> asks for itself, and <code>dish</code> gives its wish to a loader. For each run you see the first four queries in the log.</p>
[[loader]]
<h3>51 and 2</h3>
<p>The slow way needs 51 queries. One is for the orders and fifty are for the dishes. In the log they all look the same, only the number changes, and it repeats. There are just three dishes in the whole restaurant. The other way needs 2. The second query has <code>= any($1)</code> and a list, <code>[2,3,1]</code>. These are the three different numbers in the order in which they were first wanted.</p>
<p>Both answers are the same, letter for letter. No test that looks at the result can see a difference. On your laptop a query takes half a millisecond, so you do not feel it either. In production the database is on another machine. With 2 milliseconds for the way, 51 queries that run one after the other take 102 milliseconds. With a pool of ten connections, some run side by side, but this one guest then holds all ten.</p>
<div class="viz" data-viz="ndloader"></div>
<p>In the animation, take the middle way, which only remembers dishes. With three dishes it looks good, 4 queries. Now set the different dishes to 20. It is 21 again. Remembering helps when things repeat. Collecting helps always.</p>
<h3>The three rules of the function</h3>
<p>You write one function, and it gets a list of ids. It has to give back a list with the same length, in the same order. If id 2 is missing in the database, there must be a <code>null</code> at its place. PostgreSQL gives the rows in any order it likes. So the rows go into a <code>Map</code> first, and then we walk along the ids. If you forget this and return the rows as they come, the program runs without an error, and Ravi gets the dish of somebody else. In our example the ids were 2, 3, 1 and the rows would probably come as 1, 2, 3. All three would be wrong.</p>
<h3>Why a new loader for each request</h3>
<p>A loader remembers what it has fetched. Within one question this is right. If it lived longer, two bad things would happen. A dish that was changed would show its old price until the next restart. And worse, if the loader fetches things that depend on the user, the next user would get them from its memory. So it is made in <code>context</code>, a function that runs once for each request. All resolvers of this request share it, and then it is thrown away.</p>
<p>In {{ch:nest-start}} you saw providers with <code>Scope.REQUEST</code>. This would work too, but then Nest makes every resolver that uses it anew for each request. The way with the context is cheaper and is the usual one.</p>
<h3>How it knows when to go</h3>
<p>The first call of <code>load</code> does not start a query. It returns a promise and plans one step for the end of this moment. GraphQL calls the other 49 resolvers right after it, without a break. When all have made their wish, the event loop comes to the planned step. This is also the weak point. If one resolver waits for something before it calls <code>load</code>, it misses the walk, and there is a second one. This is not wrong, only slower. If you see three queries where you expect two, look for an <code>await</code> in front of <code>load</code>.</p>
<h3>One question deeper</h3>
<p>Orders with their dish, and each dish with its cook. With loaders these are three queries, one for each level, no matter how many orders there are. Without them it would be 1 + 50 + 50. For a list inside a list, such as the last three orders of each guest, the function needs a query that brings the top three for many guests at once. This is possible with a window function or <code>lateral</code>, and it is honest work. The loader collects for you, but it does not write your SQL.</p>
<h3>When you do not need it</h3>
<p>If a question always needs the dish, join it in the first query and leave the loader out. This is one query and not two. With GraphQL you often do not know it in advance, and that is why loaders and GraphQL are always named together. But the library has nothing to do with GraphQL. It helps in a REST route just as well, as soon as many places want one thing each.</p>
<p>The wrong belief is that a slow GraphQL server needs a faster database. First count the queries of one question. Very often there are hundreds of tiny ones, and each of them is very fast.</p>
''', qa=True, qa_why='Ask for 5 rows and for 50, and compare the number of queries. If it grows, somebody has forgotten a loader. This belongs into the automatic tests.',
        kw=['DataLoader', 'N+1 problem', 'batching', 'any($1)', 'context per request', 'cache per request', 'same order same length', '@Context', 'query count', 'resolver performance', 'lateral join']),

    part('limits', '⚖️', 'A price for every question', '''
<p>A photo shop has an offer. You pay ten rupees and get as many prints as you like. For years people bring twenty pictures. Then somebody comes with a small note. He wants one print of each picture, for each of his friends, and for each friend of those friends. It fits on a postcard. The man behind the counter reads it, nods and starts to work. Three days later he is still standing at the machine, and the queue goes around the house. The offer was not wrong. It just had no line that said how much is too much.</p>
<p>With REST, you know each question in advance. You have written the route yourself. With GraphQL, the question comes from outside, and the types often lead in a circle. A dish has orders, an order has dishes, and those have orders again. Nobody has to be evil for this. A tired colleague who puts one more level into his question is enough. The difference to the photo shop is that our counter can read the note completely before the first print is made.</p>
<h3>Seventy letters</h3>
<p>The next program has a menu, orders and dishes that lead to each other. There is no database, and it only counts how many objects are made. The limit can be switched off for the experiment.</p>
[[budget]]
<h3>The multiplication</h3>
<p>The honest question asks for 20 dishes with 5 orders each. That is 20 and 20 times 5, so 120 objects. The second one has 70 letters and asks for 40, then 40, then 40. The sum is 40 + 1,600 + 64,000 = 65,640 objects. The answer has about 650 kilobytes. With one more level it would be 2.6 million objects. A loader does not help here. There would be only four queries, but they would bring everything that you have.</p>
<p>With the limit, the same question is refused, and the number of objects is 0. The function <code>price</code> has looked at the text only. For each list it multiplies <code>first</code> with one plus the price of what is inside. In this program it finds exactly 65,640. In real life there may be fewer rows than asked for, so the price is the worst case. That is what you want to know before you begin.</p>
<p>The last question is flat. It asks thirty times for the menu, each time under another name. Such a name is an <b>alias</b>. A limit for the depth alone would let it pass, since it is only one level deep. A price sees 30 times 40, so 1,200 points. If you allow login over GraphQL, the same trick would let somebody try thirty passwords in one request, and a limit per request would count one.</p>
<div class="viz" data-viz="ndbudget"></div>
<p>Find the largest <code>first</code> that three levels can have with a budget of 1,000 points. It is 9, with 9 + 81 + 729 = 819. With 10, it is 1,110. So a budget of 1,000 is generous for normal pages and hard for nested ones. Look at the questions of your own pages, take the most expensive one, and allow about twice as much.</p>
<h3>What the big ones do</h3>
<p>GitHub has a public GraphQL API. Every list needs <code>first</code> or <code>last</code>, with at most 100. One question may touch at most <a href="https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api" target="_blank" rel="noopener">500,000 objects</a>. In addition each question has a price in points, and a user has 5,000 points per hour. A question that takes more than 10 seconds is stopped. You see three limits there, for one list, for one question and for one hour. I would copy this pattern. In Nest you can write the plugin as here, or use the package <code>graphql-query-complexity</code>, for which the <a href="https://docs.nestjs.com/graphql/complexity" target="_blank" rel="noopener">documentation</a> has a guide.</p>
<p>If only your own pages use the API, there is something stricter. You collect all questions when you build the pages and give each one a number. The server then accepts only these numbers. This is called <b>persisted queries</b> with an allow list. Nobody can ask anything new, and most of this part is no longer needed.</p>
<h3>Who may see a field</h3>
<p>The second question about safety is who may see what. With REST you put a guard on a route. With GraphQL there are many ways to the same field. The cost of a dish can be reached over the menu, over an order or over a guest. If the lock is on one of these ways, the others are open. So the lock belongs to the field itself.</p>
[[mask]]
<p>A guest asks for name and cost. He gets the names, <code>null</code> for the cost, and two errors, one for each dish. The kitchen gets all of it. The function <code>kitchenOnly</code> is a <b>field middleware</b>. It stands at the field, so it holds for every way. The field has to be <code>nullable</code>. Otherwise the <code>null</code> would not be allowed there, and GraphQL would remove the whole dish, then the list, and at the end the whole answer.</p>
<p>Global guards from {{ch:nest-auth}} work here too, but not without a change. For GraphQL there is no <code>switchToHttp().getRequest()</code>. You take the request from <code>GqlExecutionContext.create(context).getContext().req</code>. A guard that was made for HTTP only finds <code>undefined</code>, and depending on its code it lets everybody in or nobody.</p>
<h3>What an error gives away</h3>
<p>The third question in the output asks for the takings while the database is away. In the open module, the guest reads an address inside of our network and the name of a database user. GraphQL gives the text of every error to the outside. In HTTP routes Nest hides unknown errors. Here you have to do it, with <code>formatError</code>. The careful module writes the true text into its own log and sends a sentence without details.</p>
<p>The last line of each block asks for the schema itself. This is called <b>introspection</b>, and tools need it. Apollo switches it off when <code>NODE_ENV</code> is <code>production</code>. For a public API, leave it on. For a private one, switch it off, but do not count on it. It hides the list and does not lock the door. Whoever knows the name of a field can still ask for it.</p>
<h3>Which way for which work</h3>
<p>You now know four ways to bring data to a page. Take REST when there are few pages and the answers can be cached. Take GraphQL when many different pages want many different parts, and when you have time to build budgets and loaders. Take SSE when the server has news. Take a WebSocket when both sides talk often. You can mix them in one Nest app, and all four call the same services. The rule from the beginning of this module holds. A controller, a resolver and a gateway are thin, and the work is done behind them.</p>
<p>The wrong belief is that a limit for requests per minute protects a GraphQL server. The one request with 70 letters was within every such limit. Count the work and not the envelopes.</p>
''', qa=True, qa_why='Write the most expensive question that the schema allows and send it to a test system. Then ask for each secret field over every way that leads to it.',
        kw=['query complexity', 'query depth', 'alias', 'persisted queries', 'introspection', 'field middleware', 'formatError', 'GqlExecutionContext', 'rate limit', 'authorization per field', 'GitHub GraphQL limits', 'includeStacktraceInErrorResponses', 'denial of service']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Your notes service becomes alive, and it gets a second door. Plan about four hours.</p>
<div class="lab"><p><b>Lab: notes that appear by themselves.</b></p>
<ol><li>Write a page that asks for the list of notes every 5 seconds. Count the requests in a minute in the network tab of the browser.</li>
<li>Replace it with <code>@Sse</code> and <code>EventSource</code>. Send the present state as the first event.</li>
<li>Give each event the id of a row. Stop the server for ten seconds, add two notes with <code>psql</code>, start it, and see whether the page gets them.</li>
<li>Build a gateway with a ticket and a check of the origin. Let two users edit one note, and show who is there.</li>
<li>Start the service on two ports, open a page on each, and repair what no longer works.</li>
<li>Switch off the network of your phone while it shows the page. Find out after how many seconds the server knows it.</li>
<li>Add GraphQL for notes and their authors. Count the queries for 50 notes, then add a loader and a budget.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>A courier sends his position fifty times a second. The guest needs a new point on the map only a few times a second, but the last one has to be right.
<details class="sol"><summary>Solution</summary>[[courier]]<p>The route <i>all</i> passes on every position. The route <i>calm</i> uses <code>throttleTime</code> with 250 milliseconds. The first position goes out at once, then one at the end of each quarter of a second. The option <code>trailing: true</code> is the important one. Without it, the last position could be swallowed, and the courier on the map would stop a few metres before the house. Both guests see metre 50 at the end. One needed 50 messages for it and the other fewer than 10. If you send only the newest state, a slow guest can also not fall behind by hours.</p></details></div>
<div><b class="lv">Hard</b>A line is opened with a token that is good for ten minutes, and then it stays open for three days. Let the line live only as long as its token, and let the page send a fresh one.
<details class="sol"><summary>Solution</summary>[[expire]]<p>Each line has one timer. At the start it is short, and whoever shows no token is out after half a second. A good token sets the timer to the second in <code>exp</code>. A newer token moves it. The token lives for 2 seconds here. Meena sends her second one after a second and a half, so her line lives until about three and a half seconds. The code 4401 is our own choice, since the numbers from 4000 to 4999 are free for programs. The page sees this code and knows that it needs a new login and not just a new line. Remember that a dismissed cook keeps his line until the token ends. If this is too long, close his lines when you lock his account.</p></details></div>
<div><b class="lv">Hard</b>A page already speaks GraphQL. Give it the news about one order with a subscription, and refuse lines without a token.
<details class="sol"><summary>Solution</summary>[[sub]]<p>A <b>subscription</b> is the third kind of question. It stays open and gives an answer for each event. The server uses a WebSocket at the same address, with the protocol <code>graphql-transport-ws</code> from the package <code>graphql-ws</code>. <code>onConnect</code> gets the first message with the token and refuses the wrong one with 4403. The option <code>filter</code> decides who gets which event, so the change of order 2 is not sent. The bell here lives in one process. For two servers you need Redis behind it, as with the screens in the kitchen. If a page has only this one live thing, SSE is less work.</p></details></div>
</div>
''', qa=True, qa_why='The lab step with the phone is worth doing by hand once. No simulated break behaves quite like a real tunnel.',
        kw=['lab', 'throttleTime', 'token expiry', 'close code 4401', 'subscription', 'graphql-ws', 'onConnect', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>The father calls out when he sees the water, so the child does not have to ask. The line breaks in a tunnel, and the child says what it heard last. A pipe through the wall lets both sides speak, and the guest is checked before the pipe is opened. The desks in the hotel share a loudspeaker, and somebody knocks at quiet lines. Then the guest writes his plate himself. One person walks to the shop for all, and each question has a price before anybody starts to cook.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>the page waits for news that already happened</td><td>the first event does not tell the present state</td></tr>
<tr><td>everything arrives at once, at the end</td><td>a proxy or a compression collects the stream</td></tr>
<tr><td>the seventh tab hangs</td><td>HTTP/1.1 and its six connections</td></tr>
<tr><td>an event is missing after a break</td><td>no id of your own, or nobody reads <code>Last-Event-ID</code></td></tr>
<tr><td>only half of the users see the news</td><td>two servers, and news only in memory</td></tr>
<tr><td>a stranger gets an answer before he is thrown out</td><td>the check is in <code>handleConnection</code></td></tr>
<tr><td>people are online who are not there</td><td>no ping, no terminate</td></tr>
<tr><td>GraphQL is slow, and every query is fast</td><td>too many of them. Add a DataLoader</td></tr>
<tr><td>the wrong dish at the right order</td><td>the loader returned rows in the order of the database</td></tr>
<tr><td>the charts are green and nothing works</td><td>GraphQL errors have the status 200</td></tr></table></div>
<p>The service can now do everything that the restaurant wanted. In the next chapter it leaves your laptop. It learns to say whether it is healthy, to stop without breaking anything, and to tell what it is doing.</p>
''', kw=['recap', 'summary', 'troubleshooting SSE', 'troubleshooting WebSocket', 'troubleshooting GraphQL']),
]

INFO = {'title': 'Open lines and free questions', 'panels': [
    panel([['e', '📻'], ['t', '@Sse(":id/stream")', {'b': 1, 'size': 11}]], 'The server speaks', 'One question, many answers.', 'First the state, then the changes.'),
    panel([['e', '🔖'], ['t', 'Last-Event-ID: 6', {'b': 1, 'size': 11}]], 'After the tunnel', 'Every event has a number.', 'The server sends what was missed.'),
    panel([['e', '📡'], ['t', 'publish("news", ...)', {'b': 1, 'size': 11}]], 'Many servers', 'Redis is the loudspeaker.', 'A ping finds dead lines.'),
    panel([['e', '⚖️'], ['t', '40 × 40 × 40', {'b': 1, 'size': 11}]], 'The price', 'The guest writes the plate.', 'Count it before you cook.')],
    'remember': 'Choose the simplest line that does the work. Give events numbers, check the guest before the line opens, and try everything with two servers. In GraphQL, collect wishes with a loader and give each question a price.'}

REAL = [
    ['🔓', 'A line from a strange page', 'In February 2023, <a href="https://labs.snyk.io/resources/gitpod-remote-code-execution-vulnerability-websockets/" target="_blank" rel="noopener">Snyk showed that Gitpod accepted WebSockets from any origin</a>. One visit to a prepared page could give away the account. The report says it was repaired within one working day.'],
    ['⚖️', 'Three limits at GitHub', 'The <a href="https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api" target="_blank" rel="noopener">GraphQL API of GitHub</a> allows at most 100 things for each list, 500,000 for each question, and 5,000 points per hour for a user.'],
    ['📻', 'The rules of the stream', 'The <a href="https://html.spec.whatwg.org/multipage/server-sent-events.html" target="_blank" rel="noopener">HTML standard</a> describes how a browser reads events, waits and comes back with Last-Event-ID.'],
]

SAY = [
    say('top', 'Welcome', 'Until now the guest had to ask. In this chapter the server speaks first, and later the guest decides what is on his plate.',
        'अब तक guest को पूछना पड़ता था। इस chapter में server पहले बोलता है, और बाद में guest तय करता है कि plate में क्या हो।',
        'ಇಲ್ಲಿಯವರೆಗೆ guest ಕೇಳಬೇಕಿತ್ತು. ಈ chapter ನಲ್ಲಿ server ಮೊದಲು ಮಾತನಾಡುತ್ತದೆ, ನಂತರ plate ನಲ್ಲಿ ಏನಿರಬೇಕು ಎಂದು guest ನಿರ್ಧರಿಸುತ್ತಾನೆ.',
        'ଏପର୍ଯ୍ୟନ୍ତ guest କୁ ପଚାରିବାକୁ ପଡ଼ୁଥିଲା। ଏହି chapter ରେ server ଆଗ କଥା କହେ, ଏବଂ ପରେ plate ରେ କଣ ରହିବ guest ଠିକ କରେ।',
        'حتى الآن كان على الضيف أن يسأل. في هذا الفصل يتكلم الخادم أولاً، ثم يقرر الضيف ما في طبقه.',
        'Bisher musste der Gast fragen. In diesem Kapitel spricht zuerst der Server, und später bestimmt der Gast, was auf seinem Teller liegt.'),
    say('setup', 'Setup', 'You need the package ws, the Redis and the PostgreSQL from before, and the packages for GraphQL.',
        'आपको ws package, पहले वाले Redis और PostgreSQL, और GraphQL के packages चाहिए।',
        'ws package, ಹಿಂದಿನ Redis ಮತ್ತು PostgreSQL, ಮತ್ತು GraphQL packages ಬೇಕು.',
        'ws package, ଆଗର Redis ଓ PostgreSQL, ଏବଂ GraphQL packages ଦରକାର।',
        'تحتاج إلى حزمة ws و Redis و PostgreSQL السابقين وحزم GraphQL.',
        'Du brauchst das Paket ws, das Redis und das PostgreSQL von vorher und die Pakete für GraphQL.'),
    say('speak', 'The server speaks', 'The child does not have to ask every minute. The father calls out when he sees the sea.',
        'बच्चे को हर minute पूछना नहीं पड़ता। समुद्र दिखते ही पिता आवाज़ देते हैं।',
        'ಮಗು ಪ್ರತಿ ನಿಮಿಷ ಕೇಳಬೇಕಿಲ್ಲ. ಸಮುದ್ರ ಕಂಡಾಗ ಅಪ್ಪ ಕೂಗಿ ಹೇಳುತ್ತಾನೆ.',
        'ପିଲାକୁ ପ୍ରତି ମିନିଟ ପଚାରିବାକୁ ପଡ଼େ ନାହିଁ। ସମୁଦ୍ର ଦେଖିଲେ ବାପା ଡାକି କହନ୍ତି।',
        'لا يحتاج الطفل إلى السؤال كل دقيقة. ينادي الأب عندما يرى البحر.',
        'Das Kind muss nicht jede Minute fragen. Der Vater ruft, wenn er das Meer sieht.'),
    say('resume', 'The line breaks', 'After the tunnel, say what you heard last. The other side can go on from there if it has kept the story.',
        'Tunnel के बाद बताएँ कि आखिर में क्या सुना था। दूसरी तरफ़ कहानी सँभालकर रखी हो तो वहीं से आगे बढ़ती है।',
        'Tunnel ನಂತರ ಕೊನೆಗೆ ಏನು ಕೇಳಿದಿರಿ ಹೇಳಿ. ಕಥೆಯನ್ನು ಉಳಿಸಿಕೊಂಡಿದ್ದರೆ ಆ ಕಡೆಯವರು ಅಲ್ಲಿಂದ ಮುಂದುವರಿಸುತ್ತಾರೆ.',
        'Tunnel ପରେ ଶେଷରେ କଣ ଶୁଣିଥିଲେ କୁହନ୍ତୁ। କାହାଣୀ ରଖିଥିଲେ ଅନ୍ୟ ପକ୍ଷ ସେଠାରୁ ଆଗକୁ ବଢ଼େ।',
        'بعد النفق قل آخر ما سمعته. يستطيع الطرف الآخر أن يكمل من هناك إذا احتفظ بالقصة.',
        'Sag nach dem Tunnel, was du zuletzt gehört hast. Die andere Seite kann dort weitermachen, wenn sie die Geschichte aufgehoben hat.'),
    say('room', 'Both directions', 'A pipe through the wall is quick, but nobody looks at an envelope any more. Check the guest before the pipe is opened.',
        'दीवार के पार pipe तेज़ है, पर अब कोई लिफ़ाफ़ा नहीं देखता। Pipe खुलने से पहले guest को जाँचें।',
        'ಗೋಡೆಯ ಮೂಲಕ pipe ವೇಗ, ಆದರೆ ಯಾರೂ ಲಕೋಟೆ ನೋಡುವುದಿಲ್ಲ. Pipe ತೆರೆಯುವ ಮೊದಲು guest ಅನ್ನು ಪರೀಕ್ಷಿಸಿ.',
        'କାନ୍ଥ ଦେଇ pipe ଦ୍ରୁତ, କିନ୍ତୁ କେହି ଲଫାପା ଦେଖନ୍ତି ନାହିଁ। Pipe ଖୋଲିବା ପୂର୍ବରୁ guest କୁ ଯାଞ୍ଚ କରନ୍ତୁ।',
        'الأنبوب عبر الجدار سريع، لكن لا أحد ينظر إلى الظرف بعد ذلك. افحص الضيف قبل فتح الأنبوب.',
        'Ein Rohr durch die Wand ist schnell, aber niemand schaut mehr auf einen Umschlag. Prüfe den Gast, bevor das Rohr aufgeht.'),
    say('servers', 'Several servers', 'Two desks with two lists need a loudspeaker between them. And knock now and then, to find out who is still there.',
        'दो desk और दो lists के बीच एक loudspeaker चाहिए। और कभी कभी दस्तक दें, ताकि पता चले कौन अब भी है।',
        'ಎರಡು desk, ಎರಡು ಪಟ್ಟಿಗಳ ನಡುವೆ loudspeaker ಬೇಕು. ಆಗಾಗ ಬಾಗಿಲು ತಟ್ಟಿ, ಯಾರು ಇನ್ನೂ ಇದ್ದಾರೆ ತಿಳಿಯಿರಿ.',
        'ଦୁଇ desk ଓ ଦୁଇ ତାଲିକା ମଧ୍ୟରେ loudspeaker ଦରକାର। ବେଳେବେଳେ ବାଡ଼ାନ୍ତୁ, କିଏ ଅଛି ଜାଣିବା ପାଇଁ।',
        'مكتبان بقائمتين يحتاجان إلى مكبر صوت بينهما. واطرق الباب من حين لآخر لتعرف من ما زال موجوداً.',
        'Zwei Schalter mit zwei Listen brauchen einen Lautsprecher dazwischen. Und klopfe ab und zu, um zu hören, wer noch da ist.'),
    say('graphql', 'GraphQL', 'The guest writes on a sheet what he wants, and exactly that comes. An error can come with the status 200.',
        'Guest कागज़ पर लिखता है कि उसे क्या चाहिए, और वही आता है। Error status 200 के साथ भी आ सकता है।',
        'Guest ತನಗೆ ಬೇಕಾದದ್ದನ್ನು ಹಾಳೆಯಲ್ಲಿ ಬರೆಯುತ್ತಾನೆ, ಅದೇ ಬರುತ್ತದೆ. Error, status 200 ಜೊತೆಗೂ ಬರಬಹುದು.',
        'Guest କାଗଜରେ ଯାହା ଦରକାର ଲେଖେ, ଠିକ ସେହି ଆସେ। Error, status 200 ସହ ମଧ୍ୟ ଆସିପାରେ।',
        'يكتب الضيف على ورقة ما يريده فيأتي ذلك بالضبط. وقد يأتي الخطأ مع الحالة 200.',
        'Der Gast schreibt auf ein Blatt, was er will, und genau das kommt. Ein Fehler kann mit dem Status 200 kommen.'),
    say('loader', 'One walk', 'Wait a moment at the door and collect the wishes. Then one person walks to the shop once.',
        'दरवाज़े पर पल भर रुककर सबकी ज़रूरतें लिख लें। फिर एक ही व्यक्ति एक बार दुकान जाता है।',
        'ಬಾಗಿಲ ಬಳಿ ಒಂದು ಕ್ಷಣ ಕಾದು ಎಲ್ಲರ ಬೇಡಿಕೆ ಸಂಗ್ರಹಿಸಿ. ನಂತರ ಒಬ್ಬರು ಒಮ್ಮೆ ಅಂಗಡಿಗೆ ಹೋಗುತ್ತಾರೆ.',
        'ଦ୍ୱାରରେ ମୁହୂର୍ତ୍ତେ ରହି ସମସ୍ତଙ୍କ ଆବଶ୍ୟକତା ସଂଗ୍ରହ କରନ୍ତୁ। ତାପରେ ଜଣେ ଥରେ ଦୋକାନ ଯାଏ।',
        'انتظر لحظة عند الباب واجمع الطلبات. ثم يذهب شخص واحد إلى المتجر مرة واحدة.',
        'Warte einen Moment an der Tür und sammle die Wünsche. Dann geht einer einmal zum Laden.'),
    say('limits', 'A price', 'A question on a postcard can keep the kitchen busy for days. Count its price before you begin.',
        'Postcard जितना सवाल kitchen को कई दिन व्यस्त रख सकता है। शुरू करने से पहले उसका दाम गिनें।',
        'Postcard ನಷ್ಟು ಪ್ರಶ್ನೆ kitchen ಅನ್ನು ದಿನಗಟ್ಟಲೆ ಕೆಲಸದಲ್ಲಿಡಬಹುದು. ಪ್ರಾರಂಭಿಸುವ ಮೊದಲು ಬೆಲೆ ಲೆಕ್ಕಿಸಿ.',
        'Postcard ଭଳି ଛୋଟ ପ୍ରଶ୍ନ kitchen କୁ ଅନେକ ଦିନ ବ୍ୟସ୍ତ ରଖିପାରେ। ଆରମ୍ଭ ପୂର୍ବରୁ ତାର ଦାମ ଗଣନ୍ତୁ।',
        'سؤال بحجم بطاقة بريدية قد يشغل المطبخ أياماً. احسب ثمنه قبل أن تبدأ.',
        'Eine Frage auf einer Postkarte kann die Küche tagelang beschäftigen. Berechne ihren Preis, bevor du anfängst.'),
    say('lab', 'Lab', 'Make your notes appear by themselves. Then break the line on purpose and see what is missing.',
        'अपने notes को अपने आप दिखाएँ। फिर line जानबूझकर तोड़ें और देखें क्या छूटा।',
        'Notes ತಾವಾಗಿಯೇ ಕಾಣುವಂತೆ ಮಾಡಿ. ನಂತರ ಬೇಕೆಂದೇ line ಮುರಿದು ಏನು ಕಾಣೆಯಾಗಿದೆ ನೋಡಿ.',
        'Notes କୁ ନିଜେ ନିଜେ ଦେଖାନ୍ତୁ। ତାପରେ line ଜାଣିଶୁଣି ଭାଙ୍ଗି ଦେଖନ୍ତୁ କଣ ହଜିଛି।',
        'اجعل ملاحظاتك تظهر من تلقاء نفسها. ثم اقطع الخط عمداً وانظر ما الذي ينقص.',
        'Lass deine Notizen von selbst erscheinen. Unterbrich dann absichtlich die Leitung und sieh nach, was fehlt.'),
    say('recap', 'Recap', 'A line, a number for each event, a loudspeaker, a loader and a price. These five keep live services and GraphQL calm.',
        'Line, हर event का number, loudspeaker, loader और दाम। ये पाँच live services और GraphQL को शांत रखते हैं।',
        'Line, ಪ್ರತಿ event ಗೆ ಸಂಖ್ಯೆ, loudspeaker, loader ಮತ್ತು ಬೆಲೆ. ಈ ಐದು live services ಮತ್ತು GraphQL ಅನ್ನು ಶಾಂತವಾಗಿಡುತ್ತವೆ.',
        'Line, ପ୍ରତି event ର ସଂଖ୍ୟା, loudspeaker, loader ଓ ଦାମ। ଏହି ପାଞ୍ଚ live services ଓ GraphQL କୁ ଶାନ୍ତ ରଖେ।',
        'خط ورقم لكل حدث ومكبر صوت ومجمّع وثمن. هذه الخمسة تبقي الخدمات الحية و GraphQL هادئة.',
        'Eine Leitung, eine Nummer für jedes Ereignis, ein Lautsprecher, ein Loader und ein Preis. Diese fünf halten Live-Dienste und GraphQL ruhig.'),
    say('practice', 'Practice', 'Read a stream by hand, resume after a break, collect wishes and count the price of a question.',
        'Stream को खुद पढ़ें, टूटने के बाद आगे बढ़ें, ज़रूरतें इकट्ठा करें और सवाल का दाम गिनें।',
        'Stream ಅನ್ನು ಸ್ವತಃ ಓದಿ, ಮುರಿದ ನಂತರ ಮುಂದುವರಿಸಿ, ಬೇಡಿಕೆ ಸಂಗ್ರಹಿಸಿ, ಪ್ರಶ್ನೆಯ ಬೆಲೆ ಲೆಕ್ಕಿಸಿ.',
        'Stream କୁ ନିଜେ ପଢ଼ନ୍ତୁ, ଭାଙ୍ଗିବା ପରେ ଆଗକୁ ବଢ଼ନ୍ତୁ, ଆବଶ୍ୟକତା ସଂଗ୍ରହ କରି ପ୍ରଶ୍ନର ଦାମ ଗଣନ୍ତୁ।',
        'اقرأ التدفق يدوياً، وأكمل بعد الانقطاع، واجمع الطلبات، واحسب ثمن السؤال.',
        'Lies einen Strom von Hand, mach nach einer Unterbrechung weiter, sammle Wünsche und berechne den Preis einer Frage.'),
]

QUIZ = spread([
    quiz('e', 'A page only shows how far a report is, in percent. Which way fits best?', ['Server-sent events', 'WebSocket', 'A GraphQL mutation', 'A new page load every second'], 0, 'In how many directions do data flow?', 'Only the server has news. SSE is normal HTTP and comes back by itself after a break. A WebSocket would work and needs more code.'),
    quiz('e', 'What ends one event in the text of a stream?', ['An empty line', 'A comma', 'The end of the connection', 'A closing bracket'], 0, 'Look at the lines that were printed.', 'The fields stand one below the other, and an empty line says that this event is complete. Without it the browser keeps waiting and shows nothing.'),
    quiz('e', 'A GraphQL mutation fails because the dish does not exist. Which status does the HTTP answer have?', ['200, with a list named errors', '404', '500', '204'], 0, 'Did the HTTP request itself work?', 'The request was understood and worked off. One field failed, and this is written in errors. So look there and not at the status.'),
    quiz('m', 'The stream sends no id of its own, and Nest numbers the events. Why can the page not resume with these numbers?', ['The counter starts at 1 again for each connection', 'Browsers ignore numbers from Nest', 'The numbers are random', 'Last-Event-ID allows only text'], 0, 'Who owns the counter?', 'Each connection counts for itself. Number 2 of the old line has nothing to do with number 2 in your table. Use the id of the row.'),
    quiz('m', 'The token is checked in an async <code>handleConnection</code>. What can a stranger do?', ['Send messages that are handled before the check is done', 'Nothing, Nest waits for the check', 'Stay for ever', 'Read the token of others'], 0, 'Does Nest wait for this method?', 'The line is open while the check still runs, and messages are handled in the meantime. Check in the handshake or in a guard for the messages.'),
    quiz('m', 'Why must a WebSocket server look at the header Origin when the login is a cookie?', ['CORS does not protect WebSockets, and the browser may send the cookie from a strange page', 'The library needs it to open the line', 'It contains the password', 'Without it there is no encryption'], 0, 'What stops another site from opening a line?', 'Nothing stops it except your check. The browser fills in Origin itself, and the page cannot change it.'),
    quiz('m', 'Since a second server runs, about half of the screens miss the news. What is missing?', ['Something all servers listen to, such as Redis pub/sub', 'More memory', 'A longer token', 'A faster load balancer'], 0, 'Where is the list of the lines?', 'Each server can write only to its own lines. The news have to reach all servers first.'),
    quiz('m', 'The function of a DataLoader gets the ids 5, 2 and 9. Dish 2 was deleted. What must it return?', ['Dish 5, null, dish 9', 'Dish 5, dish 9', 'Dish 9, dish 5', 'An error for all'], 0, 'How does the loader know which answer belongs to whom?', 'It goes by the place in the list. A shorter list or another order would give answers to the wrong wishes.'),
    quiz('h', 'A question has only one level, but it asks for the menu 200 times under different names. Which limit catches it?', ['A price for the whole question', 'A limit for the depth', 'A limit for requests per minute', 'A larger pool'], 0, 'How deep is it, and how many requests are there?', 'It is one request and one level deep, so the other limits let it pass. The price adds up all 200.'),
    quiz('h', 'A field with a lock is not nullable. A guest asks for it in a list of dishes that is not nullable either. What does he get?', ['No data at all, and an error', 'The dishes without this field', 'An empty text in the field', 'The locked value'], 0, 'Where can the null go?', 'null is not allowed at this place, so GraphQL moves it upward, to the dish, to the list and to the top. Make fields with a lock nullable.'),
    quiz('h', '30,000 pages come back 3 seconds after a deploy, and the server falls down again. What helps?', ['A different pause for each page', 'A shorter pause for all', 'Sticky sessions', 'A larger limit for messages'], 0, 'What is the trouble, the number or the moment?', 'All come in the same second. If the pauses are spread over ten seconds, there are about 3,000 per second.'),
    quiz('x', 'The code reads the past events from the database with <code>await</code>, then it starts to listen. Once in a while an event is missing. When does it get lost?', ['When it happens between the reading and the listening', 'When two events have the same time', 'When the page is slow', 'When Redis is full'], 0, 'What happens during the await?', 'Such an event is too late for the reading and too early for the listening. Listen first and collect, then read, and remove doubles by their number.'),
])

CALC = [
    calc('e', '200 guests wait for 10 minutes, and each page asks every 5 seconds. How many requests per second does the server get?', '40', 'How many requests does one guest send per second?', ['<span class="eq">200 / 5 = 40</span>', 'The 10 minutes do not matter for the rate.']),
    calc('e', 'A question brings 80 orders. Each order asks for its guest and for its dish, without a loader. How many queries are there?', '161', 'One for the list, and then two for each order.', ['<span class="eq">1 + 80 + 80 = 161</span>', 'With two loaders there would be 3.']),
    calc('m', 'A question asks for 10 guests, 20 orders for each, and 5 dishes for each order. How many objects can it bring?', '1210', 'Add up the levels.', ['<span class="eq">10 + 10 × 20 + 10 × 20 × 5</span>', '<span class="eq">10 + 200 + 1000 = 1210</span>']),
    calc('m', 'The server knocks every 25 seconds and ends a line that did not answer the last knock. A phone dies one second after it has answered. How many seconds later is its line ended?', '49', 'The next knock finds the mark of the last answer still there.', ['The answer came right after a knock, at second 0, and the phone dies at second 1.', 'At second 25 the mark is there, it is removed, and a new ping is sent.', 'At second 50 there is no mark, so the line is ended.', '<span class="eq">50 − 1 = 49</span>']),
    calc('m', 'A server sends 30 kB per second to a guest who reads 5 kB per second. The limit for waiting data is 4,000 kB. After how many seconds is he dropped?', '160', 'How fast does the pile grow?', ['<span class="eq">30 − 5 = 25</span> kB per second', '<span class="eq">4000 / 25 = 160</span>']),
    calc('h', 'A question goes three levels deep, with the same <code>first</code> everywhere. The budget is 500 points. What is the largest <code>first</code> that is allowed?', '7', 'Try n + n² + n³.', ['<span class="eq">7 + 49 + 343 = 399</span>', '<span class="eq">8 + 64 + 512 = 584</span> is too much']),
]

EX = [
    ex('parse', 'e', 'Read a stream by hand', '<p>Write <code>events(text)</code>. It turns the text of a stream into a list of objects with the fields that were sent. An empty line ends an event. A line that begins with a colon is a comment and is ignored. A block without any field gives no event. After the colon there is always one space.</p>',
       'function events(text) {\n  \n}\n',
       [('events("id: 1\\ndata: Idli\\n\\nid: 2\\ndata: Vada\\n\\n")', [{'id': '1', 'data': 'Idli'}, {'id': '2', 'data': 'Vada'}]),
        ('events(": still here\\n\\nevent: state\\ndata: a: b\\n\\n")', [{'event': 'state', 'data': 'a: b'}]), ('events("")', [])],
       'function events(text) {\n  const list = [];\n  for (const block of text.split("\\n\\n")) {\n    const event = {};\n    for (const line of block.split("\\n")) {\n      const at = line.indexOf(": ");\n      if (at > 0) event[line.slice(0, at)] = line.slice(at + 2);\n    }\n    if (Object.keys(event).length) list.push(event);\n  }\n  return list;\n}',
       hint='Split at two line ends, then at one. The first colon divides name and value.', why='A comment has its colon at place 0, so at is not greater than 0.'),
    ex('missed', 'm', 'What did I miss', '<p>Write <code>catchUp(log, last)</code>. <code>log</code> is the list of kept events, sorted by <code>id</code>, without gaps. <code>last</code> is the last number that the page has seen. Return the list of the ids to send. If events were thrown away that the page has not seen, return <code>"reload"</code>.</p>',
       'function catchUp(log, last) {\n  \n}\n',
       [('catchUp([{ id: 3 }, { id: 4 }, { id: 5 }], 4)', [5]), ('catchUp([{ id: 3 }, { id: 4 }], 2)', [3, 4]), ('catchUp([{ id: 8 }, { id: 9 }], 4)', 'reload'), ('catchUp([{ id: 8 }, { id: 9 }], 9)', []), ('catchUp([], 0)', [])],
       'function catchUp(log, last) {\n  if (log.length && log[0].id > last + 1) return "reload";\n  return log.filter(e => e.id > last).map(e => e.id);\n}',
       hint='Compare the oldest kept number with last + 1.', why='The page has a gap exactly when the oldest kept event is not the next one or an older one.'),
    ex('collect', 'h', 'A small loader', '<p>Write <code>makeLoader(fetchMany)</code>. It returns a function <code>load(id)</code> that gives a promise. All calls in the same moment are answered with one call of <code>fetchMany(ids)</code>, which gets each id once and returns a promise for the values in the same order. An id that was asked for before is not fetched again.</p>',
       'function makeLoader(fetchMany) {\n  \n}\n',
       [('(async () => { const calls = []; const load = makeLoader(async ids => { calls.push(ids); return ids.map(i => "dish " + i); }); const got = await Promise.all([load(2), load(3), load(2)]); return [got, calls]; })()', [['dish 2', 'dish 3', 'dish 2'], [[2, 3]]]),
        ('(async () => { const calls = []; const load = makeLoader(async ids => { calls.push(ids); return ids.map(i => i * 10); }); await load(1); const b = await Promise.all([load(1), load(4)]); return [b, calls]; })()', [[10, 40], [[1], [4]]])],
       'function makeLoader(fetchMany) {\n  const known = new Map();\n  let wishes = [];\n  return function load(id) {\n    if (known.has(id)) return known.get(id);\n    if (wishes.length === 0) queueMicrotask(async () => {\n      const batch = wishes;\n      wishes = [];\n      const values = await fetchMany(batch.map(w => w.id));\n      batch.forEach((w, i) => w.resolve(values[i]));\n    });\n    const { promise, resolve } = Promise.withResolvers();\n    wishes.push({ id, resolve });\n    known.set(id, promise);\n    return promise;\n  };\n}',
       hint='The first wish plans one step with queueMicrotask. The others only join the list.', why='The real library waits a little longer than one microtask, so that wishes behind other promises are collected too, and it handles errors.'),
    ex('cost', 'h', 'The price of a question', '<p>A question is a tree. Each node has <code>first</code>, the number of things that are asked for, and <code>inside</code>, a list of further nodes. Write <code>cost(nodes)</code>. It returns how many things can be fetched in all.</p>',
       'function cost(nodes) {\n  \n}\n',
       [('cost([{ first: 20, inside: [{ first: 5, inside: [] }] }])', 120), ('cost([{ first: 40, inside: [{ first: 40, inside: [{ first: 40, inside: [] }] }] }])', 65640), ('cost([{ first: 3, inside: [] }, { first: 4, inside: [{ first: 1, inside: [] }, { first: 2, inside: [] }] }])', 19), ('cost([])', 0)],
       'function cost(nodes) {\n  return nodes.reduce((sum, n) => sum + n.first * (1 + cost(n.inside)), 0);\n}',
       hint='A node costs first times (1 plus the cost of its inside).', why='The second test is the question with 70 letters from this chapter.'),
]

T = {
    'slug': 'nest-realtime-graphql', 'title': 'Live updates and GraphQL in NestJS: SSE, WebSockets, DataLoader and a budget', 'short': 'NestJS live, GraphQL', 'emoji': '📡',
    'module': MODULE, 'minutes': 80, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz3.js'], 'added': '2026-12-25',
    'lead': 'Until now the server only answered. In this chapter it calls out when the food is ready, and later the guest writes on a sheet what he wants to know. You will see a dosa that is missing on the kitchen screen without any error, a stranger who reads the takings before he is thrown out, four screens of which two stay dark, 51 queries that become 2, and a question of 70 letters that asks for 65,640 things.',
    'desc': 'Real time and GraphQL in NestJS 12: server-sent events with @Sse and Last-Event-ID, WebSocket gateways with the ws adapter, tickets and origin checks, rooms, Redis pub/sub for several servers, ping and slow clients, code first GraphQL with Apollo, DataLoader against N+1, query cost limits, field permissions, error masking and subscriptions.',
    'summary': 'Five questions against one open line, an event that is lost in a tunnel, a door with tickets and rooms, a lock that comes too late, two servers with and without a loudspeaker, a phone that does not answer, a schema written by Nest, an error with the status 200, 51 and 2 queries, a price for each question, a field for the kitchen only, a calm courier, a line that ends with its token and a subscription.',
    'keywords': ['NestJS WebSocket', 'server-sent events', 'SSE', '@Sse', 'Last-Event-ID', '@WebSocketGateway', 'ws', 'Redis pub/sub', 'heartbeat', 'GraphQL', '@nestjs/graphql', 'Apollo Server', 'DataLoader', 'N+1', 'query complexity', 'subscription'],
    'qa_intro': 'Live features fail in ways that a normal test does not see. Read the parts on the broken line and on several servers first, and keep a phone with a switched off network on your desk.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
