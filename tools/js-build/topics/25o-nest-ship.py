# Chapter: NestJS 12 in production. Terminus health checks, a clean stop, event loop lag and worker threads, OpenTelemetry traces
# with pg spans, the three HTTP adapters, the way from NestJS 11 to 12 (backend/nest11), an image and a rolling deploy.
# Every program is compiled and run, the Dockerfile and the Kubernetes file are shown only.
# Widgets: assets/nodeviz3.js (ndprobe, ndstop, ndlag, ndtrace, ndroll).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}


def run(c, script='run.mjs'):
    c.update(pre=f'tsc -p . && node {script}', shown_cmd=f'$ npx tsc -p .\n$ node {script}')
    return c


CODES['health'] = run(nest({'src/app.module.ts': r'''
import { Controller, Get, Inject, Module, type OnApplicationShutdown } from "@nestjs/common";
import { HealthCheck, HealthCheckService, HealthIndicatorService, TerminusModule } from "@nestjs/terminus";
import pg from "pg";

const POOL = Symbol("pool");

@Controller("health")
export class HealthController {
  constructor(private readonly health: HealthCheckService, private readonly indicator: HealthIndicatorService, @Inject(POOL) private readonly pool: pg.Pool) {}

  @Get("live") @HealthCheck() live() { return this.health.check([]); }       // is the process alive, nothing else

  @Get("ready") @HealthCheck() ready() {                                     // can it serve a guest right now
    return this.health.check([
      () => this.indicator.check("database").attempt(() => this.pool.query("select 1"))
        .withSuccessData(() => ({})).withTimeout("500ms"),                   // without it the whole pg result is published
    ]);
  }
}
@Module({
  imports: [TerminusModule.forRoot({ errorLogStyle: "json", logger: false })],
  controllers: [HealthController],
  providers: [{ provide: POOL, useFactory: () => {
    const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 2 });
    pool.on("error", () => {});                                              // an idle connection was lost, the next query will tell
    return pool;
  } }],
})
export class AppModule implements OnApplicationShutdown {
  constructor(@Inject(POOL) private readonly pool: pg.Pool) {}
  onApplicationShutdown() { return this.pool.end(); }
}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule, { logger: false });
app.enableShutdownHooks();
await app.listen(Number(process.env.PORT ?? 0));
process.send?.(app.getHttpServer().address().port);
''', 'run.mjs': r'''
import { fork } from "node:child_process";
import { once } from "node:events";
import net from "node:net";

// a small gate in front of PostgreSQL, so that we can close it
const real = new URL(process.env.DATABASE_URL), sockets = new Set();
let mode = "open";
const gate = net.createServer(guest => {
  sockets.add(guest); guest.on("error", () => {});
  if (mode === "closed") return guest.destroy();
  if (mode === "silent") return;                                             // takes the call and says nothing
  const db = net.connect(Number(real.port), real.hostname).on("error", () => {});
  sockets.add(db); guest.pipe(db); db.pipe(guest);
}).listen(0);
await once(gate, "listening");
const url = new URL(real); url.hostname = "localhost"; url.port = gate.address().port;
const turn = to => { mode = to; for (const s of sockets) s.destroy(); sockets.clear(); };

const server = fork("dist/main.js", { env: { ...process.env, DATABASE_URL: String(url) } });
const [port] = await once(server, "message");
for (const state of ["open", "closed", "silent", "open"]) {
  turn(state);
  console.log(`--- the way to the database is ${state}`);
  for (const path of ["live", "ready"]) {
    const from = Date.now(), res = await fetch(`http://localhost:${port}/health/${path}`), { status, details } = await res.json();
    const took = Date.now() - from;
    console.log(path.padEnd(5), res.status, status.padEnd(5), JSON.stringify(details, (key, value) => key === "responseTime" ? undefined : value), took > 400 ? "| after half a second" : "");
  }
}
server.kill(); gate.close(); turn("closed");
process.exit(0);
'''}, 'Two questions about health', db=True, show=['src/app.module.ts', 'run.mjs']))

CODES['stop'] = run(nest({'src/server.ts': r'''
import "reflect-metadata";
import { type BeforeApplicationShutdown, Controller, Get, Module, type OnApplicationShutdown, type OnModuleDestroy } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { HealthCheck, HealthCheckService, TerminusModule } from "@nestjs/terminus";
import { setTimeout as sleep } from "node:timers/promises";

const careful = process.argv[2] === "careful";

@Controller()
class AppController implements OnModuleDestroy, BeforeApplicationShutdown, OnApplicationShutdown {
  constructor(private readonly health: HealthCheckService) {}
  @Get("health/ready") @HealthCheck() ready() { return this.health.check([]); }
  @Get("menu") menu() { return "Idli"; }
  @Get("bill") async bill() { await sleep(1000); return "300 rupees"; }      // somebody is paying just now

  onModuleDestroy() { console.log("  hook: onModuleDestroy"); }
  beforeApplicationShutdown(signal?: string) { console.log("  hook: beforeApplicationShutdown,", signal); }
  onApplicationShutdown() { console.log("  hook: onApplicationShutdown, now close the database"); }
}
@Module({ imports: [TerminusModule.forRoot({ gracefulShutdownTimeoutMs: careful ? 600 : 0, logger: false })], controllers: [AppController] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
if (careful) app.enableShutdownHooks();
await app.listen(0);
process.send!(app.getHttpServer().address().port);
''', 'run.mjs': r'''
import { fork } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";

for (const way of ["careless", "careful"]) {
  console.log("---", way);
  const server = fork("dist/server.js", [way]), [port] = await once(server, "message");
  const ask = async path => {
    try { const res = await fetch(`http://localhost:${port}/${path}`, { headers: { connection: "close" } }); return `${res.status} ${(await res.text()).slice(0, 40)}`; }
    catch (e) { return "no answer, " + e.cause.code; }
  };
  const bill = ask("bill").then(answer => console.log("the guest who is paying:", answer));
  await sleep(200);
  console.log("SIGTERM");
  const gone = once(server, "exit");
  server.kill("SIGTERM");
  await sleep(200);
  console.log("0.2 s later, ready:", await ask("health/ready"));
  console.log("0.2 s later, menu: ", await ask("menu"));
  await bill;
  const [code, signal] = await gone;
  console.log("the process ended,", signal ?? "code " + code);
}
'''}, 'A deploy while somebody pays', show=['src/server.ts', 'run.mjs']))

CODES['lag'] = run(nest({'src/report.ts': r'''
import { isMainThread, parentPort, workerData } from "node:worker_threads";

export function report(rows: number) {                                       // adds up a year, about half a second of pure thinking
  let sum = 0;
  for (let i = 0; i < rows; i++) sum = (sum + Math.sqrt(i) * 31) % 1_000_003;
  return Math.round(sum);
}
if (!isMainThread) parentPort!.postMessage(report(workerData as number));
''', 'src/server.ts': r'''
import "reflect-metadata";
import { Controller, Get, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { monitorEventLoopDelay } from "node:perf_hooks";
import { Worker } from "node:worker_threads";
import { report } from "./report.js";

const ROWS = Number(process.argv[2]);
const delay = monitorEventLoopDelay({ resolution: 10 });
delay.enable();

@Controller()
class AppController {
  @Get("menu") menu() { return "Idli"; }
  @Get("report/here") here() { return report(ROWS); }
  @Get("report/worker") worker() {
    return new Promise<number>((done, fail) => new Worker(new URL("./report.js", import.meta.url), { workerData: ROWS }).once("message", done).once("error", fail));
  }
  @Get("lag") lag() { const longest = delay.max / 1e6; delay.reset(); return { longest }; }
}
@Module({ controllers: [AppController] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(0);
process.send!(app.getHttpServer().address().port);
''', 'run.mjs': r'''
import { fork } from "node:child_process";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import { report } from "./dist/report.js";

let rows = 5e6;                                                              // find a size that takes about half a second on this computer
for (let took = 0; took < 500; ) { const from = performance.now(); report(rows); took = performance.now() - from; if (took < 500) rows *= Math.max(1.2, 520 / took); }

const server = fork("dist/server.js", [String(Math.round(rows))]), [port] = await once(server, "message");
const get = async path => (await fetch(`http://localhost:${port}/${path}`)).json().catch(() => null);
const word = ms => ms < 100 ? "less than 0.1 s" : ms < 300 ? "0.1 to 0.3 s" : "more than 0.3 s";
await get("menu"); await get("report/worker"); await sleep(50);

for (const way of ["here", "worker"]) {
  await get("lag");
  const big = get("report/" + way);
  await sleep(20);
  const waits = await Promise.all(Array.from({ length: 10 }, async () => {
    const from = performance.now(); await get("menu"); return performance.now() - from;
  }));
  await big;
  console.log(`report/${way.padEnd(6)} | slowest of 10 guests who want the menu: ${word(Math.max(...waits))} | longest delay of the loop: ${word((await get("lag")).longest)}`);
}
server.kill();
'''}, 'One guest thinks, and all wait', show=['src/report.ts', 'src/server.ts', 'run.mjs']))

CODES['trace'] = run(nest({'src/tracing.ts': r'''
import { registerInstrumentations } from "@opentelemetry/instrumentation";
import { ExpressInstrumentation, ExpressLayerType } from "@opentelemetry/instrumentation-express";
import { HttpInstrumentation } from "@opentelemetry/instrumentation-http";
import { PgInstrumentation } from "@opentelemetry/instrumentation-pg";
import { NodeSDK } from "@opentelemetry/sdk-node";
import { BatchSpanProcessor, type ReadableSpan, type SpanExporter } from "@opentelemetry/sdk-trace";

/** Prints a finished trace as a tree. In production an OTLPTraceExporter stands here and sends it to Jaeger or a service. */
class Printer implements SpanExporter {
  export(spans: ReadableSpan[], done: (r: { code: number }) => void) {
    const show = (parent: string | undefined, depth: number) => spans.filter(s => s.parentSpanContext?.spanId === parent)
      .sort((a, b) => a.startTime[0] - b.startTime[0] || a.startTime[1] - b.startTime[1]).forEach(s => {
        const ms = s.duration[0] * 1000 + s.duration[1] / 1e6;
        const detail = s.attributes["db.query.text"] ?? s.attributes["menu.dish"];
        console.log(ms >= 100 ? "slow " : "quick", "  ".repeat(depth) + s.name + (detail ? " | " + detail : ""));
        show(s.spanContext().spanId, depth + 1);
      });
    const inside = new Set(spans.map(s => s.spanContext().spanId));
    for (const id of new Set(spans.map(s => s.parentSpanContext?.spanId).filter(id => !id || !inside.has(id)))) show(id, 1);
    done({ code: 0 });
  }
  async shutdown() {}
}
const ignore = (path?: string) => path?.startsWith("/health") ?? false;      // nobody wants a trace of every health check
export const sdk = new NodeSDK({
  serviceName: "menu-service",
  spanProcessors: [new BatchSpanProcessor({ exporter: new Printer(), scheduledDelayMillis: 60_000 })],
  instrumentations: [
    new HttpInstrumentation({ ignoreIncomingRequestHook: req => ignore(req.url) }),
    new ExpressInstrumentation({ ignoreLayersType: [ExpressLayerType.MIDDLEWARE] }),   // gives the request its route as a name
    new PgInstrumentation({ requireParentSpan: true }),
  ],
});
sdk.start();
''', 'src/app.module.ts': r'''
import { Controller, Get, Injectable, Logger, Module, Param, ParseIntPipe } from "@nestjs/common";
import { trace } from "@opentelemetry/api";
import pg from "pg";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
const tracer = trace.getTracer("menu-service");

@Injectable()
class PriceService {
  /** A step of our own that no library can know about. */
  quote(dish: string, price: number) {
    return tracer.startActiveSpan("PriceService.quote", async span => {
      try {
        span.setAttribute("menu.dish", dish);
        await pool.query("select pg_sleep(0.15)");                           // the slow step that we want to find
        return Math.round(price * 1.05);
      } finally { span.end(); }                                              // also if something is thrown
    });
  }
}
@Controller("dishes")
class DishesController {
  private readonly log = new Logger("Dishes");
  constructor(private readonly prices: PriceService) {}

  @Get(":id") async one(@Param("id", ParseIntPipe) id: number) {
    const { rows } = await pool.query("select name, price from dishes where id = $1", [id]);
    const price = await this.prices.quote(rows[0].name, rows[0].price);
    this.log.log(`dish ${id} quoted, trace ${trace.getActiveSpan()!.spanContext().traceId}`);
    return { name: rows[0].name, price };
  }
}
@Module({ controllers: [DishesController], providers: [PriceService] })
export class AppModule {}
export const start = () => pool.query("create table dishes (id int primary key, name text, price int); insert into dishes values (1, 'Idli', 60)");
export const stop = () => pool.end();
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule, start, stop } from "./app.module.js";
import { sdk } from "./tracing.js";

const app = await NestFactory.create(AppModule, { logger: false });
app.useLogger({ log: (text: string, context: string) => { if (context === "Dishes") console.log("log:", text); }, error() {}, warn() {} });
await start();
await app.listen(0);
const url = (await app.getUrl()).replace("[::1]", "localhost");
await fetch(url + "/health");
const res = await fetch(url + "/dishes/1", { headers: { traceparent: "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" } });   // the caller has a trace already
console.log("answer:", JSON.stringify(await res.json()));
console.log("trace:");
await app.close(); await stop();
await sdk.shutdown();                                                        // sends what is still waiting
'''}, 'Where did the time go', db=True, replace=[(r'ex_[0-9a-f]+', 'menu')], show=['src/tracing.ts', 'src/app.module.ts', 'src/main.ts']))
CODES['trace'].update(pre='tsc -p . && node --no-warnings --experimental-loader=@opentelemetry/instrumentation/hook.mjs --import ./dist/tracing.js dist/main.js',
                      shown_cmd='$ npx tsc -p .\n$ node --experimental-loader=@opentelemetry/instrumentation/hook.mjs --import ./dist/tracing.js dist/main.js')

CODES['adapters'] = nest({'src/app.module.ts': r'''
import { Controller, Get, Module, Param } from "@nestjs/common";

@Controller("menu")
export class MenuController {
  @Get() list() { return "<b>Idli</b>"; }                                    // a plain string
  @Get(":name") one(@Param("name") name: string) { return { by: "name", name }; }
  @Get("today") today() { return { by: "today" }; }                          // written below the route with :name
}
@Module({ controllers: [MenuController] })
export class AppModule {}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { ExpressAdapter } from "@nestjs/platform-express";
import { FastifyAdapter } from "@nestjs/platform-fastify";
import { NodeAdapter } from "@nestjs/platform-node";
import { AppModule } from "./app.module.js";

for (const adapter of [new ExpressAdapter(), new FastifyAdapter(), new NodeAdapter()]) {
  const app = await NestFactory.create(AppModule, adapter, { logger: false });
  await app.listen(0);
  const url = (await app.getUrl()).replace("[::1]", "localhost").replace("127.0.0.1", "localhost");
  const list = await fetch(url + "/menu"), today = await (await fetch(url + "/menu/today")).json();
  const upper = await fetch(url + "/MENU"), long = await fetch(url + "/menu/" + "a".repeat(150));
  console.log(adapter.constructor.name);
  console.log("  a string is sent as ", list.headers.get("content-type"), "| ETag:", list.headers.has("etag"));
  console.log("  /menu/today is by   ", today.by, "| /MENU:", upper.status, "| a name of 150 letters:", long.status);
  await app.close();
}
'''}, 'One app on three adapters')

UPGRADE_TS = r"""
import "reflect-metadata";
import { Inject, Injectable, Module, type OnApplicationShutdown, type OnModuleInit, Optional } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";

const order: string[] = [];

@Injectable()
class Base {
  constructor(@Optional() @Inject("PRINTER") readonly printer?: string) {}
}
@Injectable()
class Receipts extends Base {
  constructor(@Inject("PRINTER") printer?: string) { super(printer); }       // the word Optional was forgotten here
}
@Injectable()
class Database implements OnModuleInit, OnApplicationShutdown {
  onModuleInit() { order.push("Database"); }
  onApplicationShutdown() { order.push("Database"); }
}
@Injectable()
class Menu implements OnModuleInit, OnApplicationShutdown {
  constructor(readonly db: Database) {}
  onModuleInit() { order.push("Menu"); }
  onApplicationShutdown() { order.push("Menu"); }
}
@Module({ providers: [Menu, Database] })                                     // the list is not in the order of need
class HooksModule {}
@Module({ providers: [Receipts] })
class ReceiptsModule {}

async function main() {
  console.log("NestJS", (require("@nestjs/core/package.json") as { version: string }).version);
  const app = await NestFactory.createApplicationContext(HooksModule, { logger: false });
  console.log("  start:", order.splice(0).join(", then "));
  await app.close();
  console.log("  stop: ", order.splice(0).join(", then "));
  try {
    const receipts = await NestFactory.createApplicationContext(ReceiptsModule, { logger: false, abortOnError: false });
    console.log("  a printer that does not exist:", receipts.get(Receipts).printer);
  } catch (e) { console.log("  a printer that does not exist:", (e as Error).message.split("\n")[0]!.slice(0, 78)); }
}
void main();
"""
OLD = '{"compilerOptions": {"target": "es2024", "module": "commonjs", "moduleResolution": "node10", "ignoreDeprecations": "6.0", "strict": true, "experimentalDecorators": true, "emitDecoratorMetadata": true, "skipLibCheck": true, "outDir": "dist", "rootDir": ".", "types": ["node"]}, "files": ["app.ts"]}'
CJS = '{"compilerOptions": {"target": "es2024", "module": "nodenext", "strict": true, "experimentalDecorators": true, "emitDecoratorMetadata": true, "skipLibCheck": true, "outDir": "dist", "rootDir": ".", "types": ["node"]}, "files": ["app.ts"]}'
CODES['upgrade'] = nest({'src/app.ts': UPGRADE_TS, 'old/app.ts': UPGRADE_TS, 'new/app.ts': UPGRADE_TS, 'old/package.json': '{"type": "commonjs"}', 'new/package.json': '{"type": "commonjs"}',
                         'old/tsconfig.json': CJS, 'new/tsconfig.json': CJS}, 'The same program on NestJS 11 and 12', show=['src/app.ts'])
CODES['upgrade'].update(
    pre='ln -sfn ../../../nest11/node_modules old/node_modules && test -d old/node_modules/@nestjs && tsc -p old && tsc -p new && node old/dist/app.js && node new/dist/app.js',
    shown_cmd='$ npx tsc -p . && node dist/app.js          # with @nestjs/core 11.2.15, then again with 12.7.6')

CODES['setup'] = show(r'''
npm install @nestjs/terminus@12.2.1 @nestjs/platform-fastify@12.7.6 @nestjs/platform-node@12.7.6
npm install @opentelemetry/api@1.10.0 @opentelemetry/sdk-node@0.303.0 @opentelemetry/sdk-trace@3.2.0 @opentelemetry/instrumentation@0.303.0
npm install @opentelemetry/instrumentation-http@0.303.0 @opentelemetry/instrumentation-express@0.75.0 @opentelemetry/instrumentation-pg@0.80.0

# if you want to look at traces in a window, with Docker, then open http://localhost:16686
docker run --rm -p 16686:16686 -p 4318:4318 jaegertracing/jaeger
''', 'The packages for this chapter', lang='bash', note='The same commands work on Windows, macOS and Linux',
    result='Docker is needed only for the image and for the window with the traces. All programs with an output on this page ran without it. Windows has no SIGTERM, so try the clean stop inside WSL or in a container.')

CODES['dockerfile'] = show(r'''
# Dockerfile
FROM node:26-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY tsconfig.json ./
COPY src ./src
RUN npx tsc -p . && npm prune --omit=dev

FROM node:26-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/dist ./dist
COPY --from=build --chown=node:node /app/package.json ./
USER node
CMD ["node", "dist/main.js"]
''', 'The image', lang='dockerfile', note='This file is shown and was not built for this page',
    result='The first stage has the compiler and all packages. The second one gets only what is needed to run. The last line has square brackets, so node is process 1 and hears SIGTERM itself. With npm start in between, the signal may never arrive.')
CODES['k8s'] = show(r'''
# part of deployment.yaml
spec:
  replicas: 3
  strategy: { rollingUpdate: { maxUnavailable: 0, maxSurge: 1 } }
  template:
    spec:
      terminationGracePeriodSeconds: 40
      containers:
        - name: menu
          image: registry.menu.test/menu:4f2c1d9            # the commit, never "latest"
          ports: [{ containerPort: 3000 }]
          startupProbe:   { httpGet: { path: /health/live,  port: 3000 }, periodSeconds: 2, failureThreshold: 30 }
          livenessProbe:  { httpGet: { path: /health/live,  port: 3000 }, periodSeconds: 10, timeoutSeconds: 2, failureThreshold: 3 }
          readinessProbe: { httpGet: { path: /health/ready, port: 3000 }, periodSeconds: 5,  timeoutSeconds: 2, failureThreshold: 2 }
          resources: { requests: { cpu: 500m, memory: 256Mi }, limits: { memory: 512Mi } }
''', 'What the platform is told', lang='yaml', note='This file is shown and was not applied for this page',
    result='Three copies run. A new one is started first, and an old one is stopped only when the new one says that it is ready. The grace period is longer than the longest request plus the time in which the old one still answers.')

# assignments
CODES['queuehealth'] = run(nest({'src/main.ts': r'''
import "reflect-metadata";
import { BullModule, InjectQueue } from "@nestjs/bullmq";
import { Controller, Get, Injectable, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { HealthCheck, HealthCheckService, HealthIndicatorService, TerminusModule } from "@nestjs/terminus";
import type { Queue } from "bullmq";

const url = new URL(process.env.REDIS_URL!);

@Injectable()
class MailHealth {
  constructor(private readonly indicator: HealthIndicatorService, @InjectQueue("mail") private readonly queue: Queue) {}
  async check(maxAge: number) {
    const mail = this.indicator.check("mail");
    const [oldest] = await this.queue.getWaiting(0, 0);                      // the age says more than the number
    const age = oldest ? Math.round((Date.now() - oldest.timestamp) / 1000) : 0;
    return age > maxAge ? mail.degraded({ oldestWaitsSeconds: age }) : mail.up({ oldestWaitsSeconds: age });
  }
}
@Controller("health")
class HealthController {
  constructor(private readonly health: HealthCheckService, private readonly mail: MailHealth) {}
  @Get("ready") @HealthCheck() ready() { return this.health.check([() => this.mail.check(60)]); }
}
@Module({
  imports: [TerminusModule, BullModule.forRoot({ connection: { host: url.hostname, port: Number(url.port), db: Number(url.pathname.slice(1)) } }), BullModule.registerQueue({ name: "mail" })],
  controllers: [HealthController], providers: [MailHealth],
})
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(0);
const base = (await app.getUrl()).replace("[::1]", "localhost"), queue = app.get<Queue>("BullQueue_mail");
const ask = async (what: string) => {
  const res = await fetch(base + "/health/ready"), body = await res.json();
  console.log(what.padEnd(26), res.status, body.status, JSON.stringify(body.details.mail));
};
await ask("nothing waits");
await queue.add("receipt", {});
await ask("one job, just added");
await queue.drain();
await queue.add("receipt", {}, { timestamp: Date.now() - 600_000 });         // as if no worker had come for ten minutes
await ask("one job, ten minutes old");
await app.close();
'''}, 'A long queue is no reason to stop', redis=True), 'dist/main.js')
CODES['queuehealth']['pre'] = 'tsc -p . && node dist/main.js'

CODES['metrics'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { type CallHandler, Controller, type ExecutionContext, Get, Header, Injectable, Module, type NestInterceptor, Param } from "@nestjs/common";
import { APP_INTERCEPTOR, NestFactory } from "@nestjs/core";
import type { Request } from "express";
import { finalize } from "rxjs";
import { setTimeout as sleep } from "node:timers/promises";

const LIMITS = [50, 200, 1000, Infinity];                                    // milliseconds

@Injectable()
class Times implements NestInterceptor {
  readonly counts = new Map<string, number[]>();
  intercept(context: ExecutionContext, next: CallHandler) {
    const req = context.switchToHttp().getRequest<Request>(), route = `${req.method} ${req.route.path}`;   // the pattern, not the address
    const from = performance.now();
    return next.handle().pipe(finalize(() => {
      const counts = this.counts.get(route) ?? LIMITS.map(() => 0), took = performance.now() - from;
      counts[LIMITS.findIndex(limit => took <= limit)]!++;
      this.counts.set(route, counts);
    }));
  }
  /** The limit below which the given part of all requests stayed. */
  below(counts: number[], part: number) {
    const wanted = counts.reduce((a, b) => a + b) * part;
    let sum = 0;
    return LIMITS[counts.findIndex(n => (sum += n) >= wanted)];
  }
}
@Controller()
class AppController {
  constructor(private readonly times: Times) {}
  @Get("dishes/:id") async dish(@Param("id") id: string) { await sleep(Number(id) % 20 === 0 ? 300 : 1); return { id }; }

  @Header("content-type", "text/plain") @Get("metrics") metrics() {
    return [...this.times.counts].map(([route, counts]) =>
      `${route}  requests ${counts.reduce((a, b) => a + b)}  ${LIMITS.map((l, i) => `up to ${l} ms: ${counts[i]}`).join("  ")}\n` +
      `  half of them within ${this.times.below(counts, 0.5)} ms, 95 of 100 within ${this.times.below(counts, 0.95)} ms, 99 of 100 within ${this.times.below(counts, 0.99)} ms`).join("\n");
  }
}
@Module({ controllers: [AppController], providers: [Times, { provide: APP_INTERCEPTOR, useExisting: Times }] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(0);
const url = (await app.getUrl()).replace("[::1]", "localhost");
for (let id = 1; id <= 100; id++) await fetch(`${url}/dishes/${id}`);
console.log(await (await fetch(url + "/metrics")).text());
await app.close();
'''}, 'How long do the guests wait')

CODES['jobtrace'] = nest({'src/tracing.ts': r'''
import { NodeSDK } from "@opentelemetry/sdk-node";
import { type ReadableSpan, SimpleSpanProcessor } from "@opentelemetry/sdk-trace";

export const spans: ReadableSpan[] = [];
export const sdk = new NodeSDK({ serviceName: "menu-service", instrumentations: [], spanProcessors: [new SimpleSpanProcessor({
  exporter: { export: (list, done) => { spans.push(...list); done({ code: 0 }); }, shutdown: async () => {} },
})] });
sdk.start();
''', 'src/main.ts': r'''
import { sdk, spans } from "./tracing.js";
import { context, propagation, SpanKind, trace } from "@opentelemetry/api";
import { Queue, QueueEvents, Worker } from "bullmq";

const url = new URL(process.env.REDIS_URL!), connection = { host: url.hostname, port: Number(url.port), db: Number(url.pathname.slice(1)) };
const tracer = trace.getTracer("menu-service");
const queue = new Queue("mail", { connection }), events = new QueueEvents("mail", { connection });

const worker = new Worker("mail", async job => {
  const parent = propagation.extract(context.active(), job.data.trace ?? {});   // read the slip that came with the job
  await tracer.startActiveSpan("send receipt " + job.data.order, { kind: SpanKind.CONSUMER }, parent, async span => { span.end(); });
}, { connection });

await tracer.startActiveSpan("POST /orders", { kind: SpanKind.SERVER }, async span => {
  const slip = {};
  propagation.inject(context.active(), slip);                                // writes { traceparent: "00-..." }
  const jobs = [await queue.add("receipt", { order: 1 }), await queue.add("receipt", { order: 2, trace: slip })];
  await Promise.all(jobs.map(job => job.waitUntilFinished(events)));
  span.end();
});
const request = spans.find(s => s.name === "POST /orders")!.spanContext();
for (const s of spans.filter(s => s.name.startsWith("send")).sort((a, b) => a.name.localeCompare(b.name)))
  console.log(s.name, "|", s.spanContext().traceId === request.traceId ? "in the trace of the request" : "a trace of its own, nobody knows why it ran");
await worker.close(); await events.close(); await queue.close(); await sdk.shutdown();
'''}, 'A trace that goes through the queue', redis=True)

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>The restaurant opens in another town, and nobody of us will stand in its kitchen. So the service must be able to do three things alone. It has to say how it feels. It has to stop without hurting anybody. And it has to tell what it has done, so that we can find out from here why somebody waited.</p>
[[setup]]
<p>In {{ch:js-express-ship}} you built the simple form of some of these things by hand. Here we use the parts that Nest offers for them and look at what they do in the difficult moments. The chapters on monitoring and on deployment in the subject System Design tell the same story for many services. They are optional.</p>
''', kw=['install', '@nestjs/terminus', 'OpenTelemetry', 'Jaeger', 'Docker', 'WSL', 'Windows', 'macOS', 'Linux']),

    part('health', '🩺', 'Two questions about health', '''
<p>In the morning a teacher looks at two children. One has a broken leg. He must see a doctor. The other one is healthy, but his school bag is still on the bus. He cannot take part in the lesson yet. Nobody would send him to a doctor for that. One waits a little, and when the bag comes, he sits down with the others. The teacher has asked two different questions. Is he ill, and can he begin.</p>
<p>A platform such as Kubernetes looks after your service like this teacher, every few seconds. The first question is named <b>liveness</b>. If the answer is no, the process is ended and a new one is started. The second one is named <b>readiness</b>. If the answer is no, no guests are sent there for a while, and nothing else happens. The comparison fails at one point. A teacher sees what is wrong. The platform only sees a number, 200 or 503, and it does exactly what is written in the rule.</p>
<h3>One word in the wrong place</h3>
<p>Suppose the live question also asks the database. That seems thorough. Now PostgreSQL gets a new version and is away for one minute. All three copies of the service say that they are sick. After three bad answers the platform ends all of them and starts new ones. The new ones find no database either. When it comes back after 60 seconds, the copies are still starting, and they need 45 seconds for it. The guests wait 75 seconds and not 60. All requests that were on their way are lost. A restart has never repaired a database.</p>
<div class="viz" data-viz="ndprobe"></div>
<p>Change what live looks at, and the restarts are gone. Then make the time without the database shorter than 30 seconds. Now both ways look equally good. This is why the mistake can stay hidden for years, until the first outage that lasts longer.</p>
<h3>Terminus</h3>
<p>The package <code>@nestjs/terminus</code> collects such checks. A <b>health indicator</b> looks at one thing. <code>check</code> runs all that you give it and makes one answer with the right status. In the program below, a small gate stands between the service and PostgreSQL. So we can close the way or, worse, let it fall silent.</p>
[[health]]
<h3>Four states of the way</h3>
<p>With an open way both answers are 200. When the way is closed, <code>live</code> stays at 200, and <code>ready</code> says 503 with a reason. That is what we wanted. The process is healthy, and its bag is on the bus.</p>
<p>The third block is the more important one. The way is silent. The gate takes the call and says nothing. No error comes, and none will come for a long time. Without <code>withTimeout</code>, the question would hang, and the platform would have to guess. With it, the answer is no after half a second. In real networks silence is more frequent than a clear no, because a firewall or a dead machine does not send an error. In the last block the way is open again, and <code>ready</code> is 200 without any help.</p>
<p>The live check has an empty list. This looks as if it did nothing, but it does. If the process can answer at all, then its event loop turns, and Nest works. More is not needed.</p>
<p>One more thing about the inside. <code>check</code> starts all its questions at the same moment and then waits for every one of them. The answer therefore takes as long as the slowest question, and not as long as all of them together. With a database, a store for files and a queue, each with a limit of half a second, the route needs at most half a second and not one and a half. A failure of the first question does not hide the others either. You see the full list, which is a great help at three in the morning.</p>
<h3>A surprise in the answer</h3>
<p><code>attempt</code> takes a function, and if it does not throw, the state is <i>up</i>. What the function returns is copied into the answer. For our first version of this program, that was the complete result object of <code>pg</code>, with its columns and all its type numbers, for everybody to read. The line with <code>withSuccessData</code> gives back an empty object. Look at your own health route once with your eyes. It is public in many companies, and it should not give away table names, addresses or versions.</p>
<h3>What belongs into ready, and what does not</h3>
<p>Ask only for things without which no guest can be served. The mail server is not one of them. If it is down, orders still work, and the mails wait in their queue. If you put it into <code>ready</code>, a broken mail server closes the restaurant. For such things Terminus has a third state, <b>degraded</b>. It is reported and has the status 200. An assignment at the end uses it for a long queue.</p>
<p>There is a risk even with the right list. All copies use the same database. If it hiccups for a moment, all of them say no in the same second, and then there is no copy left. Some load balancers have a rule against this. If all are sick, they send guests to all. In the <a href="https://aws.amazon.com/builders-library/implementing-health-checks/" target="_blank" rel="noopener">library of articles by Amazon</a> this is called <b>fail open</b>. The same article tells of a server that answered every request at once with an empty error page. It was so quick that the load balancer sent it more and more guests. A check that only looks at speed would have praised it.</p>
<h3>By hand, the numbers of a probe</h3>
<p>Ready is asked every 5 seconds, and two bad answers count as no. The database goes away just after a question. The first bad answer comes after 5 seconds, the second after 10. If each needs half a second to give up, the guests are sent away after about 10.5 seconds. With one bad answer it would be 5.5 seconds, but then one lost packet is enough to close a copy. For live, be patient. Three bad answers at intervals of 10 seconds are a usual start.</p>
<p>The wrong belief is that more checks make a service safer. Each check that can say no is one more way to be switched off. A health route is a lever, and somebody else pulls it.</p>
''', qa=True, qa_why='Take the database away from a test system for two minutes and count the restarts. The right number is zero. Then let it fall silent in place of closing it.',
        kw=['health check', 'liveness', 'readiness', 'startup probe', '@nestjs/terminus', 'HealthIndicatorService', 'withTimeout', 'degraded', '503', 'Kubernetes probe', 'fail open', 'restart loop', 'withSuccessData']),

    part('stop', '🌙', 'Closing time', '''
<p>A good restaurant closes at ten. At a quarter to ten the sign at the door is turned round. Whoever is inside finishes his meal. The bill is paid, the plates are washed, and at the end somebody turns off the gas and the light. A bad one works differently. At ten the owner pulls out the main switch. It is dark, the food is half eaten, and somebody still has his card in the machine.</p>
<p>Your service closes more often than a restaurant. Each deploy ends every copy once, and the platform also moves copies around when it needs space. It sends the signal <code>SIGTERM</code>, waits a while and then pulls the main switch with <code>SIGKILL</code>. What happens in between is up to you. There is one difference to the restaurant that costs people nerves. Our guests do not see the sign. A load balancer sends them, and it hears of the closing a few seconds late.</p>
<h3>The same moment, twice</h3>
<p>The next program starts a server, and a guest asks for his bill. This takes one second. After 0.2 seconds comes SIGTERM. Again 0.2 seconds later, somebody asks whether the copy is ready, and a new guest wants the menu.</p>
[[stop]]
<h3>Careless</h3>
<p>Without shutdown hooks, Node.js ends at once. This is its normal reaction to the signal. The guest who was paying gets no answer. He does not know whether he has paid, and he will try again. The two others stand in front of a closed door, <code>ECONNREFUSED</code>. There is no line in the log, since nobody was left to write it. With 200 requests per second and three deploys a day, this is a few hundred errors a day that nobody can explain.</p>
<h3>Careful</h3>
<p>The careful version has one line more, <code>app.enableShutdownHooks()</code>, and one number for Terminus, <code>gracefulShutdownTimeoutMs</code>. Follow the lines. First <code>onModuleDestroy</code> runs, and then <code>beforeApplicationShutdown</code>. Then <code>ready</code> answers 503 with the word <code>shutting_down</code>, while the menu is still served with 200. That is the sign at the door, with the door still open. Terminus holds this state for 0.6 seconds here. In that time the load balancer learns that it should send nobody.</p>
<p>Then the server takes no new connections, and those who are inside are served. The guest gets his 300 rupees. Only then does <code>onApplicationShutdown</code> run, and this is the place to close the database. If you closed the pool in <code>onModuleDestroy</code>, the guest with the bill would have got an error, because his query comes later. This is the most frequent mistake with these hooks. The name sounds right, and the time is wrong.</p>
<p>Behind this stands one property of the operating system. The door is a <b>listening socket</b>, and it belongs to the system and not to your code. When Node.js closes it, the system itself refuses each new caller, and that is the <code>ECONNREFUSED</code> from above. Your program never hears of him, so you will not find these guests in any log of yours. The connections that were accepted before are separate objects. They live on until their answer is sent. This is why a server can be closed and still be serving, and why the refused guests can only be counted from outside.</p>
<h3>Find the numbers</h3>
<p>Three times belong together. The first is how long the load balancer needs to notice. If it asks every 5 seconds and wants two bad answers, take 10 to 15. The second is your longest request, for example 8 seconds. The third is the patience of the platform. It must be larger than the sum, so 15 + 8 = 23, and with a reserve 30. Kubernetes waits 30 seconds unless you say something else.</p>
<div class="viz" data-viz="ndstop"></div>
<p>Start with 0 seconds for the first one. Those inside are fine, and some stand at a closed door. Then choose 10. Now make the longest request 40 seconds. Someone is thrown out in the middle. You can raise the patience to 60, or you can ask why a request needs 40 seconds. Usually it should be a job, as in {{ch:nest-queues}}.</p>
<h3>What stays open all day</h3>
<p>The lines from {{ch:nest-realtime-graphql}} never end by themselves. A stream with <code>@Sse</code> is, for the server, a request that is still being served. If you do nothing, it holds the closing until the platform kills. So end these streams yourself in <code>beforeApplicationShutdown</code>, for example with a <code>Subject</code> that completes all of them. The pages come back by themselves and land at another copy. For WebSockets, the adapter has the option that you saw.</p>
<p>Connections that are kept open for the next request are another case. They are idle, and Node.js closes them when the server stops. There is a tricky moment with a proxy in front. If your server closes idle connections after 5 seconds and the proxy keeps them for 60, the proxy will some day send a request into a connection that was closed a moment ago. The guest gets a 502, once in a few thousand requests. Set <code>keepAliveTimeout</code> of the server a little longer than that of the proxy.</p>
<h3>When the process does not end</h3>
<p>Nest runs the hooks, closes the server and sends itself the same signal once more. If you call <code>app.close()</code> yourself, for example in a test, it only runs the hooks. If a timer or a connection is still open, the process stays alive. Then you wait for the 30 seconds of the platform at each deploy. A deploy that suddenly takes half a minute longer for each copy is a sign of this. Somebody has opened something and does not close it.</p>
<h3>What it costs, and a wrong belief</h3>
<p>A deploy gets slower. With 15 seconds of waiting and three copies in a row, it is 45 seconds more. That is the whole price. On your own computer you do not want to wait, so read the number from the configuration and use 0 there.</p>
<p>The wrong belief is that a clean stop makes everything else unnecessary. A power cut sends no SIGTERM. What you learned about jobs that run twice and about the outbox is still needed. The clean stop turns a daily problem into a rare one, and the rest makes the rare one harmless.</p>
''', qa=True, qa_why='Send steady requests while you deploy, and count the errors. A single number tells whether the stop is clean. Do it again with a slow request on its way.',
        kw=['graceful shutdown', 'SIGTERM', 'enableShutdownHooks', 'gracefulShutdownTimeoutMs', 'onApplicationShutdown', 'beforeApplicationShutdown', 'terminationGracePeriodSeconds', 'keepAliveTimeout', '502', 'shutting_down', 'zero downtime', 'SIGKILL']),

    part('lag', '⏳', 'When one thinks, all wait', '''
<p>There is only one waiter in the room tonight. He is quick, and he is never bored. He carries a plate, writes down an order, brings water, and nobody waits longer than a minute. Then the owner puts the tax papers on a table and asks him to add up the whole year. The waiter sits down. He is working hard now, harder than all evening. And at table 4 somebody has been holding up his hand for ten minutes for a glass of water.</p>
<p>The waiter is the <b>event loop</b>, the one thread on which your JavaScript runs. Carrying plates is waiting for the database, for files and for others, and he can do a hundred such things at the same time. The tax papers are calculations. While he does them, nothing else happens, not even the simplest request. You know this from {{ch:js-engine}} and from the jobs in {{ch:nest-queues}}. In contrast to the waiter, the event loop cannot look up when somebody calls. It must first finish the piece on which it is working.</p>
<h3>Ten guests want the menu</h3>
<p>The program has a report that takes about half a second. It is calculated once in the main thread, and once in a <b>worker thread</b>, which is a second JavaScript thread in the same process with its own memory. Right after the report has begun, ten guests ask for the menu. We also measure the <b>event loop delay</b>, which is how late a small timer comes that should ring every 10 milliseconds.</p>
[[lag]]
<h3>The same work in another place</h3>
<p>In the first line, a guest waited more than 0.3 seconds for one word. The menu itself needs less than a millisecond. The delay of the loop shows the same number, since the timer was in the same queue as the guests. In the second line the report was just as much work, but nobody had to wait noticeably. The processor even did a little more, because it had to start a thread.</p>
<p>The exact times differ on your computer. That is why the program first looks for a size that takes half a second, and prints only a range. A number with three decimals would be true for one moment on one machine.</p>
<div class="viz" data-viz="ndlag"></div>
<p>With 800 milliseconds and 20 guests, 16 of them are caught. Then try the middle way. The calculation is cut into slices of 20 milliseconds, and after each one the program lets the others go first, with <code>await setImmediate()</code> from <code>node:timers/promises</code>. This needs no second thread. It fits when you have a loop that you can interrupt. A call into a library, such as reading a huge JSON text, cannot be cut from outside.</p>
<p>The middle way uses the same thread, and still it helps. The reason lies in the loop. The loop goes round in a fixed order. It looks for timers that have run out, then it takes the messages that have come in from the network, and then it runs what was planned with <code>setImmediate</code>. After that the next round begins. So a slice that ends with <code>setImmediate</code> continues only after the new guests had their turn. A promise that is already done would not do this. What waits behind it runs before the loop moves on, and a calculation with an empty <code>await</code> in it blocks as much as one without.</p>
<h3>What the usual charts do not show</h3>
<p>Look at such a server from outside. The processor is at 100 percent of one core, which on a machine with eight cores looks like 12 percent. Memory is fine. The database is bored. And the guests complain. The delay of the event loop is the number that explains it. <code>monitorEventLoopDelay</code> is part of Node.js and costs almost nothing. Send its largest value of each minute to your monitoring. If it is over 100 milliseconds again and again, something is thinking in the wrong place.</p>
<h3>A site that went down through one post</h3>
<p>On 20 July 2016, Stack Overflow was down for about 34 minutes. A post had a line with about 20,000 spaces, and a regular expression needed very long to look at it. The post was on the home page, so it happened with every visit. And the load balancer used the same home page to find out if the servers were healthy. One server after the other counted as sick. The report is at <a href="http://stackstatus.net/post/147710624694/outage-postmortem-july-20-2016" target="_blank" rel="noopener">stackstatus.net</a>, and a news site has <a href="https://adtmag.com/Blogs/Dev-Watch/2016/07/stack-overflow-crash.aspx" target="_blank" rel="noopener">a summary</a>. Their servers were not written in Node.js. With a single thread, one such post is even worse. You learned in {{ch:js-regex}} how to recognise these expressions.</p>
<p>It also shows how the parts of this chapter meet. If your event loop hangs for longer than the patience of the live check, the platform ends the process. For a real endless loop this is right. For a report of 40 seconds it is a disaster, because the new copy gets the same request again.</p>
<h3>By hand, how many can wait</h3>
<p>The menu needs 1 millisecond of work, and there are 300 requests per second. The loop is busy for 300 of 1,000 milliseconds, so there is room. Now one report per second comes in, with 800 milliseconds. Together that is 1,100 milliseconds of work for each second. It does not fit. The queue grows by a tenth of a second every second, and after five minutes a guest waits for half a minute. The report alone would have been fine, and the menu alone too.</p>
<h3>What a worker costs, and where to put the work</h3>
<p>Starting a thread takes tens of milliseconds and some megabytes. For frequent work, keep a few of them ready in a pool, for example with the package <code>piscina</code>. Data are copied on the way, and that also takes time in the main thread. If a list with a million objects is sent to the worker, the copying may block longer than the work itself. Send the number of the report and let the worker read the rows.</p>
<p>Often the best answer is none of the three. A database adds up a million rows quicker than your loop, right where they are. And if nobody needs the result at once, it is a job for a worker process. So ask in this order. Can the database do it, can it be a job, can it be cut, and only then take a thread.</p>
<p>The wrong belief is that <code>async</code> in front of a function takes it out of the way. The word changes how the result is given back. The calculation still runs on the same thread, from beginning to end.</p>
''', qa=True, qa_why='While the most expensive route runs, measure the quickest one. If the quick one becomes slow, somebody thinks on the main thread.',
        kw=['event loop', 'event loop lag', 'monitorEventLoopDelay', 'worker thread', 'blocking', 'CPU bound', 'setImmediate', 'piscina', 'Stack Overflow outage 2016', 'catastrophic backtracking', 'JSON.parse', 'latency']),

    part('trace', '🧵', 'Where did the time go', '''
<p>A parcel is five days late. The company tells you that it took five days, which you knew. Then somebody finds the slip with the stamps. Monday, Bengaluru, twenty minutes. Monday evening, on the train. Tuesday to Friday, on a shelf in Bhubaneswar. Saturday, delivered. Now you know everything. Nobody drove slowly. It lay on a shelf, and you also know on which one.</p>
<p>A log tells you what happened in one place. For the question where the time went, you need the slip with the stamps. In software it is called a <b>trace</b>. It belongs to one request. Each stamp is a <b>span</b>, with a name, a beginning, an end and the span in which it lies. All spans of a request carry the same number, the <b>trace id</b>. A parcel is only in one place at a time. A request can be in several at once, and so a trace is a tree and not a list.</p>
<h3>Libraries that stamp by themselves</h3>
<p><b>OpenTelemetry</b> is a common standard for this. Its packages change libraries while they are loaded, so that they write spans. You do not touch your code for it. For this to work, it must be loaded before everything else. That is the reason for <code>--import</code> on the command line. As Nest 12 consists of ES modules, a second option with a loader is needed too. It is long, and it is written once.</p>
<p>Our program does not send the spans to a server. It prints them as a tree. In place of the milliseconds it says <i>slow</i> from a tenth of a second on, so that the output stays the same at each run.</p>
[[trace]]
<h3>Read the tree from the top</h3>
<p>The request was slow. The handler was slow too, so the time was lost inside. The first query, for name and price, was quick. <code>PriceService.quote</code> was slow, and inside of it one query is slow, with its text. It is <code>pg_sleep(0.15)</code>. We have built it in on purpose, and you have found it in ten seconds. In a real service this would have been a query without an index.</p>
<p>Three of these kinds of lines came for free, from the packages for HTTP, Express and <code>pg</code>. One we wrote ourselves, with <code>startActiveSpan</code>. The word <i>active</i> is the important one. It makes the span the parent of all that happens inside, also after an <code>await</code>. This works with <code>AsyncLocalStorage</code>, which you used in {{ch:js-express-ship}} for the id of a request. And <code>span.end()</code> stands in <code>finally</code>. A span without an end is never sent.</p>
<p>The two lines with <code>pg-pool.connect</code> show the wait for a free connection. They are quick here. If they become slow while the queries behind them stay quick, the pool is too small, or somebody holds a connection for too long. No log would have told you that.</p>
<p>To see the tree in Jaeger, take the line with <code>spanProcessors</code> out of <code>tracing.ts</code>. Without it, the package sends the spans in the common format OTLP to <code>http://localhost:4318</code>. That is the port you opened with the command at the top of this page. In production you set another address in the variable <code>OTEL_EXPORTER_OTLP_ENDPOINT</code>, and the code stays as it is.</p>
<h3>One number through all services</h3>
<p>Look at the id in the log. It begins with <code>4bf92f</code>, and it was not made here. The caller sent it in the header <code>traceparent</code>. It has four parts, a version, the trace id, the span of the caller, and a sign whether the trace is kept. If our service calls another one, it sends the header on. So the stamps of five services come together on one slip. We also print the id into our log. From a line in the log you now find the trace, and from a slow trace the lines in the log.</p>
<div class="viz" data-viz="ndtrace"></div>
<p>Choose the calculation in <code>PriceService</code> and go through the three levels. With the request alone you learn nothing. With the database there is a gap, and a gap is already information. The time is lost in our own code. With a span of our own, it has a name. This is a good order for real life as well. First let the libraries do their work. Then look for gaps, and put your own spans only there.</p>
<h3>What Nest 12 does not get</h3>
<p>There is a package for Nest that names the controllers in the trace. At the time of writing, the <a href="https://docs.nestjs.com/observability/opentelemetry" target="_blank" rel="noopener">documentation</a> says that it does not support version 12 yet, and its spans are simply missing. No error tells you so. That is why we name the route with the package for Express. The makers of Nest also offer <code>@nestjs/observe</code>, which records each method of each provider by itself. It sends the data to a service of theirs, with a free and a paid plan. Decide this with your company, since data about requests leave your house.</p>
<h3>Keep a part, and which part</h3>
<p>A trace with 20 spans has about 10 kilobytes. With 500 requests per second that is 5 megabytes per second, or 432 gigabytes in a day. Nobody pays for this gladly, and nobody reads it. So you keep a <b>sample</b>, for example 5 of 100, which is about 22 gigabytes. The choice is made at the start of a trace, and all services follow it through the sign in the header.</p>
<p>This has a weakness. The one slow request of which a guest complains is probably not among the 5. Some collectors can wait until a trace is finished, and then keep all slow ones and all with errors, and only a few of the others. This is called tail sampling. It costs memory in the collector and is worth it for larger systems.</p>
<h3>What must not be on the slip</h3>
<p>Spans contain the text of a query, and with a setting also its values. An address, a phone number or a token has no place there, for the same reasons as in the log. We store <code>menu.dish</code>, which is no secret. Also leave out the health checks, as our program does. Three copies that are asked every five seconds give 52,000 traces a day in which nothing happens.</p>
<h3>What it costs, and a wrong belief</h3>
<p>Each span costs a few microseconds and some memory. The larger cost is that the loader changes your libraries. After an update of <code>pg</code> or Express, check that the spans are still there. If a trace suddenly has gaps, this is often the reason.</p>
<p>The wrong belief is that you need all three from the start, logs, metrics and traces, with a server for each. Start with good logs and the time of each route, which is an assignment below. Take traces when the question where the time goes comes up more than once a month. For one service with one database, that can take a long time.</p>
''', qa=True, qa_why='Ask for a trace id in each bug report about slowness. Print it on the error page, so that people can copy it.',
        kw=['OpenTelemetry', 'trace', 'span', 'traceparent', 'trace id', 'instrumentation', 'startActiveSpan', 'NodeSDK', 'OTLP', 'Jaeger', 'sampling', 'tail sampling', '@nestjs/observe', 'AsyncLocalStorage', 'experimental-loader', 'observability']),

    part('adapters', '🔌', 'Three engines under the same car', '''
<p>A bus company buys the same bus with three different engines. The seats, the bell and the ticket machine are the same. The driver hardly notices which one he has. Then winter comes. One engine starts at minus fifteen degrees, and another does not. One takes any fuel. The difference was always there. It just did not matter until somebody needed exactly this.</p>
<p>Nest does not speak HTTP itself. It drives with an engine, the <b>adapter</b>. The normal one is Express. There is one for Fastify, and since version 12.3 there is one that sits directly on the HTTP module of Node.js, the <code>NodeAdapter</code>. Controllers, pipes and guards are the seats and the bell. They stay as they are. But unlike with a bus, you can try all three in a minute, because the change is one line in <code>main.ts</code>.</p>
<h3>The same controller, three answers</h3>
<p>The next program starts the same module with each adapter and asks the same five questions.</p>
[[adapters]]
<h3>Five small differences</h3>
<p>The first line is about a string. The controller returns a text that contains HTML. Express sends it as <code>text/html</code>, and the browser shows bold letters. The two others send <code>text/plain</code>, and the browser shows the brackets. If a page of yours is built this way, it breaks when you change the adapter. On the other hand, a text from a guest can never become a script by accident there.</p>
<p>The <b>ETag</b> is a short fingerprint of the answer. With it, a browser can ask whether anything has changed, and get a 304 without content. Express adds it by itself, the others do not. If your phones ask for a large menu each minute, the traffic will grow after the change, and nobody will see an error.</p>
<p><code>/menu/today</code> is written below <code>/menu/:name</code> in the controller. Express goes from top to bottom, so the first route takes the word <i>today</i> for a name. You have met this in {{ch:nest-pipeline}}. Fastify and the NodeAdapter look for the most exact route, wherever it stands. The change repairs a mistake here. But if somebody has relied on the order, it makes one.</p>
<p><code>/MENU</code> in capital letters is found by Express and by nobody else. And a name with 150 letters is refused by the other two with 414, because a part of the path may have at most 100 letters there. A long token in the path, such as in a link to confirm a mail address, runs into this. None of the five is a mistake. They are decisions, and each engine has decided differently.</p>
<h3>Why the order matters in one and not in the other</h3>
<p>The third difference comes from the way in which the engines look for a route. Express keeps a list, in the order in which you wrote the routes. For each request it starts at the top and asks every entry whether it fits. The first one that says yes gets the request. It is easy to understand, and the order is part of the meaning.</p>
<p>The other two use a package with the name <code>find-my-way</code>. It builds a tree when the app starts. Each branch is a piece of a path. Under <code>/menu/</code> there is one branch for the exact word <i>today</i> and one for <i>any name</i>. A request walks down the tree, letter group by letter group, and at each fork the exact word is tried before the open place. The order in your file plays no part, since the tree has none.</p>
<p>Count the steps for a service with 200 routes, when the last one is wanted. The list needs 200 questions. The tree needs about as many steps as the path has pieces, for <code>/menu/today</code> two or three, whether there are 20 routes or 2,000. A question costs far less than a microsecond, so nobody will feel it with a hundred routes. But it is one of the reasons for the numbers that come next.</p>
<h3>And the speed</h3>
<p>The <a href="https://docs.nestjs.com/http/performance" target="_blank" rel="noopener">documentation of Nest</a> reports measurements with very simple routes. There the NodeAdapter handled about 50 percent more requests per second than Express, and about 5 percent more than Fastify. They recommend it for new projects, and it will be the normal one in version 13.</p>
<p>Before you change because of this number, calculate. Suppose Express needs 0.10 milliseconds of its own for a request, and the new one 0.067. This would be 50 percent more requests. Your route asks the database, which takes 4 milliseconds. The request then takes 4.100 or 4.067 milliseconds. That is less than one percent. The gain is real for routes that do almost nothing and are called very often. For the others it disappears behind the database. A missing index costs far more than any adapter can save.</p>
<h3>Which one to take</h3>
<p>For a new service today I would take the NodeAdapter. It has the helpers of Express, such as <code>res.cookie()</code>, and most middleware for Express works with it. For an old service, stay with Express until there is a reason. Take Fastify if you want its plugins. The next chapter looks at Fastify without Nest.</p>
<p>If you change, change nothing else in the same deploy. Write the five questions from above as a test, add your own, and let them run against both. Look for places that use <code>@Req()</code> and <code>@Res()</code>, because there your code touches the engine directly. A controller that only returns values has nothing to fear.</p>
<h3>A trap in the tests</h3>
<p><code>createNestApplication()</code> in a test takes Express if you say nothing. Then your tests drive with one engine and your guests with another, and all five differences are invisible. Give the test the same adapter as <code>main.ts</code>. The function from {{ch:nest-test}} that dresses the app is a good place for it.</p>
<p>The wrong belief is that an adapter is only a matter of speed. Speed is the smallest difference in the output above, and it is not even visible there.</p>
''', qa=True, qa_why='When the adapter changes, compare headers and not only bodies. Content type, ETag and status for strange paths are the places where the difference hides.',
        kw=['HTTP adapter', 'NodeAdapter', 'FastifyAdapter', 'ExpressAdapter', '@nestjs/platform-node', '@nestjs/platform-fastify', 'ETag', 'content-type', 'route order', '414', 'benchmark', 'createNestApplication', 'performance']),

    part('upgrade', '🪜', 'From version 11 to version 12', '''
<p>An old house gets new electric wires. The lamps are the same, and in most rooms nobody notices a difference. But in the kitchen there was a socket that only worked because two wires happened to touch. The new electrician does it right, and now this socket is dead. He did not break it. It was broken for ten years and gave light by luck.</p>
<p>Most of the trouble with a new major version is of this kind. The new framework is stricter or tidier, and code that lived from luck stops. The house shows something else as well. You do the rooms one after another, and you do not repaint the walls in the same week. Where the comparison ends is the time. An electrician tells you which sockets he has touched. A framework gives you a list, the migration guide, and you have to find out yourself which points concern you.</p>
<h3>One program, two versions</h3>
<p>The program was compiled and run twice, with Nest 11.2.15 and with Nest 12.7.6. Not one letter is different. It does two things. A <code>Menu</code> needs a <code>Database</code>, and both have something to do at the start. And <code>Receipts</code> inherits from a base class whose printer is marked as optional.</p>
[[upgrade]]
<h3>The order at the start</h3>
<p>In version 11, <code>Menu</code> starts before <code>Database</code>, although it needs it. The reason is the list <code>[Menu, Database]</code> in the module. If <code>Menu</code> had loaded dishes in <code>onModuleInit</code>, the database would not have been ready. Somebody would have found out, swapped the two names in the list, and left a comment that nobody may sort this list. In version 12 the needed part comes first, whatever the list says. The stop goes the other way round, first the menu and then the database.</p>
<p>Inside, version 12 gives each object a level. Something that needs nobody is on the lowest one. Whoever needs it stands one level higher. At the start, Nest goes up from level to level, and all objects of one level begin at the same time. It waits for all of them before it takes the next level. At the stop it goes down again. Two parts on the same level have no order between them. If one of them secretly needs the other, for example through a global variable, write it into the constructor. Then Nest knows it too.</p>
<p>So the new order is the better one. It can still hurt you. If your code relied on the old order, perhaps with a pause of a second that somebody put in, it now runs in another one. Search for <code>onModuleInit</code> and <code>onApplicationBootstrap</code> and look at each place. In most projects there are fewer than ten.</p>
<h3>The missing printer</h3>
<p>There is no provider with the name <code>PRINTER</code>. In version 11, the printer is <code>undefined</code>, and the app starts. The word <code>@Optional()</code> is in the base class only, and the class below has a constructor of its own. Version 11 read the mark from the parent. Version 12 does not, and it refuses to start. The message names the class and the place of the missing part.</p>
<p>That is annoying on the day of the upgrade, and it is a gift. In version 11, a part that was really forgotten looked the same as one that was optional. The first receipt of the evening would have shown it, with <i>cannot read properties of undefined</i>. The repair is to write <code>@Optional()</code> again, or to notice that the printer is not optional at all.</p>
<h3>What else is on the list</h3>
<p>I have read the <a href="https://docs.nestjs.com/migration-guide" target="_blank" rel="noopener">migration guide</a> for you, and these points concern most services. All packages of Nest are now ES modules. An app that is still CommonJS can stay so, since newer versions of Node.js can load them with <code>require</code>. For this you need at least Node.js 20.19 or 22.12. If you test with Jest, you need Node.js 24.9 or newer, and otherwise you get the error <code>ERR_REQUIRE_ASYNC_MODULE</code>. This surprises many people, since the app runs and only the tests fail.</p>
<p>In <code>@nestjs/config</code> the options for a schema have changed, and in Terminus the old way of writing an indicator is gone. For GraphQL there is a new protocol for subscriptions. There is a command that does the mechanical part, <code>nest upgrade</code>. Run it with <code>--dry-run</code> first. It prints what it would change and gives you a list of what it cannot do.</p>
<h3>A plan for one week</h3>
<p>On Monday, bring Node.js to the version that you need, and deploy this alone. On Tuesday, bring all minor versions up to date, still on 11, and read the warnings about old functions. On Wednesday, take a branch, run the upgrade, and let the tests from {{ch:nest-test}} run. On Thursday, look at the points of the list by hand, start the service with a copy of the real data, and check the health, the stop and the traces. On Friday, do not deploy. On the next Monday, deploy one copy of three and compare its errors and times with the other two for a day.</p>
<p>All packages of Nest must go to the new version together. If one stays behind, you may have <code>@nestjs/core</code> twice in your folder. Then a guard from one is not a guard for the other, and the errors make no sense. <code>npm ls @nestjs/core</code> shows it. There must be exactly one version.</p>
<h3>How long can you wait</h3>
<p>You do not have to be first. Two or three months after a major version, the plugins have followed, and others have found the holes. We have just seen this with the package for traces. But do not wait for two years either. Security repairs for the old version become rare, and the next step is then from 11 to 13, with two lists at once. A small calculation helps. If an upgrade takes 5 days each year, it is 5 days. If you skip two, it is seldom 10 and more often 20, because nobody remembers why something was built as it is.</p>
<p>The wrong belief is that green tests mean that the upgrade is done. Tests check what you thought of. The order of the hooks, the behaviour at the stop and the missing spans were not on anybody's list. Look at these three with your own eyes.</p>
''', qa=True, qa_why='Before an upgrade, record the answers of the old version to a hundred real requests. Afterwards compare them, with headers. This finds more than a new test plan.',
        kw=['NestJS 11 to 12', 'migration guide', 'nest upgrade', 'ESM', 'require(esm)', 'ERR_REQUIRE_ASYNC_MODULE', '@Optional', 'onModuleInit order', 'breaking changes', 'npm ls', 'canary', 'major version']),

    part('ship', '🚢', 'The box, and how it travels', '''
<p>In former times every ship was loaded by hand. Sacks, barrels and boxes of all sizes were stacked by people who knew how. A piano for one town and flour for another were unpacked and packed again in each harbour. Then somebody had the idea of a steel box with a fixed size. What is inside does not matter to the crane any more. What was packed in Kolkata comes out in Hamburg in the same state, because nobody opened it on the way.</p>
<p>An <b>image</b> is such a box for a program. It contains your compiled code, the packages and Node.js itself. The same box runs on the test system and in production. A <b>container</b> is a running copy of it. In contrast to a steel box, this one is read by its crew, so it also matters what you leave in it. A tool that is inside can be used by an attacker who gets in.</p>
<h3>Two kitchens for one box</h3>
[[dockerfile]]
<p>The file has two parts, and each begins with <code>FROM</code>. In the first one there is a compiler, there are the types and the test tools. Only there is the program built. The second one starts from an empty system again and takes three things, the packages for running, the folder <code>dist</code> and <code>package.json</code>. All the rest stays behind. This is called a build in stages.</p>
<p>The order of the lines saves time. Each line is a layer that is kept, as long as nothing before it has changed. The two package files are copied first and installed. Your code comes after that. If you change a controller, the install is taken from the store. If you copied everything in one line, each change of a comment would download all packages again. With 40 seconds for the install and twenty builds a day, that is more than 13 minutes a day.</p>
<p><code>USER node</code> gives up the rights of the administrator. The variable <code>NODE_ENV</code> is set to <code>production</code>, and you saw in {{ch:js-express-ship}} what depends on it. No password is in the file, and none in the image. An image is copied to many places, and whoever has it can read every file in it. Configuration comes from outside when it starts, and the schema from {{ch:nest-validate-config}} checks it in the first second.</p>
<h3>Telling the platform</h3>
[[k8s]]
<p>You recognise the numbers from the first two parts. <code>live</code> is asked every 10 seconds and may fail three times. <code>ready</code> is asked more often and is less patient. The <b>startup probe</b> gives a new copy up to 60 seconds for its start, and the other two are quiet until then. <code>terminationGracePeriodSeconds</code> is the patience at closing time.</p>
<p>The name of the image ends with the number of the commit. The word <code>latest</code> would be easier. But then nobody can say which version is running, and going back is impossible, since the old one has no name of its own.</p>
<h3>One after the other</h3>
<p>With <code>maxUnavailable: 0</code> and <code>maxSurge: 1</code>, a new copy starts beside the old ones. When it is ready, one old copy is stopped. Then comes the next. This is called a <b>rolling update</b>. The word ready carries the whole weight here.</p>
<div class="viz" data-viz="ndroll"></div>
<p>First look at the broken version without the question. The platform starts new processes, all of them run, and it reports success, while no guest gets anything. Then switch on the question. The first new copy says no, and the whole thing stops by itself. Two old copies are still there, and also the third. The mistake is the same. In one case it is a bad evening, and in the other it is a line in a report.</p>
<h3>Two versions at the same table</h3>
<p>During a rolling update, the old and the new version run at the same time. With three copies and 20 seconds for each, that is a minute. Both use the same database. If the new version needs a renamed column, the old one breaks as soon as the migration has run. The way out is to do it in steps. First add the new column and let the program write both. Then move the data. Later, in another deploy, remove the old column. In {{ch:nest-data}} you saw what a careless rename does to the rows. The same is true for the jobs in the queue and the messages on open lines. An old worker may get a job from a new server.</p>
<p>So where do migrations run. Not in <code>onModuleInit</code>, because three copies would start them at the same moment. Run them as a step of its own before the update, once, with their own database user. If they fail, the update does not begin.</p>
<h3>Going back</h3>
<p>Decide before the deploy how you go back, and try it once on a quiet day. With images it is one command, since the old box is still there. It works only if the database still fits to the old version. This is one more reason for small steps. Measure how long it takes. If you need 4 minutes for going back, a mistake that you notice after 3 minutes lasts 7 minutes. If it is 40, people start to repair things in production instead, at night and in a hurry.</p>
<h3>How much of this do you need</h3>
<p>For a small shop, a single server with systemd or a simple platform service is enough, and Kubernetes is far too much. The ideas stay the same. There is a check before guests are sent, there is a clean stop, the version has a name, and there is a tried way back. Each platform has its own words for these four.</p>
<p>A wrong belief is that a container makes a program safe or fast. It makes it equal in all places. That is its whole promise. If the program is slow on your laptop, it is slow in the box.</p>
''', qa=True, qa_why='Deploy a version that is broken on purpose to the test system. The roll out has to stop by itself, and the guests must not notice anything.',
        kw=['Docker', 'Dockerfile', 'multi-stage build', 'image', 'container', 'Kubernetes', 'rolling update', 'maxUnavailable', 'maxSurge', 'rollback', 'layer cache', 'USER node', 'expand and contract', 'migration step', 'latest tag']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Your notes service moves out. Plan about four hours, and do the parts with a stopwatch and a notebook.</p>
<div class="lab"><p><b>Lab: notes in another town.</b></p>
<ol><li>Add <code>/health/live</code> and <code>/health/ready</code>. Stop PostgreSQL and write down what each says, and after how many milliseconds.</li>
<li>Send a request every 50 milliseconds with a small script. Stop the service with <code>kill</code> and count the errors, with and without shutdown hooks.</li>
<li>Write a route that adds up numbers for a second. Measure the health route at the same time. Then move the work into a thread.</li>
<li>Start Jaeger in Docker and send your traces there. Find the slowest query of your list of notes.</li>
<li>Change to the <code>NodeAdapter</code>, let your tests run, and compare the headers of five routes.</li>
<li>Build an image. Look at its size, and start it with a wrong <code>DATABASE_URL</code>. It must say clearly what is wrong.</li>
<li>Deploy a second version while your script is running. The number of errors should be zero.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>Tell the monitoring when mails have been waiting for too long, but do not let a long queue close the service.
<details class="sol"><summary>Solution</summary>[[queuehealth]]<p>The indicator looks at the oldest job that is waiting, because its age says more than the number of jobs. If it is older than 60 seconds, the state is <code>degraded</code>. The answer still has the status 200, so guests keep coming, and the word in the answer can wake the monitoring. It would be a mistake to report <code>down</code> here. Then a broken worker would close the web server, and the orders would be lost as well as the mails.</p></details></div>
<div><b class="lv">Medium</b>Measure how long the guests wait on each route. Do not use the average.
<details class="sol"><summary>Solution</summary>[[metrics]]<p>An interceptor counts each request into one of four boxes by its time. From the boxes you can read that half of the guests got their answer within 50 milliseconds, and 95 of 100 too. But for 99 of 100 you must go up to 1,000. The average is about 16 milliseconds here, and it would have hidden the five slow ones completely. The name of the route is the pattern <code>/dishes/:id</code> and not the address. With the address there would be a hundred lines with one request each, and in a real service millions. This is the most expensive mistake with metrics. Monitoring systems such as Prometheus use exactly these boxes, under the name histogram.</p></details></div>
<div><b class="lv">Hard</b>An order is traced, but the mail that belongs to it has a trace of its own. Bring them together through the queue.
<details class="sol"><summary>Solution</summary>[[jobtrace]]<p>Between two HTTP services, the header <code>traceparent</code> carries the number. A job has no headers. So we write the same text into the data of the job with <code>propagation.inject</code>, and the worker reads it with <code>propagation.extract</code> and uses it as the parent. The first job was added without the slip and has a trace of its own. The second one lies in the trace of the request. If the mail fails an hour later, you can go back from it to the order that caused it.</p></details></div>
</div>
''', qa=True, qa_why='The script with a request every 50 milliseconds is the most useful tool of this chapter. Keep it, and let it run at every deploy to the test system.',
        kw=['lab', 'degraded health', 'histogram', 'percentile', 'p95', 'p99', 'cardinality', 'trace through a queue', 'propagation.inject', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>The teacher asks whether a child is ill, and whether it can begin, and he does not mix the two. The sign at the door is turned before the door is closed, and those inside finish their meal. The only waiter does not do the tax papers. The slip with the stamps shows on which shelf the parcel lay. Three engines drive the same bus and differ in the cold. The new wires show which socket worked by luck. And the program travels in a box that nobody opens, one after the other, and only if the last one said that it is ready.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>copies restart while the database is away</td><td>live asks the database</td></tr>
<tr><td>the health check hangs</td><td>a check without a timeout</td></tr>
<tr><td>a few errors at every deploy</td><td>no shutdown hooks, or no time between not ready and closing</td></tr>
<tr><td>an error about a closed pool at the stop</td><td>the pool is closed in <code>onModuleDestroy</code></td></tr>
<tr><td>each copy takes 30 seconds to stop</td><td>an open stream, timer or connection</td></tr>
<tr><td>everything is slow and the database is bored</td><td>the delay of the event loop</td></tr>
<tr><td>a trace has no database spans</td><td>the instrumentation was loaded too late</td></tr>
<tr><td>a page shows its HTML brackets</td><td>another adapter, and a string as the answer</td></tr>
<tr><td>the app runs and only Jest fails after the upgrade</td><td>Node.js older than 24.9</td></tr>
<tr><td>the deploy was a success and nothing works</td><td>nobody waited for ready</td></tr></table></div>
<p>With this, the restaurant runs on its own. One question remains from the first day. Is Nest the right tool for everything. In the last chapter of this module you build the same small service with Fastify and with Hono, measure all of them honestly, and learn how to choose.</p>
''', kw=['recap', 'summary', 'production checklist', 'troubleshooting deploy', 'troubleshooting health checks']),
]

INFO = {'title': 'The service on its own', 'panels': [
    panel([['e', '🩺'], ['t', 'live and ready', {'b': 1, 'size': 11}]], 'Two questions', 'Is it broken, can it serve.', 'Only the first one restarts.'),
    panel([['e', '🌙'], ['t', 'enableShutdownHooks()', {'b': 1, 'size': 11}]], 'Closing time', 'First the sign, then the door.', 'Those inside finish.'),
    panel([['e', '🧵'], ['t', 'traceparent', {'b': 1, 'size': 11}]], 'The slip', 'A bar for each step.', 'A gap is our own code.'),
    panel([['e', '🚢'], ['t', 'FROM node:26-slim', {'b': 1, 'size': 11}]], 'The box', 'Built once, equal everywhere.', 'One copy after the other.')],
    'remember': 'Let live look only at the process, and ready at what is needed now. Turn the sign before you close the door. Do not think on the main thread. Give each request a trace, each version a name, and try the way back before you need it.'}

REAL = [
    ['🕳️', 'The quickest server was the broken one', 'An <a href="https://aws.amazon.com/builders-library/implementing-health-checks/" target="_blank" rel="noopener">article from the library of Amazon</a> tells of a server that sent empty error pages so quickly that the load balancer gave it more and more guests.'],
    ['⏳', 'Twenty thousand spaces', 'On 20 July 2016 one post made a regular expression slow, and <a href="http://stackstatus.net/post/147710624694/outage-postmortem-july-20-2016" target="_blank" rel="noopener">Stack Overflow was down</a> for about 34 minutes. The home page was also the health check.'],
    ['🪜', 'The official list', 'The <a href="https://docs.nestjs.com/migration-guide" target="_blank" rel="noopener">migration guide of Nest</a> names what changed from 11 to 12, with the order of the hooks and the stricter optional parts.'],
]

SAY = [
    say('top', 'Welcome', 'The restaurant opens in another town. The service must say how it feels, stop without hurting anybody, and tell what it has done.',
        'Restaurant दूसरे शहर में खुलता है। Service को बताना है कि वह कैसी है, बिना नुकसान रुकना है, और बताना है कि उसने क्या किया।',
        'Restaurant ಇನ್ನೊಂದು ಊರಿನಲ್ಲಿ ತೆರೆಯುತ್ತದೆ. Service ತಾನು ಹೇಗಿದೆ ಹೇಳಬೇಕು, ಯಾರಿಗೂ ತೊಂದರೆಯಿಲ್ಲದೆ ನಿಲ್ಲಬೇಕು, ಏನು ಮಾಡಿತು ಎಂದು ತಿಳಿಸಬೇಕು.',
        'Restaurant ଅନ୍ୟ ସହରରେ ଖୋଲେ। Service କହିବ ସେ କେମିତି ଅଛି, କାହାକୁ କଷ୍ଟ ନ ଦେଇ ବନ୍ଦ ହେବ, ଏବଂ କଣ କଲା କହିବ।',
        'يفتح المطعم في مدينة أخرى. يجب أن تقول الخدمة كيف حالها، وأن تتوقف من غير أن تؤذي أحداً، وأن تخبر بما فعلته.',
        'Das Restaurant öffnet in einer anderen Stadt. Der Dienst muss sagen, wie es ihm geht, anhalten ohne jemandem zu schaden, und erzählen, was er getan hat.'),
    say('setup', 'Setup', 'You need Terminus, OpenTelemetry and the three adapters. Docker is only needed for the image and the window with the traces.',
        'आपको Terminus, OpenTelemetry और तीनों adapters चाहिए। Docker सिर्फ़ image और traces की window के लिए चाहिए।',
        'Terminus, OpenTelemetry ಮತ್ತು ಮೂರು adapters ಬೇಕು. Docker, image ಮತ್ತು traces ನೋಡಲು ಮಾತ್ರ ಬೇಕು.',
        'Terminus, OpenTelemetry ଓ ତିନୋଟି adapter ଦରକାର। Docker କେବଳ image ଓ traces ଦେଖିବା ପାଇଁ ଦରକାର।',
        'تحتاج إلى Terminus و OpenTelemetry والمحولات الثلاثة. لا تحتاج إلى Docker إلا للصورة ولعرض التتبع.',
        'Du brauchst Terminus, OpenTelemetry und die drei Adapter. Docker ist nur für das Image und das Fenster mit den Traces nötig.'),
    say('health', 'Health', 'Is the child ill, and can it begin. These are two questions. Do not call the doctor because the school bag is on the bus.',
        'बच्चा बीमार है या नहीं, और क्या वह शुरू कर सकता है। ये दो सवाल हैं। Bag bus में छूटा हो तो doctor को न बुलाएँ।',
        'ಮಗುವಿಗೆ ಅನಾರೋಗ್ಯವೇ, ಮತ್ತು ಅದು ಪ್ರಾರಂಭಿಸಬಹುದೇ. ಇವು ಎರಡು ಪ್ರಶ್ನೆ. Bag, bus ನಲ್ಲಿದೆ ಎಂದು doctor ಕರೆಯಬೇಡಿ.',
        'ପିଲା ଅସୁସ୍ଥ କି, ଏବଂ ସେ ଆରମ୍ଭ କରିପାରିବ କି। ଏହା ଦୁଇଟି ପ୍ରଶ୍ନ। Bag bus ରେ ରହିଗଲେ doctor ଡାକନ୍ତୁ ନାହିଁ।',
        'هل الطفل مريض، وهل يستطيع أن يبدأ. هذان سؤالان. لا تستدع الطبيب لأن الحقيبة بقيت في الحافلة.',
        'Ist das Kind krank, und kann es anfangen. Das sind zwei Fragen. Ruf keinen Arzt, weil die Schultasche im Bus liegt.'),
    say('stop', 'Closing time', 'Turn the sign at the door first. Then close the door, let everybody finish, and switch off the light at the end.',
        'पहले दरवाज़े की तख्ती पलटें। फिर दरवाज़ा बंद करें, सबको पूरा करने दें, और आखिर में बत्ती बुझाएँ।',
        'ಮೊದಲು ಬಾಗಿಲ ಫಲಕ ತಿರುಗಿಸಿ. ನಂತರ ಬಾಗಿಲು ಮುಚ್ಚಿ, ಎಲ್ಲರೂ ಮುಗಿಸಲಿ, ಕೊನೆಗೆ ದೀಪ ಆರಿಸಿ.',
        'ଆଗ ଦ୍ୱାରର ଫଳକ ଓଲଟାନ୍ତୁ। ତାପରେ ଦ୍ୱାର ବନ୍ଦ କରନ୍ତୁ, ସମସ୍ତେ ସାରନ୍ତୁ, ଶେଷରେ ବତୀ ଲିଭାନ୍ତୁ।',
        'اقلب اللافتة على الباب أولاً. ثم أغلق الباب، ودع الجميع ينتهون، وأطفئ النور في النهاية.',
        'Dreh zuerst das Schild an der Tür um. Dann schließ die Tür, lass alle fertig essen, und mach am Ende das Licht aus.'),
    say('lag', 'The only waiter', 'There is only one waiter. If he does the tax papers, a glass of water takes ten minutes.',
        'Waiter एक ही है। वह tax के काग़ज़ करने बैठ जाए, तो पानी का एक glass दस minute लेता है।',
        'ಒಬ್ಬನೇ waiter ಇದ್ದಾನೆ. ಅವನು tax ಕಾಗದ ಮಾಡಲು ಕುಳಿತರೆ, ಒಂದು ಲೋಟ ನೀರಿಗೆ ಹತ್ತು ನಿಮಿಷ.',
        'ଜଣେ ମାତ୍ର waiter ଅଛି। ସେ tax କାଗଜ କରିବାକୁ ବସିଲେ, ଗୋଟିଏ ଗ୍ଲାସ ପାଣିକୁ ଦଶ ମିନିଟ ଲାଗେ।',
        'هناك نادل واحد فقط. إذا جلس ليعمل أوراق الضرائب فإن كوب الماء يستغرق عشر دقائق.',
        'Es gibt nur einen Kellner. Wenn er die Steuerpapiere macht, dauert ein Glas Wasser zehn Minuten.'),
    say('trace', 'The slip', 'A total of five days explains nothing. The slip with the stamps shows on which shelf the parcel was lying.',
        'कुल पाँच दिन कुछ नहीं समझाते। मुहरों वाली पर्ची दिखाती है कि parcel किस shelf पर पड़ा था।',
        'ಒಟ್ಟು ಐದು ದಿನ ಏನನ್ನೂ ವಿವರಿಸುವುದಿಲ್ಲ. ಮುದ್ರೆಗಳ ಚೀಟಿ, parcel ಯಾವ shelf ನಲ್ಲಿತ್ತು ತೋರಿಸುತ್ತದೆ.',
        'ମୋଟ ପାଞ୍ଚ ଦିନ କିଛି ବୁଝାଏ ନାହିଁ। ମୋହର ଥିବା ଚିଠା ଦେଖାଏ parcel କେଉଁ shelf ରେ ପଡ଼ିଥିଲା।',
        'مجموع خمسة أيام لا يفسر شيئاً. الورقة ذات الأختام تبين على أي رف كان الطرد.',
        'Eine Summe von fünf Tagen erklärt nichts. Der Zettel mit den Stempeln zeigt, auf welchem Regal das Paket lag.'),
    say('adapters', 'Three engines', 'Three engines drive the same bus. You notice the difference on the first cold morning.',
        'तीन engine एक ही bus चलाते हैं। फ़र्क पहली ठंडी सुबह दिखता है।',
        'ಮೂರು engine ಒಂದೇ bus ಓಡಿಸುತ್ತವೆ. ವ್ಯತ್ಯಾಸ ಮೊದಲ ಚಳಿಯ ಬೆಳಿಗ್ಗೆ ಗೊತ್ತಾಗುತ್ತದೆ.',
        'ତିନୋଟି engine ଗୋଟିଏ bus ଚଳାଏ। ପାର୍ଥକ୍ୟ ପ୍ରଥମ ଥଣ୍ଡା ସକାଳେ ଜଣାପଡ଼େ।',
        'ثلاثة محركات تقود الحافلة نفسها. تلاحظ الفرق في أول صباح بارد.',
        'Drei Motoren fahren denselben Bus. Den Unterschied merkst du am ersten kalten Morgen.'),
    say('upgrade', 'The upgrade', 'New wires show which socket worked by luck. Read the list, and look at the order of the hooks yourself.',
        'नए तार बताते हैं कि कौन सा socket किस्मत से चल रहा था। List पढ़ें, और hooks का क्रम खुद देखें।',
        'ಹೊಸ ತಂತಿಗಳು ಯಾವ socket ಅದೃಷ್ಟದಿಂದ ಕೆಲಸ ಮಾಡುತ್ತಿತ್ತು ತೋರಿಸುತ್ತವೆ. ಪಟ್ಟಿ ಓದಿ, hooks ಕ್ರಮವನ್ನು ಸ್ವತಃ ನೋಡಿ.',
        'ନୂଆ ତାର ଦେଖାଏ କେଉଁ socket ଭାଗ୍ୟରେ ଚାଲୁଥିଲା। ତାଲିକା ପଢ଼ନ୍ତୁ, hooks ର କ୍ରମ ନିଜେ ଦେଖନ୍ତୁ।',
        'الأسلاك الجديدة تظهر أي مقبس كان يعمل بالحظ. اقرأ القائمة، وانظر بنفسك إلى ترتيب الخطافات.',
        'Neue Leitungen zeigen, welche Steckdose nur aus Glück ging. Lies die Liste, und sieh dir die Reihenfolge der Hooks selbst an.'),
    say('ship', 'The box', 'Pack the program into a box that nobody opens on the way. Replace the copies one after the other, and only when the last one is ready.',
        'Program को ऐसे box में रखें जिसे रास्ते में कोई न खोले। Copies एक एक करके बदलें, और तभी जब पिछली तैयार हो।',
        'Program ಅನ್ನು ದಾರಿಯಲ್ಲಿ ಯಾರೂ ತೆರೆಯದ box ನಲ್ಲಿ ಹಾಕಿ. Copies ಒಂದೊಂದಾಗಿ ಬದಲಿಸಿ, ಹಿಂದಿನದು ಸಿದ್ಧವಾದಾಗ ಮಾತ್ರ.',
        'Program କୁ ଏମିତି box ରେ ରଖନ୍ତୁ ଯାହାକୁ ବାଟରେ କେହି ଖୋଲନ୍ତି ନାହିଁ। Copies ଗୋଟିଏ ପରେ ଗୋଟିଏ ବଦଳାନ୍ତୁ, ପୂର୍ବଟି ପ୍ରସ୍ତୁତ ହେଲେ ମାତ୍ର।',
        'ضع البرنامج في صندوق لا يفتحه أحد في الطريق. استبدل النسخ واحدة تلو الأخرى، وفقط عندما تكون الأخيرة جاهزة.',
        'Pack das Programm in eine Kiste, die unterwegs niemand öffnet. Tausche die Kopien nacheinander aus, und nur wenn die letzte bereit ist.'),
    say('lab', 'Lab', 'Let a small script ask every fifty milliseconds while you stop, break and deploy the service. Count the errors.',
        'एक छोटी script हर पचास millisecond पर पूछे, जबकि आप service रोकें, तोड़ें और deploy करें। Errors गिनें।',
        'ಚಿಕ್ಕ script ಪ್ರತಿ ಐವತ್ತು millisecond ಗೆ ಕೇಳಲಿ, ನೀವು service ನಿಲ್ಲಿಸಿ, ಮುರಿಯಿರಿ, deploy ಮಾಡಿ. Errors ಎಣಿಸಿ.',
        'ଛୋଟ script ପ୍ରତି ପଚାଶ millisecond ରେ ପଚାରୁ, ଆପଣ service ବନ୍ଦ କରନ୍ତୁ, ଭାଙ୍ଗନ୍ତୁ, deploy କରନ୍ତୁ। Errors ଗଣନ୍ତୁ।',
        'دع نصاً صغيراً يسأل كل خمسين جزءاً من الألف من الثانية بينما توقف الخدمة وتكسرها وتنشرها. عدّ الأخطاء.',
        'Lass ein kleines Skript alle fünfzig Millisekunden fragen, während du den Dienst anhältst, kaputt machst und auslieferst. Zähle die Fehler.'),
    say('recap', 'Recap', 'Health, a clean stop, a free main thread, a trace, an engine, an upgrade and a box. Now the restaurant runs without you.',
        'Health, साफ़ stop, खाली main thread, trace, engine, upgrade और box। अब restaurant आपके बिना चलता है।',
        'Health, ಶುದ್ಧ stop, ಬಿಡುವಾದ main thread, trace, engine, upgrade ಮತ್ತು box. ಈಗ restaurant ನೀವಿಲ್ಲದೆ ನಡೆಯುತ್ತದೆ.',
        'Health, ସଫା stop, ଖାଲି main thread, trace, engine, upgrade ଓ box। ଏବେ restaurant ଆପଣଙ୍କ ବିନା ଚାଲେ।',
        'الصحة والتوقف النظيف والخيط الرئيسي الحر والتتبع والمحرك والترقية والصندوق. الآن يعمل المطعم من دونك.',
        'Gesundheit, ein sauberer Stopp, ein freier Hauptthread, ein Trace, ein Motor, ein Upgrade und eine Kiste. Jetzt läuft das Restaurant ohne dich.'),
    say('practice', 'Practice', 'Sum up a health answer, find the gap in a trace, count times in boxes and plan a roll out.',
        'Health का जवाब जोड़ें, trace में खाली जगह ढूँढें, समय को boxes में गिनें और roll out की योजना बनाएँ।',
        'Health ಉತ್ತರ ಒಟ್ಟುಗೂಡಿಸಿ, trace ನಲ್ಲಿ ಖಾಲಿ ಜಾಗ ಹುಡುಕಿ, ಸಮಯವನ್ನು boxes ನಲ್ಲಿ ಎಣಿಸಿ, roll out ಯೋಜಿಸಿ.',
        'Health ଉତ୍ତର ଯୋଡ଼ନ୍ତୁ, trace ରେ ଖାଲି ଜାଗା ଖୋଜନ୍ତୁ, ସମୟକୁ boxes ରେ ଗଣନ୍ତୁ, roll out ଯୋଜନା କରନ୍ତୁ।',
        'اجمع إجابة الصحة، وابحث عن الفجوة في التتبع، وعدّ الأزمنة في صناديق، وخطط للنشر.',
        'Fasse eine Gesundheitsantwort zusammen, finde die Lücke in einem Trace, zähle Zeiten in Kästen und plane eine Auslieferung.'),
]

QUIZ = spread([
    quiz('e', 'The database is down for a minute. What should the live question answer?', ['200, because the process itself is fine', '503, so that the copy is restarted', '404', 'Nothing, until the database is back'], 0, 'Would a new process repair the database?', 'Live decides about a restart, and a restart helps only a broken process. Ready is the one that says no here.'),
    quiz('e', 'What does a trace show that a log line with the total time does not?', ['Which step used the time', 'Who the user is', 'How many copies run', 'Whether the image is new'], 0, 'Think of the parcel.', 'The total says how long, and the bars inside say where. The other things belong to the log or to the platform.'),
    quiz('e', 'Why does the second stage of the Dockerfile not contain the TypeScript compiler?', ['The running program does not need it', 'TypeScript does not work on Linux', 'It would change the result', 'npm forbids it'], 0, 'What runs in production, the .ts or the .js files?', 'Only the finished JavaScript runs. What is left out makes the image smaller and gives an attacker fewer tools.'),
    quiz('m', 'A health check without a timeout asks a database that takes the connection and never answers. What does the platform see?', ['No answer, until its own patience ends', 'A 503 at once', 'A 200', 'A restart of the database'], 0, 'Is silence an error?', 'Silence throws nothing, so the check waits. With withTimeout it would say no after half a second and give a reason.'),
    quiz('m', 'At every deploy there are a few refused connections, although all requests that were inside are finished. What is missing?', ['Some time in which the copy says not ready and still serves', 'A longer patience of the platform', 'More memory', 'A second database'], 0, 'Who still sends guests after the signal?', 'The load balancer hears about the stop a little late. In this time the door must still be open. A longer patience would only help those inside.'),
    quiz('m', 'Where do you close the pool of connections to the database?', ['In onApplicationShutdown', 'In onModuleDestroy', 'In onModuleInit', 'Before enableShutdownHooks'], 0, 'When is the last request served?', 'Requests are finished between beforeApplicationShutdown and onApplicationShutdown. Anything they need must live until then.'),
    quiz('m', 'A calculation of one second is put into an <code>async</code> function. Do the other guests still wait?', ['Yes, it still runs on the main thread', 'No, async starts a thread', 'Only the first one', 'No, if await is used'], 0, 'What does the word async change?', 'It changes how the result is handed over, and not where the work is done. A worker thread, slices or a job would help.'),
    quiz('m', 'After changing from Express to the NodeAdapter, the traffic of the phones grows, and everything still works. What is a likely reason?', ['The answers have no ETag any more', 'JSON became longer', 'The routes are called twice', 'The phones use HTTP/2'], 0, 'How does a phone find out that nothing has changed?', 'Express adds an ETag, and the phone gets a short 304. Without it, the full answer is sent each time.'),
    quiz('h', 'After the upgrade to 12, the app does not start and names a missing part in a subclass. It started with 11. What happened?', ['The mark Optional of the parent no longer counts for a constructor of the subclass', 'The part was deleted by the upgrade', 'Subclasses are not allowed any more', 'The order of the modules changed'], 0, 'Which class declares the constructor?', 'Version 12 reads the mark from the class with the constructor. Before, a missing part became undefined in silence. Write the mark again, or provide the part.'),
    quiz('h', 'A metric counts each request under its full address, such as <code>/dishes/48213</code>. What goes wrong?', ['There are as many series as dishes, and the monitoring drowns', 'The times become wrong', 'Nothing, this is the exact way', 'The route is blocked'], 0, 'How many different names will there be?', 'Each dish makes a line of its own with one request in it. Take the pattern of the route, so that there is one line for all dishes.'),
    quiz('h', 'A roll out waits for ready. The new version has a wrong password for the database, and ready asks the database. What do the guests notice?', ['Nothing, the old copies go on serving', 'One of three requests fails', 'Everything is down', 'It gets slower'], 0, 'When is an old copy stopped?', 'Only after a new one has said that it is ready. This one never does, so the roll out stands still and all old copies stay.'),
    quiz('x', 'The spans of your own code are in the trace, but the queries of <code>pg</code> are missing. The packages are installed. What do you check first?', ['Whether the tracing file was loaded before everything else', 'Whether the database is slow', 'Whether the span was ended', 'Whether the trace id is valid'], 0, 'How does the package get into pg?', 'It changes the library while it is loaded. If pg was loaded first, it stays as it was, without an error. Use --import on the command line.'),
])

CALC = [
    calc('e', 'Ready is asked every 5 seconds, and 3 bad answers in a row count as no. The service breaks right after a good answer. After how many seconds is it taken out?', '15', 'When do the bad answers come?', ['They come after 5, 10 and 15 seconds.']),
    calc('e', 'A copy says not ready for 12 seconds and still serves. Its longest request takes 20 seconds. How many seconds of patience does the platform need at least?', '32', 'Someone can come in at the last moment.', ['<span class="eq">12 + 20 = 32</span>', 'In practice, add a reserve.']),
    calc('m', 'A roll out replaces 6 copies one after the other. A new copy is ready after 25 seconds, and an old one needs 15 seconds to stop. The next step begins when both are done. How many seconds does it take?', '240', 'Time of one step, times six.', ['<span class="eq">25 + 15 = 40</span>', '<span class="eq">6 × 40 = 240</span>, that is 4 minutes']),
    calc('m', 'The menu needs 2 ms of the main thread, and there are 200 requests per second. How many ms per second are left for calculations?', '600', 'How long is the loop busy?', ['<span class="eq">200 × 2 = 400</span>', '<span class="eq">1000 − 400 = 600</span>', 'Do not plan to use all of it, since queues grow long before.']),
    calc('m', 'There are 400 requests per second, and each trace has 8 kB. You keep 5 of 100. How many GB per day is that? Use 1 GB = 1,000,000 kB, and round to a whole number.', '14', 'First kB per second, then times 86,400.', ['<span class="eq">400 × 0.05 × 8 = 160</span> kB per second', '<span class="eq">160 × 86400 = 13824000</span> kB, about 14 GB']),
    calc('h', 'Of 1,000 requests, 940 took up to 50 ms, 45 up to 200 ms, and 15 up to 1,000 ms. Within which limit did 99 of 100 get their answer?', '1000', 'Add up the boxes until you have 990.', ['<span class="eq">940 + 45 = 985</span>, which is not enough', '<span class="eq">985 + 15 = 1000</span>, so the limit is 1,000 ms']),
]

EX = [
    ex('summary', 'e', 'One answer from many', '<p>Write <code>health(parts)</code>. <code>parts</code> is an object such as <code>{ database: "up", mail: "degraded" }</code>. Return <code>{ status, code, bad }</code>. If one part is down, the status is <code>"error"</code> and the code 503. If none is down and one is degraded, it is <code>"degraded"</code> and 200. Otherwise it is <code>"ok"</code> and 200. <code>bad</code> is the sorted list of all names that are not up.</p>',
       'function health(parts) {\n  \n}\n',
       [('health({ database: "up", mail: "degraded" })', {'status': 'degraded', 'code': 200, 'bad': ['mail']}), ('health({ mail: "degraded", database: "down" })', {'status': 'error', 'code': 503, 'bad': ['database', 'mail']}), ('health({})', {'status': 'ok', 'code': 200, 'bad': []})],
       'function health(parts) {\n  const states = Object.values(parts);\n  const status = states.includes("down") ? "error" : states.includes("degraded") ? "degraded" : "ok";\n  const bad = Object.keys(parts).filter(name => parts[name] !== "up").sort();\n  return { status, code: status === "error" ? 503 : 200, bad };\n}',
       hint='Ask for down first.', why='An empty list is healthy. This is the live question.'),
    ex('boxes', 'm', 'Times in boxes', '<p>Write <code>within(times, limits, part)</code>. <code>limits</code> are sorted. Count each time in the first box whose limit it does not exceed. Return the smallest limit within which at least <code>part</code> of all times lie, such as 0.95. If a time is above the last limit, it counts for no box. If no limit is enough, return <code>null</code>.</p>',
       'function within(times, limits, part) {\n  \n}\n',
       [('within([10, 20, 30, 300], [50, 200, 1000], 0.75)', 50), ('within([10, 20, 30, 300], [50, 200, 1000], 0.95)', 1000), ('within([50, 51], [50, 200], 0.5)', 50), ('within([10, 5000], [50, 200], 0.95)', None)],
       'function within(times, limits, part) {\n  const wanted = times.length * part;\n  for (const limit of limits) {\n    if (times.filter(t => t <= limit).length >= wanted) return limit;\n  }\n  return null;\n}',
       hint='For each limit, count how many times are not above it.', why='The boxes give only a limit and not the exact time. They need the same little memory for ten requests and for ten million.'),
    ex('gap', 'h', 'The gap in the trace', '<p>Write <code>gap(span)</code>. A span has <code>start</code>, <code>end</code> and <code>children</code>, a list of spans that lie inside of it and may overlap each other. Return how many milliseconds of the span are covered by no child. Look only at its direct children.</p>',
       'function gap(span) {\n  \n}\n',
       [('gap({ start: 0, end: 1000, children: [{ start: 30, end: 35, children: [] }] })', 995), ('gap({ start: 0, end: 100, children: [{ start: 50, end: 90, children: [] }, { start: 10, end: 60, children: [] }] })', 20), ('gap({ start: 5, end: 25, children: [] })', 20), ('gap({ start: 0, end: 100, children: [{ start: 0, end: 80, children: [] }, { start: 20, end: 30, children: [] }] })', 20)],
       'function gap(span) {\n  let free = 0, reached = span.start;\n  for (const child of [...span.children].sort((a, b) => a.start - b.start)) {\n    if (child.start > reached) free += child.start - reached;\n    reached = Math.max(reached, child.end);\n  }\n  return free + Math.max(0, span.end - reached);\n}',
       hint='Sort by the start, and remember how far everything is covered.', why='Adding up the children would count overlapping queries twice and can give a negative gap.'),
    ex('rollout', 'h', 'One copy after the other', '<p>Write <code>rollOut(copies, isReady)</code>. All copies begin with version <code>"old"</code>. For each place in turn, a new copy is started. If <code>isReady(place)</code> is true, it replaces the old one. If not, stop at once and leave everything else as it is. Return <code>{ copies, done }</code>, with the list of versions.</p>',
       'function rollOut(copies, isReady) {\n  \n}\n',
       [('rollOut(3, () => true)', {'copies': ['new', 'new', 'new'], 'done': True}), ('rollOut(3, () => false)', {'copies': ['old', 'old', 'old'], 'done': False}), ('rollOut(4, place => place < 2)', {'copies': ['new', 'new', 'old', 'old'], 'done': False})],
       'function rollOut(copies, isReady) {\n  const list = Array.from({ length: copies }, () => "old");\n  for (let place = 0; place < copies; place++) {\n    if (!isReady(place)) return { copies: list, done: false };\n    list[place] = "new";\n  }\n  return { copies: list, done: true };\n}',
       hint='Ask before you replace.', why='The third case is real life. Two versions run side by side, and both must be able to work with the same database.'),
]

T = {
    'slug': 'nest-ship', 'title': 'NestJS in production: health, a clean stop, traces, adapters and the upgrade', 'short': 'Shipping NestJS', 'emoji': '🚢',
    'module': MODULE, 'minutes': 80, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz3.js'], 'added': '2026-12-25',
    'lead': 'The restaurant opens in another town, and none of us will be there. In this chapter the service learns to look after itself. You will see a health check that would have restarted everything for nothing, a guest who loses his bill in the middle of a deploy, one report that makes ten people wait, a slow query found in ten seconds, one controller that behaves differently on three engines, and a program that worked by luck until version 12.',
    'desc': 'NestJS 12 in production: liveness and readiness with @nestjs/terminus, timeouts and degraded states, shutdown hooks and gracefulShutdownTimeoutMs, event loop delay and worker threads, OpenTelemetry traces with Express and pg, Express, Fastify and Node adapters compared, the upgrade from NestJS 11, Docker images and rolling updates.',
    'summary': 'A database that is closed and one that is silent, a deploy while somebody pays, one waiter with tax papers, a trace as a tree, five questions to three engines, the same program on version 11 and 12, a box in two stages, a roll out that stops itself, a queue that is too old, times in boxes and a trace that goes through a queue.',
    'keywords': ['NestJS production', '@nestjs/terminus', 'liveness', 'readiness', 'graceful shutdown', 'enableShutdownHooks', 'event loop delay', 'worker threads', 'OpenTelemetry', 'NodeAdapter', 'FastifyAdapter', 'NestJS 11 to 12', 'Docker', 'Kubernetes', 'rolling update'],
    'qa_intro': 'Most of this chapter can be tested by switching things off. Read the parts on health and on closing time first, and keep a small script that sends a request every 50 milliseconds.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
