# Chapter: tests for a NestJS 12 service. Vitest 5.1.2 with SWC, @nestjs/testing, supertest, a contract test for a fake and a
# real repository, PostgreSQL from a template, guards and clocks, races and shuffled tests.
# Every program is compiled and run. Widgets: assets/nodeviz3.js (ndboundary, ndswap, ndclean, ndflaky).
import re

from kit import NEST_TSCONFIG, part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}
VCONF = r'''
import { defineConfig } from "vitest/config";

export default defineConfig({ test: { include: ["src/**/*.spec.ts"] } });
'''
VT_CLEAN = [(r' \d+(\.\d+)?m?s$', ''), (r'(?m) +\d+(\.\d+)?m?s$', ''), (r'(?m)^ +(Start at|Duration|Seed) .*$', ''), (r'(?m)^ RUN .*$', ''), (r'\n{3,}', '\n\n')]


def vt(files, label, args='', show=None, conf=VCONF, **kw):
    """A project whose tests run with Vitest. Times are cut, because they change with every build."""
    kw['replace'] = kw.get('replace', []) + VT_CLEAN
    c = nest({**files, 'vitest.config.mjs': conf}, label, show=show or [n for n in files if n.startswith('src/')], **kw)
    c['pre'] = 'tsc -p . --noEmit && vitest run --reporter=verbose' + (' ' + args if args else '')
    c['shown_cmd'] = '$ npx tsc -p . --noEmit\n$ npx vitest run --reporter=verbose' + (' ' + args if args else '')
    return c


BILL = r'''
export interface Line { price: number; count: number }                 // price in whole rupees

export class BillService {
  /** From 1,000 rupees on, the guest gets 10 percent off. Paise are dropped. */
  total(lines: Line[]) {
    const sum = lines.reduce((s, line) => s + line.price * line.count, 0);
    return sum > 1000 ? Math.floor(sum * 0.9) : sum;
  }
}
'''
CODES['plain'] = vt({'src/bill.service.ts': BILL, 'src/bill.service.spec.ts': r'''
import { describe, expect, it } from "vitest";
import { BillService } from "./bill.service.js";

describe("the bill", () => {
  const bill = new BillService();                                        // no Nest, no server, one plain object

  it("adds up price times count", () => {
    expect(bill.total([{ price: 120, count: 2 }, { price: 60, count: 1 }])).toBe(300);
  });
  it("is zero for an empty table", () => expect(bill.total([])).toBe(0));

  it.each([
    [999, 999],                                                          // just below the line
    [1000, 900],                                                         // on the line
    [1001, 900],                                                         // just above it, 900.9 without the paise
  ])("a sum of %i costs %i", (price, wanted) => {
    expect(bill.total([{ price, count: 1 }])).toBe(wanted);
  });
});
'''}, 'Five small tests for one rule', expect='fail', until=r'⎯⎯⎯\[1/1\]|^   ❯|^ ❯')

MENU = r'''
import { Injectable } from "@nestjs/common";
export interface Dish { id: number; name: string; price: number }

@Injectable()
export class MenuRepository {                                            // stands for the real one, with SQL inside
  async byId(id: number): Promise<Dish | null> { throw new Error(`no database in this test, dish ${id}`); }
}
'''
PAY = r'''
import { Injectable } from "@nestjs/common";

@Injectable()
export class PaymentGateway {                                            // talks to the bank and costs real money
  async charge(guest: string, rupees: number): Promise<{ receipt: string }> {
    throw new Error(`the real bank was asked for ${rupees} rupees of ${guest}`);
  }
}
'''
ORD = r'''
import { Injectable, Logger, NotFoundException, ServiceUnavailableException } from "@nestjs/common";
import { MenuRepository } from "./menu.repository.js";
import { PaymentGateway } from "./payment.gateway.js";

@Injectable()
export class OrdersService {
  private readonly log = new Logger(OrdersService.name);
  readonly kitchen: string[] = [];                                       // the slips that the cook sees

  constructor(private readonly menu: MenuRepository, private readonly payments: PaymentGateway) {}

  async order(guest: string, dishId: number, count: number) {
    const dish = await this.menu.byId(dishId);
    if (!dish) throw new NotFoundException(`Dish ${dishId} is not on the menu`);
    try {
      const { receipt } = await this.payments.charge(guest, dish.price * count);
      this.kitchen.push(`${count} x ${dish.name}`);
      return { dish: dish.name, count, receipt };
    } catch (error) {
      this.log.warn("payment failed", { guest, dishId });
      throw new ServiceUnavailableException("The payment did not work, nothing was ordered", { cause: error });
    }
  }
}
'''
OMOD = r'''
import { Module } from "@nestjs/common";
import { MenuRepository } from "./menu.repository.js";
import { OrdersService } from "./orders.service.js";
import { PaymentGateway } from "./payment.gateway.js";

@Module({ providers: [OrdersService, MenuRepository, PaymentGateway] })
export class OrdersModule {}
'''
OSPEC = r'''
import { CapturingLogger, Test } from "@nestjs/testing";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MenuRepository } from "./menu.repository.js";
import { OrdersModule } from "./orders.module.js";
import { OrdersService } from "./orders.service.js";
import { PaymentGateway } from "./payment.gateway.js";

describe("ordering", () => {
  const menu = { byId: async (id: number) => id === 1 ? { id, name: "Idli", price: 60 } : null };
  const payments = { charge: vi.fn<PaymentGateway["charge"]>() };
  const logs = new CapturingLogger();
  let orders: OrdersService;

  beforeEach(async () => {
    payments.charge.mockReset().mockResolvedValue({ receipt: "R-1" });
    logs.clear();
    const app = await Test.createTestingModule({ imports: [OrdersModule] })
      .overrideProvider(MenuRepository).useValue(menu)
      .overrideProvider(PaymentGateway).useValue(payments)
      .setLogger(logs).compile();
    orders = app.get(OrdersService);                                     // a fresh one for every test
  });

  it("charges the price times the count and tells the kitchen", async () => {
    expect(await orders.order("Ravi", 1, 3)).toEqual({ dish: "Idli", count: 3, receipt: "R-1" });
    expect(payments.charge).toHaveBeenCalledExactlyOnceWith("Ravi", 180);
    expect(orders.kitchen).toEqual(["3 x Idli"]);
  });
  it("cooks nothing when the bank says no", async () => {
    payments.charge.mockRejectedValue(new Error("card refused"));
    await expect(orders.order("Ravi", 1, 3)).rejects.toMatchObject({ status: 503 });
    expect(orders.kitchen).toEqual([]);
    logs.assertLogged({ level: "warn", context: "OrdersService", message: /payment failed/ });
  });
  it("asks for no money when the dish does not exist", async () => {
    await expect(orders.order("Ravi", 9, 1)).rejects.toMatchObject({ status: 404 });
    expect(payments.charge).not.toHaveBeenCalled();
  });
});
'''
OFILES = {'src/menu.repository.ts': MENU, 'src/payment.gateway.ts': PAY, 'src/orders.service.ts': ORD, 'src/orders.module.ts': OMOD, 'src/orders.service.spec.ts': OSPEC}
CODES['module'] = vt(OFILES, 'The real module, with two parts exchanged')
CODES['nometa'] = vt({**OFILES, 'tsconfig.json': re.sub(r'"emitDecoratorMetadata": true,\s*', '', NEST_TSCONFIG)}, 'The same tests with one line less in tsconfig.json', show=['tsconfig.json'], expect='fail', keep=r'Error: Nest|TypeError|×|Tests ')

MREPO = r'''
import { ConflictException } from "@nestjs/common";
import type { Pool } from "pg";

export interface Dish { id: number; name: string; price: number }
export interface MenuStore {
  add(name: string, price: number): Promise<Dish>;
  cheap(max: number): Promise<Dish[]>;                                   // the cheapest first
}
export class PgMenu implements MenuStore {
  constructor(private readonly db: Pool) {}
  async add(name: string, price: number) {
    try { return (await this.db.query("insert into dishes (name, price) values ($1, $2) returning id, name, price", [name, price])).rows[0]; }
    catch (e) { if ((e as { code?: string }).code === "23505") throw new ConflictException(`${name} is on the menu already`); throw e; }
  }
  async cheap(max: number) { return (await this.db.query("select id, name, price from dishes where price <= $1 order by price, id", [max])).rows; }
}
'''
FAKE = r'''
import type { Dish, MenuStore } from "./menu.store.js";

export class FakeMenu implements MenuStore {                             // for the fast tests of all other classes
  private readonly dishes: Dish[] = [];
  async add(name: string, price: number) {
    const dish = { id: this.dishes.length + 1, name, price };
    this.dishes.push(dish);
    return dish;
  }
  async cheap(max: number) { return this.dishes.filter(d => d.price < max).sort((a, b) => a.price - b.price); }
}
'''
SQLT = r'''
create table dishes (id integer generated always as identity primary key, name text not null unique, price integer not null check (price > 0));
'''
CSPEC = r'''
import { Pool } from "pg";
import { readFileSync } from "node:fs";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { FakeMenu } from "./fake.menu.js";
import { type MenuStore, PgMenu } from "./menu.store.js";

const db = new Pool({ connectionString: process.env.DATABASE_URL });
beforeAll(async () => { await db.query(readFileSync("schema.sql", "utf8")); });
afterAll(() => db.end());

describe.each([
  ["the fake", async () => new FakeMenu()],
  ["PostgreSQL", async () => { await db.query("truncate dishes restart identity"); return new PgMenu(db); }],
] as [string, () => Promise<MenuStore>][])("a menu store, %s", (_, make) => {
  let menu: MenuStore;
  beforeEach(async () => { menu = await make(); });

  it("gives a new dish an id", async () => expect(await menu.add("Idli", 60)).toEqual({ id: 1, name: "Idli", price: 60 }));
  it("lists the cheapest first", async () => {
    await menu.add("Dosa", 120); await menu.add("Idli", 60);
    expect((await menu.cheap(500)).map(d => d.name)).toEqual(["Idli", "Dosa"]);
  });
  it("includes a dish that costs exactly the maximum", async () => {
    await menu.add("Idli", 60);
    expect(await menu.cheap(60)).toHaveLength(1);
  });
  it("refuses the same name twice", async () => {
    await menu.add("Idli", 60);
    await expect(menu.add("Idli", 70)).rejects.toMatchObject({ status: 409 });
  });
});
'''
CODES['contract'] = vt({'schema.sql': SQLT, 'src/menu.store.ts': MREPO, 'src/fake.menu.ts': FAKE, 'src/menu.store.spec.ts': CSPEC}, 'One list of promises, two stores', db=True, expect='fail', keep=r'✓|×|Tests ')

HCTL = r'''
import { Body, Controller, Get, Module, Param, ParseIntPipe, Post } from "@nestjs/common";
import { z } from "zod";

const NewDish = z.strictObject({ name: z.string().trim().min(2).max(40), price: z.int().min(1) });

@Controller("menu")
class MenuController {
  private readonly dishes = [{ id: 1, name: "Idli", price: 60 }];
  @Get(":id") one(@Param("id", ParseIntPipe) id: number) { return this.dishes.find(d => d.id === id) ?? null; }
  @Post() add(@Body({ schema: NewDish }) dish: z.output<typeof NewDish>) {
    const saved = { id: this.dishes.length + 1, ...dish };
    this.dishes.push(saved);
    return saved;
  }
}
@Module({ controllers: [MenuController] })
export class AppModule {}
'''
HMAIN = r'''
import "reflect-metadata";
import { StandardSchemaValidationPipe } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule);
app.setGlobalPrefix("api");
app.useGlobalPipes(new StandardSchemaValidationPipe());
await app.listen(3000);
'''
HSPEC = r'''
import type { INestApplication } from "@nestjs/common";
import { Test } from "@nestjs/testing";
import request from "supertest";
import { afterAll, beforeAll, expect, it } from "vitest";
import { AppModule } from "./app.module.js";

let app: INestApplication;
beforeAll(async () => {
  app = (await Test.createTestingModule({ imports: [AppModule] }).compile()).createNestApplication();
  await app.init();
});
afterAll(() => app.close());

it("adds a dish", async () => { await request(app.getHttpServer()).post("/api/menu").send({ name: "Vada", price: 80 }).expect(201); });
it("refuses a negative price", async () => { await request(app.getHttpServer()).post("/menu").send({ name: "Vada", price: -80 }).expect(400); });
'''
CODES['bare'] = vt({'src/app.module.ts': HCTL, 'src/main.ts': HMAIN, 'src/menu.e2e.spec.ts': HSPEC}, 'A test that builds another app than main.ts', expect='fail', keep=r'✓|×|Tests |Error: expected')
CONF = r'''
import { type INestApplication, StandardSchemaValidationPipe } from "@nestjs/common";

export function configure(app: INestApplication) {                       // everything that main.ts used to say
  app.setGlobalPrefix("api");
  app.useGlobalPipes(new StandardSchemaValidationPipe());
  return app;
}
'''
CODES['http'] = vt({'src/app.module.ts': HCTL, 'src/configure.ts': CONF, 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";
import { configure } from "./configure.js";

await configure(await NestFactory.create(AppModule)).listen(3000);
''', 'src/menu.e2e.spec.ts': r'''
import type { INestApplication } from "@nestjs/common";
import { Test } from "@nestjs/testing";
import request from "supertest";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { AppModule } from "./app.module.js";
import { configure } from "./configure.js";

describe("the menu over HTTP", () => {
  let app: INestApplication;
  beforeAll(async () => {
    app = configure((await Test.createTestingModule({ imports: [AppModule] }).compile()).createNestApplication());
    await app.init();                                                    // no fixed port, supertest takes a free one
  });
  afterAll(() => app.close());
  const http = () => request(app.getHttpServer());

  it("adds a dish and finds it again", async () => {
    const { body, headers } = await http().post("/api/menu").send({ name: "  Vada ", price: 80 }).expect(201);
    expect(body).toEqual({ id: 2, name: "Vada", price: 80 });
    expect(headers["content-type"]).toMatch(/json/);
    await http().get(`/api/menu/${body.id}`).expect(200, body);
  });
  it.each([
    ["a negative price", { name: "Vada", price: -80 }],
    ["a price as text", { name: "Vada", price: "80" }],
    ["a field that nobody knows", { name: "Vada", price: 80, discount: 100 }],
  ])("refuses %s", async (_, body) => { await http().post("/api/menu").send(body).expect(400); });

  it("refuses text that is not JSON", async () => { await http().post("/api/menu").set("content-type", "application/json").send("{ price: ").expect(400); });
  it("answers 404 without the prefix", async () => { await http().get("/menu/1").expect(404); });
});
'''}, 'One function that dresses the app, for main.ts and for the tests', show=['src/configure.ts', 'src/main.ts', 'src/menu.e2e.spec.ts'])
PGSQL = r'''
create table stock (dish text primary key, portions integer not null check (portions >= 0));
create table orders (id integer generated always as identity primary key, guest text not null,
  dish text not null references stock deferrable initially deferred, count integer not null);
'''
PGSETUP = r'''
import { readFileSync } from "node:fs";
import pg from "pg";

// Runs once, before all test files: one database with all tables and no rows.
export default async function setup() {
  const admin = new pg.Client(process.env.DATABASE_URL);
  await admin.connect();
  await admin.query("drop database if exists menu_template with (force)");
  await admin.query("create database menu_template");
  const url = new URL(process.env.DATABASE_URL!); url.pathname = "/menu_template";
  const template = new pg.Client(url.href);
  await template.connect();
  await template.query(readFileSync("schema.sql", "utf8"));              // here a real project runs its migrations
  await template.end();
  return async () => {                                                     // and this runs once, after all files
    const { rows } = await admin.query(String.raw`select datname from pg_database where datname like 'menu\_%'`);
    for (const { datname } of rows) await admin.query(`drop database ${datname} with (force)`);
    await admin.end();
  };
}
'''
PGDB = r'''
import { Pool, Client } from "pg";
import { afterAll, beforeEach } from "vitest";

const name = `menu_test_${process.env.VITEST_POOL_ID}`;                   // every worker has a number, so no file meets another
const admin = new Client(process.env.DATABASE_URL);
await admin.connect();
await admin.query(`drop database if exists ${name} with (force)`);
await admin.query(`create database ${name} template menu_template`);      // copies files and runs no SQL
const url = new URL(process.env.DATABASE_URL!); url.pathname = `/${name}`;
export const db = new Pool({ connectionString: url.href, max: 10 });

beforeEach(async () => { await db.query("truncate orders, stock restart identity"); });
afterAll(async () => { await db.end(); await admin.end(); });
'''
PGREPO = r'''
import { ConflictException, NotFoundException } from "@nestjs/common";
import type { Pool, PoolClient } from "pg";

export class OrdersRepository {
  constructor(private readonly db: Pool) {}

  async place(guest: string, dish: string, count: number): Promise<{ id: number }> {
    return this.inTransaction(async tx => {
      const { rows } = await tx.query("insert into orders (guest, dish, count) values ($1, $2, $3) returning id", [guest, dish, count]);
      await tx.query("update stock set portions = portions - $2 where dish = $1", [dish, count]);
      return rows[0];
    });
  }
  private async inTransaction<T>(work: (tx: PoolClient) => Promise<T>): Promise<T> {
    const tx = await this.db.connect();
    try {
      await tx.query("begin");
      const result = await work(tx);
      await tx.query("commit");
      return result;
    } catch (e) {
      await tx.query("rollback");
      const code = (e as { code?: string }).code;
      if (code === "23514") throw new ConflictException(`Not enough ${dish(e)} left`);
      if (code === "23503") throw new NotFoundException("There is no such dish");
      throw e;
    } finally { tx.release(); }
  }
}
const dish = (e: unknown) => /\((\w+), /.exec((e as { detail?: string }).detail ?? "")?.[1] ?? "of it";
'''
PGSPEC = r'''
import { beforeEach, describe, expect, it } from "vitest";
import { db } from "./test.db.js";
import { OrdersRepository } from "./orders.repository.js";

describe("orders in PostgreSQL", () => {
  const orders = new OrdersRepository(db);
  const portions = async () => (await db.query("select portions from stock where dish = 'Vada'")).rows[0].portions;
  const count = async () => (await db.query("select count(*)::int as n from orders")).rows[0].n;
  beforeEach(async () => { await db.query("insert into stock values ('Vada', 5)"); });

  it("writes the order and takes the portions", async () => {
    expect(await orders.place("Ravi", "Vada", 2)).toEqual({ id: 1 });
    expect([await portions(), await count()]).toEqual([3, 1]);
  });
  it("undoes the order when the portions are not enough", async () => {
    await expect(orders.place("Ravi", "Vada", 9)).rejects.toMatchObject({ status: 409, message: "Not enough Vada left" });
    expect([await portions(), await count()]).toEqual([5, 0]);
  });
  it("refuses a dish that does not exist", async () => {
    await expect(orders.place("Ravi", "Pizza", 1)).rejects.toMatchObject({ status: 404 });
  });
  it("sells five portions to ten guests who come at once", async () => {
    const results = await Promise.allSettled(Array.from({ length: 10 }, (_, i) => orders.place(`guest ${i}`, "Vada", 1)));
    expect(results.filter(r => r.status === "fulfilled")).toHaveLength(5);
    expect([await portions(), await count()]).toEqual([0, 5]);
  });
});
'''
PGCONF = r'''
import { defineConfig } from "vitest/config";

export default defineConfig({ test: { include: ["src/**/*.spec.ts"], globalSetup: ["./src/global.setup.ts"] } });
'''
CODES['pg'] = vt({'schema.sql': PGSQL, 'src/global.setup.ts': PGSETUP, 'src/test.db.ts': PGDB, 'src/orders.repository.ts': PGREPO, 'src/orders.repository.spec.ts': PGSPEC,
    'src/stock.spec.ts': r'''
import { expect, it } from "vitest";
import { db } from "./test.db.js";

it("a second file starts with empty tables too", async () => {
  expect((await db.query("select * from stock")).rows).toEqual([]);
});
it("no dish can have less than zero portions", async () => {
  await expect(db.query("insert into stock values ('Idli', -1)")).rejects.toMatchObject({ code: "23514" });
});
'''}, 'Every file with its own real database', db=True, conf=PGCONF, show=['schema.sql', 'vitest.config.mjs', 'src/global.setup.ts', 'src/test.db.ts', 'src/orders.repository.ts', 'src/orders.repository.spec.ts'], keep=r'✓|×|Tests |Test Files')
CODES['rollback'] = vt({'schema.sql': PGSQL, 'src/rollback.spec.ts': r'''
import { readFileSync } from "node:fs";
import pg from "pg";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

const db = new pg.Client(process.env.DATABASE_URL);
beforeAll(async () => { await db.connect(); await db.query(readFileSync("schema.sql", "utf8")); });
afterAll(() => db.end());
const orderPizza = () => db.query("insert into orders (guest, dish, count) values ('Ravi', 'Pizza', 1)");     // not in stock

describe("the same mistake, tested in two ways", () => {
  it("inside a transaction that is rolled back", async () => {
    await db.query("begin");
    try { await expect(orderPizza()).rejects.toMatchObject({ code: "23503" }); }
    finally { await db.query("rollback"); }                              // the test cleans up like this
  });
  it("with a real commit", async () => {
    await expect(orderPizza()).rejects.toMatchObject({ code: "23503" });
  });
});
'''}, 'A rule that is checked at the commit', db=True, expect='fail', keep=r'✓|×|→|Tests ')

GUARDM = r'''
import { CanActivate, Controller, ExecutionContext, Get, Injectable, Module, UnauthorizedException } from "@nestjs/common";
import { APP_GUARD } from "@nestjs/core";
import { JwtModule, JwtService } from "@nestjs/jwt";

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(private readonly jwt: JwtService) {}
  async canActivate(context: ExecutionContext) {
    const req = context.switchToHttp().getRequest(), [scheme, token] = (req.headers.authorization ?? "").split(" ");
    try { req.user = await this.jwt.verifyAsync(scheme === "Bearer" ? token : ""); return true; }
    catch { throw new UnauthorizedException(); }
  }
}
@Controller() class MeController { @Get("me") me() { return { ok: true }; } }

const jwt = JwtModule.register({ secret: "only-for-tests-0123456789abcdef-0123", signOptions: { expiresIn: "10m" } });

@Module({ imports: [jwt], controllers: [MeController], providers: [{ provide: APP_GUARD, useClass: AuthGuard }] })
export class ClosedModule {}                                             // nobody outside can reach this guard

@Module({ imports: [jwt], controllers: [MeController], providers: [AuthGuard, { provide: APP_GUARD, useExisting: AuthGuard }] })
export class AppModule {}                                                // the guard is a provider with a name
'''
CODES['guard'] = vt({'src/app.module.ts': GUARDM, 'src/guard.e2e.spec.ts': r'''
import type { INestApplication, Type } from "@nestjs/common";
import { JwtService } from "@nestjs/jwt";
import { Test } from "@nestjs/testing";
import request from "supertest";
import { afterEach, expect, it, vi } from "vitest";
import { AppModule, AuthGuard, ClosedModule } from "./app.module.js";

let app: INestApplication;
afterEach(async () => { vi.useRealTimers(); await app.close(); });

async function start(module: Type, open: boolean) {
  const builder = Test.createTestingModule({ imports: [module] });
  if (open) builder.overrideProvider(AuthGuard).useValue({ canActivate: () => true });
  app = (await builder.compile()).createNestApplication();
  await app.init();
}
const status = async (token?: string) => {
  const req = request(app.getHttpServer()).get("/me");
  return (await (token ? req.set("authorization", `Bearer ${token}`) : req)).status;
};

it("useClass: the replacement is ignored, and nobody says so", async () => {
  await start(ClosedModule, true);
  expect(await status()).toBe(401);
});
it("useExisting: the replacement counts", async () => {
  await start(AppModule, true);
  expect(await status()).toBe(200);
});
it("the real guard, and a token on a clock that we turn", async () => {
  await start(AppModule, false);
  vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-24T20:00:00Z") });      // only the date, timers go on
  const token = await app.get(JwtService).signAsync({ sub: "7" });
  expect(await status(token)).toBe(200);
  vi.setSystemTime(new Date("2026-12-24T20:09:59Z"));
  expect(await status(token)).toBe(200);
  vi.setSystemTime(new Date("2026-12-24T20:10:00Z"));
  expect(await status(token)).toBe(401);
  expect(await status()).toBe(401);
});
'''}, 'A guard that cannot be exchanged, one that can, and ten minutes in no time')

RACE = r'''
import { Pool } from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";

const db = new Pool({ connectionString: process.env.DATABASE_URL, max: 10 });
beforeAll(async () => {
  await db.query("create table stock (dish text primary key, portions integer not null)");
  await Promise.all(Array.from({ length: 10 }, () => db.query("select pg_sleep(0.05)")));       // open all ten connections
});
beforeEach(() => db.query("insert into stock values ('Vada', 5) on conflict (dish) do update set portions = 5"));
afterAll(() => db.end());

async function readThenWrite() {
  const { rows: [{ portions }] } = await db.query("select portions from stock where dish = 'Vada'");
  if (portions < 1) return false;
  await db.query("update stock set portions = $1 where dish = 'Vada'", [portions - 1]);
  return true;
}
const oneStatement = async () =>
  (await db.query("update stock set portions = portions - 1 where dish = 'Vada' and portions > 0")).rowCount === 1;

describe.each([["read, then write", readThenWrite], ["one statement", oneStatement]])("%s", (_, sell) => {
  it("sells one portion", async () => expect(await sell()).toBe(true));
  it("sells nothing when all are gone", async () => {
    for (let i = 0; i < 5; i++) await sell();
    expect(await sell()).toBe(false);
  });
  it("sells five of five to ten guests at once", async () => {
    const sold = await Promise.all(Array.from({ length: 10 }, sell));
    expect(sold.filter(Boolean)).toHaveLength(5);
  });
});
'''
CODES['race'] = vt({'src/stock.race.spec.ts': RACE}, 'Ten guests and five portions, two ways to sell', db=True, expect='fail', keep=r'✓|×|Tests |→')
SHUF = r'''
import { expect, it } from "vitest";

const basket: string[] = [];                                             // shared by all tests of this file

it("starts empty", () => expect(basket).toEqual([]));
it("takes an idli", () => { basket.push("Idli"); expect(basket).toHaveLength(1); });
it("takes a vada", () => { basket.push("Vada"); expect(basket).toEqual(["Idli", "Vada"]); });
it("can be emptied", () => { basket.length = 0; expect(basket).toEqual([]); });
'''
CODES['shuffle'] = vt({'src/basket.spec.ts': SHUF}, 'Green in one order, red in another', expect='fail', keep=r'✓|×|Tests |→|---')
CODES['shuffle']['pre'] = 'vitest run --reporter=verbose && echo "--- shuffled" && vitest run --reporter=verbose --sequence.shuffle.tests --sequence.seed=7'
CODES['shuffle']['shown_cmd'] = '$ npx vitest run --reporter=verbose\n$ npx vitest run --reporter=verbose --sequence.shuffle.tests --sequence.seed=7'

# assignments
CODES['budget'] = vt({'src/orders.list.ts': r'''
import type { Pool } from "pg";

export async function listOrders(db: Pick<Pool, "query">) {
  const { rows: orders } = await db.query("select id, guest from orders order by id");
  for (const order of orders) {
    order.items = (await db.query("select dish, count from items where order_id = $1 order by dish", [order.id])).rows;
  }
  return orders;
}
export async function listOrdersInTwo(db: Pick<Pool, "query">) {
  const { rows: orders } = await db.query("select id, guest from orders order by id");
  const { rows: items } = await db.query("select order_id, dish, count from items where order_id = any($1) order by dish", [orders.map(o => o.id)]);
  const byOrder = Map.groupBy(items, item => item.order_id);
  return orders.map(o => ({ ...o, items: (byOrder.get(o.id) ?? []).map(({ dish, count }) => ({ dish, count })) }));
}
''', 'src/orders.list.spec.ts': r'''
import { Pool } from "pg";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { listOrders, listOrdersInTwo } from "./orders.list.js";

const db = new Pool({ connectionString: process.env.DATABASE_URL });
beforeAll(async () => {
  await db.query(`create table orders (id integer primary key, guest text not null);
    create table items (order_id integer not null references orders, dish text not null, count integer not null)`);
});
afterAll(() => db.end());

async function fill(n: number) {
  await db.query("truncate orders, items");
  await db.query("insert into orders select n, 'guest ' || n from generate_series(1, $1::int) n", [n]);
  await db.query("insert into items select n, dish, 1 from generate_series(1, $1::int) n, unnest(array['Idli', 'Vada']) dish", [n]);
}
describe.each([["a loop", listOrders], ["two queries", listOrdersInTwo]])("%s", (_, list) => {
  it("needs the same number of queries for 2 and for 20 orders", async () => {
    const spy = vi.spyOn(db, "query"), used: number[] = [];
    for (const n of [2, 20]) {
      await fill(n);
      spy.mockClear();
      expect(await list(db)).toHaveLength(n);
      used.push(spy.mock.calls.length);
    }
    spy.mockRestore();
    expect(used[1]).toBe(used[0]);
  });
});
'''}, 'A test that counts queries', db=True, expect='fail', keep=r'✓|×|→|Tests ')

CODES['mutants'] = nest({'src/bill.ts': r'''
export function total(sum: number, member: boolean) {
  if (sum < 0) throw new RangeError("a bill cannot be negative");
  const off = sum >= 1000 ? 10 : member ? 5 : 0;
  return Math.floor(sum * (100 - off) / 100);
}
''', 'src/bill.spec.ts': r'''
import { expect, it } from "vitest";
import { total } from "./bill.js";

it("gives 10 percent off a large bill", () => expect(total(2000, false)).toBe(1800));
it("gives members 5 percent off", () => expect(total(200, true)).toBe(190));
it("gives nothing off to others", () => expect(total(200, false)).toBe(200));
''', 'mutants.mjs': r'''
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";

const file = "src/bill.ts", source = readFileSync(file, "utf8");
const mutants = [["sum >= 1000", "sum > 1000"], ["sum < 0", "sum < -1000"], ["10 : member", "15 : member"], ["? 5 : 0", "? 0 : 5"], ["Math.floor", "Math.ceil"]];
let alive = 0;
for (const [from, to] of mutants) {
  writeFileSync(file, source.replace(from, to));                         // break one thing
  const green = spawnSync("npx", ["vitest", "run"]).status === 0;
  if (green) alive++;
  console.log(`${from}  becomes  ${to}`.padEnd(42), green ? "STILL GREEN, no test noticed" : "caught");
}
writeFileSync(file, source);
console.log(`${mutants.length - alive} of ${mutants.length} caught`);
'''}, 'Break the code on purpose, five times', show=['src/bill.ts', 'src/bill.spec.ts', 'mutants.mjs'])
CODES['mutants']['pre'] = 'node mutants.mjs'
CODES['mutants']['shown_cmd'] = '$ node mutants.mjs'

CODES['slow'] = vt({'src/payments.ts': r'''
import { ServiceUnavailableException } from "@nestjs/common";

export async function chargeInTime<T>(charge: (signal: AbortSignal) => Promise<T>, ms: number): Promise<T> {
  const stop = new AbortController();
  let timer: NodeJS.Timeout | undefined;
  const late = new Promise<never>((_, reject) => {
    timer = setTimeout(() => { stop.abort(); reject(new ServiceUnavailableException("The bank is too slow")); }, ms);
  });
  try { return await Promise.race([charge(stop.signal), late]); }
  finally { clearTimeout(timer); }
}
''', 'src/payments.spec.ts': r'''
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { chargeInTime } from "./payments.js";

beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); });

it("gives up after 5 seconds and tells the bank", async () => {
  let signal: AbortSignal | undefined;
  const silentBank = (s: AbortSignal) => { signal = s; return new Promise<string>(() => {}); };      // never answers
  const result = chargeInTime(silentBank, 5000);
  const check = expect(result).rejects.toMatchObject({ status: 503 });    // listen first, then turn the clock
  await vi.advanceTimersByTimeAsync(4999);
  expect(signal!.aborted).toBe(false);
  await vi.advanceTimersByTimeAsync(1);
  await check;
  expect(signal!.aborted).toBe(true);
});
it("leaves no timer behind when the bank is quick", async () => {
  expect(await chargeInTime(async () => "R-1", 5000)).toBe("R-1");
  expect(vi.getTimerCount()).toBe(0);
});
'''}, 'Five seconds of waiting, tested in a moment')

CODES['setup'] = show(r'''
npm install --save-dev @nestjs/testing@12.7.6 vitest@5.1.2 supertest@7.3.2 @types/supertest@7.2.1

npx vitest                 # stays open and repeats the tests that belong to a changed file
npx vitest run             # runs all of them once, for the pipeline
npx vitest run menu        # only the files with menu in their name
npx vitest run -t refuses  # only the tests with refuses in their name

# the address of a PostgreSQL that holds nothing you need. macOS and Linux
export DATABASE_URL="postgres://postgres:secret@localhost:5432/postgres"
# the same in PowerShell on Windows
$env:DATABASE_URL = "postgres://postgres:secret@localhost:5432/postgres"
''', 'The packages and the commands', lang='bash', note='Commands to type on your own computer',
    result='The commands are the same on Windows, macOS and Linux. PostgreSQL was installed in the chapter on Express with Postgres.')
CODES['ci'] = show(r'''
# .github/workflows/test.yml
name: tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10                      # a test that hangs must not hang for six hours
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_PASSWORD: secret }
        ports: ["5432:5432"]
        options: --health-cmd pg_isready --health-interval 2s --health-retries 20
    env:
      DATABASE_URL: postgres://postgres:secret@localhost:5432/postgres
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 26, cache: npm }
      - run: npm ci
      - run: npx tsc -p . --noEmit
      - run: npx vitest run --sequence.shuffle.tests
''', 'The same tests on a machine that is not yours', lang='yaml', note='Shown, not run on this page',
    result='GitHub starts an empty machine with a real PostgreSQL 16 for every push. The tests run in a random order, and Vitest prints the seed, so that a red order can be repeated.')

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>You need the service from the last chapters and four packages that are only used during development. <b>Vitest</b> runs the tests, <code>@nestjs/testing</code> builds an app for them, and <b>supertest</b> sends requests to it. Vitest itself is explained in {{ch:js-unit-testing}}, with the words test, assertion and mock. New projects made with the tool of Nest 12 use it by default when they are written as ES modules.</p>
[[setup]]
<p>For the part on the database you need the PostgreSQL from {{ch:js-express-data}}. The tests create databases and delete them again, so give them a server that holds nothing you would miss.</p>
''', kw=['install Vitest', '@nestjs/testing', 'supertest', 'vitest run', 'watch mode', 'Windows', 'macOS', 'Linux', 'DATABASE_URL']),

    part('plain', '🥄', 'A spoon before the plate: testing one class', '''
<p>A cook tastes the soup with a spoon while it is still in the pot. It takes two seconds. If salt is missing, he knows which pot, and he knows it now. Later the plate goes through the hands of the waiter to table 4, and the guest says that something is wrong with the menu. Now nobody knows if it was the soup, the bread or the noise in the room. Both are ways to find a mistake. The spoon is a hundred times cheaper, and the guest is the only one who tells you about the whole evening.</p>
<p>A <b>unit test</b> is the spoon. It calls one class with values that you choose, and compares the result with what you expect. An <b>end to end test</b> is the guest. It sends a real request to the whole app. In between stand tests that join a few real parts, for example a repository and a real database. You need all three, many of the first kind and few of the last. The comparison stops at one point. A cook tastes and decides by feeling. A test has to know the right answer before it looks.</p>
<h3>What happens without them</h3>
<p>In the last chapters we tested by sending requests with a small client and reading the output. That works for a page like this one. Now imagine the restaurant with 60 routes. Someone changes the calculation of the bill, starts the server, logs in, orders two dishes, looks at the sum and is satisfied. That takes three minutes for one case. There are at least five cases for this rule alone, and he will not try them all on a Friday. He will also not try them again next month, when another person changes the same line.</p>
<h3>The cheapest test of all</h3>
<p>A provider in Nest is an ordinary class. You need no Nest and no server to test it. <code>new BillService()</code> is enough. The rule says that a guest gets 10 percent off from 1,000 rupees on. Read the code before you look at the output and see if you find the mistake.</p>
[[plain]]
<h3>Reading a red test</h3>
<p>The list shows five lines. Four have a tick and one has a cross. The name of each test is written as a sentence, so the line with the cross already says what is broken: a sum of 1000 should cost 900. Below it, Vitest shows both values. It expected 900 and received 1000. The guest with a bill of exactly 1,000 rupees gets no discount. The code says <code>sum &gt; 1000</code>, and the rule means at least 1,000. With <code>&gt;=</code> the test is green.</p>
<p>The test with 999 is right, and the one with 1001 is right too. Only the value on the line shows the mistake. This is so common that it has a name. Such values are called <b>boundary values</b>, and for each limit in a rule you test three of them, the last one before it, the limit itself, and the first one after it. <code>it.each</code> makes one test from each row of a small table, so three cases cost three lines.</p>
<div class="viz" data-viz="ndboundary"></div>
<p>The animation begins with a comfortable number, 1,200. The code is wrong and the test is green. Move the slider to 1,000 and it turns red. Between 900 and 1,200 there are 301 whole sums, and exactly one of them shows this mistake. Somebody who tests with round and pleasant numbers has a chance of one in three hundred. Somebody who tests at the line finds it at once.</p>
<h3>By hand</h3>
<p>Take the third row, 1001. Ten percent off leaves 900.9 rupees. The rule says that paise are dropped, so <code>Math.floor</code> gives 900. Now look at what would happen with <code>Math.round</code>. It would give 901, and the test with 1001 would be red. With 1,010 rupees, 909 comes out in both cases, and nobody would notice the difference. So this row does two jobs. It stands next to the limit, and it needs the rounding. Choose test values that would come out differently if the code were wrong. That is the whole art.</p>
<h3>What a unit test sees and what it does not</h3>
<p>These five tests ran in a few milliseconds, since nothing had to start. You can have thousands of them, and Vitest repeats the right ones each time you save a file. When one is red, the place of the mistake is a class with ten lines. This is the great strength.</p>
<p>The weakness follows from the same fact. The test does not know if anybody calls <code>total</code>, if the prices from the database are numbers or text, or if the route is protected. All single parts can be perfect while the whole does not work. In 1999, NASA lost the Mars Climate Orbiter. One ground program gave its results in pound-seconds, and the other expected newton-seconds, which differ by a factor of 4.45. The <a href="https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf" target="_blank" rel="noopener">report of the investigation</a> lists that a test of this program from one end to the other did not appear to have been done. Each side calculated correctly in its own unit.</p>
<h3>When to leave it out</h3>
<p>Do not write a unit test for a method that only passes a value on. A test that a controller calls the service with the same id says nothing that you could not see. It will break at every change and find nothing. Spend the time on code that decides something, with an <code>if</code>, a calculation, a limit or an order of steps.</p>
<p>It also helps to move such decisions out of the classes that talk to the outside. The rule of the discount needs no database, so it should not stand between two queries. Many people think that code is hard to test because they do not know the tools. Mostly the code is hard to test because it does three things at once.</p>
''', qa=True, qa_why='For each limit in a rule, test the value before it, the limit and the value after it. Mistakes at limits are frequent, and no other value finds them.',
        kw=['unit test', 'end to end test', 'test pyramid', 'boundary value', 'it.each', 'describe', 'expect', 'toBe', 'isolated test', 'Mars Climate Orbiter', 'red and green']),

    part('module', '🎭', 'The understudy: exchanging one part of the module', '''
<p>A theatre rehearses a fight on a staircase. The leading actor is expensive and could break his leg, so an understudy plays his part today. He has the same costume and stands on the same marks. All the others play as they will in the evening. The director wants to see if the others fall in the right direction, and for this question the understudy is good enough. If you want to know whether the leading actor knows his text, this rehearsal tells you nothing.</p>
<p>Our <code>OrdersService</code> needs two other parts. It asks the menu for the price, and it asks the bank for money. In a test you do not want to charge a real card. So the bank gets an understudy, an object with the same method <code>charge</code> that gives an answer you have chosen. The general word is <b>test double</b>. A <b>fake</b> is a small thing that really works, such as a menu in memory. A <b>mock</b> also writes down how it was called, so that you can ask it afterwards.</p>
<h3>Why the constructor makes this possible</h3>
<p>Think of a service that writes <code>new PaymentGateway()</code> in the middle of its method. There is no place where a test could put something else. In {{ch:nest-start}} you learned to ask for parts in the constructor and to let the container bring them. At that time it looked like a matter of order. Here is the profit. Whoever brings the parts can bring different ones.</p>
<p>You could write <code>new OrdersService(menu, payments)</code>, and for two parts I would do that. With <code>Test.createTestingModule</code> you go one step further. You take the real module, with all its providers and settings, and exchange only what is dangerous or slow. So the test also checks that the module fits together. A provider that somebody has forgotten makes the test red.</p>
[[module]]
<h3>Reading the test</h3>
<p><code>createTestingModule</code> imports the real <code>OrdersModule</code>. Then <code>overrideProvider(PaymentGateway).useValue(payments)</code> says that everybody who asks for the bank gets this object. <code>compile()</code> builds the container, and it is asynchronous, so there is an <code>await</code>. <code>app.get(OrdersService)</code> takes the finished service out. All this happens in <code>beforeEach</code>, so each test starts with a new service and an empty kitchen.</p>
<p>The first test looks at three things. The answer is right. The bank was asked exactly once, for Ravi and for 180 rupees, which is 60 times 3. And the kitchen has one slip. The second test lets the bank refuse. The guest gets 503, and the important line is the one after it. <code>orders.kitchen</code> is empty, so nobody cooks food that is not paid for. The third test orders a dish that does not exist and makes sure that no money was asked for.</p>
<p>Notice what these tests are about. They check the order of things that happen between the parts. If a colleague moves the line for the kitchen above the line for the bank, the first and the third test stay green. The second one turns red. This is the mistake that would cost the restaurant money, and it is nearly impossible to find by clicking, because your own card always works.</p>
<h3>The log is a result too</h3>
<p>The last line of the second test asks the log. <code>CapturingLogger</code> comes with <code>@nestjs/testing</code>. It collects what the service writes, instead of printing it. When a payment fails at night, this line in the log is all you have. So it is fair to test that it is there. Do not test the exact text of all lines, or you will change tests whenever you change a word.</p>
<h3>A line in tsconfig.json that you should not lose</h3>
<p>Nest finds out what a constructor needs by reading types that the compiler has written down. You know this from {{ch:nest-start}}. Vitest compiles your files by itself, and it reads <code>tsconfig.json</code> to know how. Here are the same three tests after somebody has tidied up that file and removed <code>emitDecoratorMetadata</code>.</p>
[[nometa]]
<p>The message does not mention the real reason. It says that <code>byId</code> was read from undefined. The container built the service without a complaint and passed nothing into the constructor. I had expected an error from Nest at this point, and there was none. If all injected parts are undefined in your tests and the app itself works, look at the compiler settings first. Many instructions, also those of Nest, tell you to add the plugin <code>unplugin-swc</code>, which writes the types as well. With the versions on this page the tests run without it.</p>
<h3>More that can be exchanged</h3>
<p>Besides <code>useValue</code> there are <code>useClass</code> and <code>useFactory</code>, with the same meaning as in a module. There is <code>overrideGuard</code>, <code>overridePipe</code>, <code>overrideInterceptor</code> and <code>overrideFilter</code> for things that stand at a route, and <code>overrideModule</code> for a whole box. And <code>useMocker</code> calls a function of yours for each part that is missing. That last one saves typing, and it hides that a class asks for nine things. Nine parts are a message about the class. I would read the message before I silence it.</p>
<h3>What it costs</h3>
<p>Building the module takes a few milliseconds more than a plain <code>new</code>. That is not the real price. The real price is that a test with understudies believes you. You wrote that the bank answers with a receipt, and so it does, in the test. If the real bank calls the field <code>receiptId</code>, all three tests stay green. The more parts you exchange, the more the test describes your idea of the world. So exchange as little as possible, the bank, the mail, the clock, and leave the rest real.</p>
<p>A widespread belief is that every class must be tested alone, with everything around it replaced. Then a harmless change inside, for example splitting a service in two, breaks thirty tests although nothing changed for the guest. Test what goes in and what comes out of a group of classes that belong together. Our three tests would survive such a split.</p>
''', qa=True, qa_why='Let every outside service fail once in a test. The success path is tried by everybody, and the place after a failed payment is where money is lost.',
        kw=['TestingModule', 'createTestingModule', 'overrideProvider', 'useValue', 'mock', 'fake', 'stub', 'test double', 'vi.fn', 'CapturingLogger', 'useMocker', 'overrideModule', 'emitDecoratorMetadata', 'unplugin-swc', 'dependency injection in tests']),

    part('contract', '🤝', 'A stand-in that tells the truth', '''
<p>A driving school has a simulator. You sit in a chair, turn a wheel and see a street on a screen. It is cheap, and nobody gets hurt. One day somebody notices that the car in the simulator stops within ten metres on wet leaves. The pupils have practised for weeks, and they have learned something that is wrong. A simulator is useful as long as someone takes it out on the road from time to time and compares it with a real car.</p>
<p>The simulator is our fake. For the tests of all the other classes, a menu in memory is wonderful. It needs no database and it is fast. But it was written by a person, on an afternoon, from memory. The real menu is a table in PostgreSQL with its own opinions about order, about upper case, about names that exist twice. The unpleasant thing is that a fake that is wrong does not turn anything red. It makes other tests green that should not be.</p>
<h3>One list of promises for both</h3>
<p>So we need a list of what we expect from a menu, no matter who keeps it. A new dish gets an id. The cheapest comes first. A dish that costs exactly the maximum belongs to the list. The same name twice is refused. Such a list is called a <b>contract</b>. We write it once as tests, and let it run against the fake and against the real thing. Where they differ, one of the two is wrong, and we find out before anybody has built on it.</p>
<p>In TypeScript the interface <code>MenuStore</code> says which methods there are and which types go in and out. That is the shape. The compiler checks it for both classes, and it is satisfied with both. It cannot know that a list should be sorted. The tests hold the part of the promise that types cannot express.</p>
[[contract]]
<h3>Two crosses, and what they mean</h3>
<p>Each promise appears twice in the output, once for the fake and once for PostgreSQL. All four are kept by the real one. The fake breaks two. It leaves out the dish that costs exactly 60, because its author wrote <code>&lt;</code> where the SQL says <code>&lt;=</code>. You met this kind of mistake two parts ago. And it takes <code>Idli</code> a second time without a word, since it has no rule against it. The table has <code>unique</code>, and the class turns the error of the database into a 409.</p>
<p>Think about the consequences of the second cross. Somebody writes a service that imports a list of dishes, and tests it with the fake. The list has a dish twice, the fake accepts it, and the test is green. In the evening the import runs against the real table and stops in the middle with a 409. The programmer says that he had a test. He is right. He tested against a world without rules.</p>
<h3>How the test is built</h3>
<p><code>describe.each</code> gets a table with two rows, a name and a function that makes a fresh store. For PostgreSQL the function empties the table first and lets the ids start again at 1. The four tests below do not know which store they have. This is important. As soon as a test contains the question whether this is the fake, it is no longer one contract.</p>
<p>Now repair the fake. Change <code>&lt;</code> to <code>&lt;=</code>, and add a line that throws the same <code>ConflictException</code> when the name is there already. Eight ticks are the result. From then on, each new promise goes into this file first. If the fake cannot keep it with a few lines, that is a hint to use the real store in the tests of this feature.</p>
<h3>Following the fake by hand</h3>
<p>Take the third promise. The store holds one dish, Idli for 60. We call <code>cheap(60)</code>. The fake asks if 60 is less than 60. It is not, so the list is empty and its length is 0. PostgreSQL asks if 60 is less than or equal to 60. It is, and the length is 1. A test with <code>cheap(500)</code>, as in the second promise, gives the same answer in both. Once more, only the value on the line tells them apart.</p>
<h3>Which stand-ins need this</h3>
<p>You will not write a contract for everything. An object with one method that always returns a receipt has no behaviour that could be wrong. A contract pays off when the stand-in has rules of its own, such as sorting, searching, counting or refusing. If you notice that your fake has grown to a hundred lines and now supports transactions, stop. You are writing a database. There is a real one which starts in a few seconds, and the next part but one uses it.</p>
<p>What about the bank. You cannot run your tests against the real bank fifty times a day. Most payment companies have a test system for this. Run the contract against it once a night, and not at every save. When it turns red, the bank has changed something, and you know it before your guests do.</p>
<h3>The price, and a wrong belief</h3>
<p>The contract costs one more file and a database for the half of it that needs one. In return, a hundred fast tests stand on something solid.</p>
<p>People often say that mocks make tests independent and therefore better. Independent of what is the question to ask. A test should be independent of the weather, of the network and of other tests. It should not be independent of the truth. If a mock can say something that the real part would never say, the test is about a service that does not exist.</p>
''', qa=True, qa_why='Ask of every fake in the project where it is compared with the real thing. If the answer is nowhere, its rules are a guess.',
        kw=['contract test', 'fake repository', 'describe.each', 'in-memory repository', 'interface', 'unique constraint', '23505', 'simulator', 'test double drift', 'provider test system']),

    part('http', '📞', 'Through the front door: tests over HTTP', '''
<p>A hotel wants to know if its service is good. The manager can ask the cook, the porter and the maid, and each one says that everything works. Or she can send a friend who books a room, arrives at night, and asks for a second pillow. The friend does not know how the hotel works inside. He meets the bell that does not ring and the sign that points to the wrong stairs. Nobody had these on a list, because they belong to nobody.</p>
<p>In a Nest app, a request passes middleware, guards, interceptors and pipes before it reaches the method, as you saw in {{ch:nest-pipeline}}. A unit test of the controller calls the method directly. All this furniture is skipped. The schema at <code>@Body</code> does nothing, the guard is not asked, and a wrong route name is not noticed. For these things you need the friend, a real request over HTTP.</p>
<h3>Supertest and an app without a port</h3>
<p><code>createNestApplication()</code> makes a complete app from the testing module, and <code>app.init()</code> starts everything except the listening. Then <code>request(app.getHttpServer())</code> hands the server to supertest. It opens it on a free port, sends the request, and gives you the answer. You never choose a number, so two test files cannot want the same port. The request is real. It travels through the network code of Node.js, and the JSON is really turned into text and back.</p>
<h3>The test that built another house</h3>
<p>Here is a small app with a schema, a <code>main.ts</code> and two tests. The app works. In <code>main.ts</code> the prefix <code>/api</code> is set and the pipe for schemas is registered. Both tests are red.</p>
[[bare]]
<p>The first test gets 404 for <code>/api/menu</code>. The second leaves the prefix out, and it gets 201 for a dish that costs minus 80 rupees. That should worry you. The reason is simple. The test imports <code>AppModule</code> and builds its own app. It never reads <code>main.ts</code>, and it cannot, because that file starts a server as soon as it is imported. So the tested app has no prefix and no pipe. It is a different house with the same address on the letter.</p>
<p>Imagine that the author had written only the happy test, without the prefix. It would have been green. For a year, everybody would have believed that the schema was tested. The mistake also exists in the other direction. The test is dressed with a pipe that <code>main.ts</code> does not have. Then the tests are green and the real door is open. In {{ch:nest-auth}} exactly this pipe was missing in a program, and there was no warning.</p>
<h3>Dress the app in one place</h3>
<p>The repair is a function. Everything that <code>main.ts</code> did to the app moves into <code>configure(app)</code>, and both sides call it. What is left in <code>main.ts</code> is one line that cannot be wrong in many ways. The other way is to register these things inside the module with <code>APP_PIPE</code> and its relatives. Then they come along with <code>AppModule</code> by themselves. I prefer the module for pipes, guards and filters, and the function for the rest, such as the prefix, CORS and headers.</p>
[[http]]
<p>All six are green now. The first one shows how much a single request can check. The name arrived with blanks around it and was stored without them, so the schema has really changed the value. The answer has the right header. And the second request finds the dish under its new id. The three rows of <code>it.each</code> send three kinds of nonsense, and each one gets 400. The last but one sends text that is no JSON at all. It never reaches your code, since the parser of the platform refuses it, and even so it is good to know that the answer is 400 and not 500.</p>
<h3>How many of these you need</h3>
<p>Calculate it for one route with a body of four fields. If each field can be wrong in three ways, you could write twelve requests. You do not need them. The schema is a plain object, and you can test its rules without HTTP, a hundred in a few milliseconds. Over HTTP you need one good request and one bad one, to prove that the schema is connected at all. The same holds for guards. Test the logic of the rights once in a unit test, and over HTTP only that this door has a lock.</p>
<p>As a rule of thumb, each route gets one test for success and one for each different way in which it can say no. That is mostly three or four. With 60 routes you have about 200 tests, and at ten milliseconds each they need two seconds.</p>
<h3>What it costs</h3>
<p>Starting the app is the slow part, because every module is built and every connection is opened. Do it once for a file in <code>beforeAll</code>, and not before each test. Always close the app in <code>afterAll</code>. A pool of connections that stays open keeps the process alive, and then your pipeline waits until somebody stops it. A test that hangs at the end has nearly always forgotten <code>app.close()</code>.</p>
<p>When such a test is red, it tells you less than a unit test. A 500 can come from ten places. During the tests, let Nest print its errors, as it does by default, and look there first. A useful habit is to write a small unit test for the reason when you have found it. Next time you hear about it earlier.</p>
<p>The wrong belief is that end to end tests are the only honest ones, so one should write only those. They are honest and slow, and they are bad at details. No one tries 301 different bills over HTTP. The friend in the hotel is a good idea for the bell and the stairs. For the salt in the soup, take the spoon.</p>
''', qa=True, qa_why='Check that the tests use the same function as main.ts to set up the app. If a test registers pipes or guards on its own, it tests something that nobody will ever run.',
        kw=['supertest', 'e2e test', 'createNestApplication', 'app.init', 'getHttpServer', 'global prefix', 'configure app', 'main.ts', 'app.close', 'StandardSchemaValidationPipe', 'APP_PIPE', 'integration test']),

    part('database', '🐘', 'A real PostgreSQL for the repositories', '''
<p>A swimming teacher can explain the strokes on dry land. The pupils lie on a bench and move their arms, and it looks right. Then they get into the water, and it turns out that water carries, pushes and gets into the nose. Nobody would say that somebody can swim because he was good on the bench.</p>
<p>In {{ch:nest-data}} you saw a transaction that used the wrong connection, a price that went back in time, and a rule that a migration had lost. No mock would have found these. They happen in the water. That chapter promised tests against a real Postgres, and here they are. In one respect it is better than swimming. When something goes wrong, you throw the pool away and get a new one in a moment.</p>
<h3>The problem is the second test</h3>
<p>One test against a database is easy. The second one meets what the first has left behind. Suppose the first adds Idli and the second expects an empty menu. Alone, each is green. Together, the second is red. And if you run everything twice, the first is red too, since Idli is there already and the name has to be unique. A test needs a known beginning, and a database is made to remember.</p>
<p>So we have to clean. The obvious way is to empty all tables before each test. This works well while one test runs at a time. But Vitest runs several files at once, in separate workers, because that is faster. Now file B empties the table while file A is counting. The result is a red test that is green when you look at it again.</p>
<div class="viz" data-viz="ndclean"></div>
<p>Go through the four ways, first with one file after the other and then with both at once. Emptying the tables fails only in the second case. Doing nothing fails in both. The last way, a database for each worker, is the only one that is clean in both and has no blind spot. It sounds expensive. PostgreSQL has a trick that makes it cheap.</p>
<h3>A template for new databases</h3>
<p>Each new database in PostgreSQL is a copy of another one, the <b>template</b>. Normally it is an empty one called <code>template1</code>. You may name your own. We build one database with all tables, once, before all tests. In a real project this is where the migrations run. After that, <code>create database ... template menu_template</code> copies the finished files. It does not matter if you have three migrations or three hundred.</p>
[[pg]]
<h3>How the pieces play together</h3>
<p><code>global.setup.ts</code> runs once. It makes the template, and the function that it returns runs after all files and deletes everything. <code>test.db.ts</code> is imported by every test file that needs a database. Vitest gives each worker a number in <code>VITEST_POOL_ID</code>, so one file gets <code>menu_test_1</code> and the other <code>menu_test_2</code>. Before each test the tables are emptied, within its own database. The word <code>restart identity</code> lets the ids start at 1 again, and that is why the first test may expect <code>{ id: 1 }</code>.</p>
<p>The six tests are about things that only a database can answer. The second one orders nine portions of five. The code writes the order first and takes the portions afterwards. The rule <code>portions &gt;= 0</code> refuses, and the test checks not only the 409 but also the tables. Five portions and no order. So the rollback has really happened. If somebody uses the pool instead of <code>tx</code> for the first statement, this test turns red.</p>
<p>The fourth test is my favourite. Ten guests order at the same moment, and there are five portions. Exactly five succeed, and the stock is 0 and not minus 5. We come back to this kind of test at the end of the chapter.</p>
<h3>The tempting way: roll everything back</h3>
<p>There is a well known trick. Open a transaction before the test and roll it back afterwards. Nothing is ever stored, no cleaning is needed, and it is very fast. Many frameworks offer it, and for simple reads it is fine. But look at the table for orders. The link to the stock is <code>deferrable initially deferred</code>. This means that PostgreSQL checks it at the commit, and not at the insert.</p>
[[rollback]]
<p>Ravi orders a pizza, and there is no pizza. With a real commit, the order is refused, as it should be. Inside the transaction that will be rolled back, the insert succeeds and the test is red, because it waited for an error that never comes. This time we are lucky, and the test complains. Turn it around. A test that says that this order works would be green, and in the real service it fails for every guest. A test that never commits knows nothing about commits. It also cannot show you two connections that meet, since everything happens on one.</p>
<h3>Under the surface</h3>
<p>How long does the copy take. PostgreSQL copies the files of the template or writes them through its log, a few megabytes. On the machine that built this page, both files together, with setup, databases and all six tests, needed well under a second. While somebody is connected to the template, PostgreSQL refuses to copy it. That is why the setup closes its connection before the tests begin.</p>
<p>If no PostgreSQL is installed, for example at a colleague's or in the pipeline, there is <b>Testcontainers</b>. It is a library that starts a real PostgreSQL in Docker from within the test and stops it at the end. The tests stay the same, only the address comes from the container. In a pipeline you can also let the platform start it, as you will see in the last part.</p>
<h3>What it costs, and what people believe</h3>
<p>These tests need a running server, and they are perhaps ten times slower than a plain unit test. So test here what the database does, the rules, the transactions, the order of a list and the queries themselves. The discount does not belong here.</p>
<p>Some teams use SQLite in memory for tests and PostgreSQL in production, since it starts faster. It is a simulator that nobody compares with the road. It has other types, other locks and another idea of what happens when two people write. You then have to write SQL that runs in both, and you give up the best parts of PostgreSQL in order to have weaker tests. A real one is a minute of setup, once.</p>
''', qa=True, qa_why='Order more than there is and then look into the tables, not only at the status. A 409 with a stored order is the kind of mistake that is found by the accountant in March.',
        kw=['integration test', 'PostgreSQL template database', 'globalSetup', 'VITEST_POOL_ID', 'truncate', 'restart identity', 'transaction rollback test', 'deferrable initially deferred', 'Testcontainers', 'SQLite', 'parallel tests', 'repository test']),

    part('guards', '⏰', 'The guard and the clock', '''
<p>A bank wants to test the lock of its vault. It opens only at eight in the morning. Nobody would stand there all night with a cup of coffee. The technician has a panel where she can set the time of the lock, and so she sees within a minute what happens at 7:59, at 8:00 and at 8:01. For another test, of the shelves behind the door, she wants the door simply open. She has a key for this too. Both helpers are useful, and both must not exist on an ordinary evening.</p>
<p>In our service the lock is the guard from {{ch:nest-auth}}, and the clock is in the token, which lives ten minutes. For tests of a route you often want to be past the guard. For tests of the guard you want to turn the clock. Unlike the lock in the bank, a program has more than one clock, and we have to choose which one we turn.</p>
<h3>A replacement that nobody uses</h3>
<p>The way to open the door seems clear after the second part. <code>overrideProvider(AuthGuard)</code> with an object that always says yes. The next program has two versions of the module that differ in one word, and three tests.</p>
[[guard]]
<p>Look at the first test. It expects 401 <i>although</i> the guard was replaced. It is green because the replacement had no effect. I wrote it like this so that you can see the trap in a test that runs. In your project you would expect 200, get 401, and start to search in your token.</p>
<h3>Names in the container</h3>
<p>To understand it, think of the container as a cupboard with labels. The usual registration says <code>{ provide: APP_GUARD, useClass: AuthGuard }</code>. Nest makes a guard and puts it on the shelf with the label <code>APP_GUARD</code>. There is no shelf with the label <code>AuthGuard</code>. The test says to replace what is on the shelf <code>AuthGuard</code>. There is none, so nothing is done, and Nest does not say a word.</p>
<div class="viz" data-viz="ndswap"></div>
<p>With <code>useExisting</code> there are two shelves. <code>AuthGuard</code> is a normal provider and stands on its own shelf. On the shelf <code>APP_GUARD</code> lies a note that says to look under <code>AuthGuard</code>. Now the test finds the name and can replace the guard. This is the way that the <a href="https://docs.nestjs.com/fundamentals/testing" target="_blank" rel="noopener">documentation of Nest</a> describes. It costs one word in the module and changes nothing in the running app. Write all global guards, pipes, interceptors and filters like this from the first day.</p>
<h3>Better than an open door</h3>
<p>Before you open the guard in all tests, think about a different way. You can also give the test a real token. The third test takes the <code>JwtService</code> out of the app and signs one. It is a single line, and then the real guard runs in every test. If somebody breaks it, fifty tests are red and not one. With the open door, all fifty stay green while the service lets everybody in.</p>
<p>So my advice is a small function <code>tokenFor("admin")</code> for the tests, and an open guard only where a real login would be hard, for example when an outside company checks the person. The guard needs a secret. Give the tests one of their own. A secret from production has no place in a file that everybody can read.</p>
<h3>Ten minutes in no time</h3>
<p>Now the clock. <code>vi.useFakeTimers</code> replaces the clock of JavaScript with one that stands still until you move it. The option <code>toFake: ["Date"]</code> is important. It replaces only the question what time it is. The timers, which wait for something, stay real. A request over HTTP uses timers inside Node.js. If you stop these too, the request may wait for ever, and the test ends with a timeout that looks mysterious.</p>
<p>The token is made at 20:00:00 and lives ten minutes. At 20:09:59 it is good. At 20:10:00 it is not. Here you see the line again, tested from both sides. Write the numbers down by hand. The token contains <code>iat</code>, the second when it was made, and <code>exp</code>, which is <code>iat + 600</code>. The check says no as soon as the current second is equal to or greater than <code>exp</code>. At 20:09:59 the difference is one second, so it is still allowed. A real test of this would need ten minutes. This one needs a few milliseconds, and because of that it will be run.</p>
<p>In <code>afterEach</code> the real clock is put back. If you forget this, the next test in the file lives on Christmas Eve 2026, and things fail that have nothing to do with it.</p>
<h3>A clock of your own</h3>
<p>There is a second way to handle time, and for rules of the business it is the cleaner one. If the kitchen closes at 22:00, the service should not call <code>new Date()</code> in the middle of a method. Give it a small provider <code>Clock</code> with one method <code>now()</code>. In a test you override it like the bank, with <code>{ now: () => new Date("2026-12-24T21:59:00Z") }</code>. The code then says openly that it depends on the time. Fake timers are for code that you did not write, such as the check of the token. The same thought helps with random numbers and with new ids.</p>
<p>Take care with time zones when you do this. The Z at the end means world time. In Bengaluru it is five and a half hours later. A test without the Z is read in the zone of the computer, so it can be green on your laptop and red in the pipeline, which mostly runs on world time.</p>
<h3>The price, and a wrong belief</h3>
<p>A clock that you turn is a stand-in like any other. It does not go on by itself, so code that measures how long something took gets zero. And it says nothing about the clock of the database. If a row has <code>default now()</code>, PostgreSQL asks its own clock, and that one shows today. A test that mixes both will surprise you. Decide who gives the time, the app or the database, and then stay with it.</p>
<p>Many people believe that waiting with <code>setTimeout</code> for two seconds is a simple and honest way to test time. It is slow, and it is not reliable. On a busy machine two seconds become two and a half. A test should wait for an event or turn the clock, and never hope that a certain time is enough.</p>
''', qa=True, qa_why='Test a limited token one second before its end and at its end. And keep at least one test per route that passes the real guard.',
        kw=['APP_GUARD', 'useExisting', 'overrideGuard', 'overrideProvider', 'fake timers', 'vi.useFakeTimers', 'setSystemTime', 'toFake', 'JWT expiry test', 'Clock provider', 'time zone', 'test token']),

    part('trust', '🎲', 'Tests that you can believe', '''
<p>In an office the fire alarm goes off every other week because someone makes toast. The first time all people stand in the yard. The fifth time a few stay at their desks. The tenth time nobody gets up. The alarm still works perfectly. What is broken is the belief in it, and this cannot be repaired by making it louder.</p>
<p>A test that is sometimes red and sometimes green, with the same code, is called <b>flaky</b>. Google wrote about this in 2016. About 1.5 percent of all its test runs gave a flaky result, and almost 16 percent of its tests had some flakiness. The sentence that I find most important in <a href="https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html" target="_blank" rel="noopener">this report</a> is another one. When a test changed from green to red, a flaky test was involved in about 84 percent of the cases. So most red lights were toast.</p>
<h3>Small chances add up</h3>
<p>Each single test looks harmless. It fails by chance in 2 of 1,000 runs. You have 300 of them, and all have to be green in the same run. The chance for this is 0.998 multiplied by itself 300 times, and that is about 0.55. So 45 of 100 runs are red although nothing is broken.</p>
<div class="viz" data-viz="ndflaky"></div>
<p>Play with the numbers. With 1 in 1,000 and 100 tests, about 10 of 100 runs are red. A second try brings the number near zero, and it looks like a good solution. The last step in the animation says what is wrong with it. A mistake that happens rarely in the service also looks like a flaky test. The second try hides both.</p>
<h3>Reason one: tests that lean on each other</h3>
<p>The most frequent reasons are few, and the first is shared state. The next file has four tests and one basket for all of them. Vitest runs the tests of a file from top to bottom, so everything is green. Then I let it run in a random order.</p>
[[shuffle]]
<p>Three of four are red. Nothing in the code has changed, only the order. <code>takes a vada</code> expected two things in the basket, and one of them was the work of another test. As long as nobody touches the file, this goes well. Then somebody deletes a test in the middle, or runs a single one with <code>-t</code>, and wonders. The repair is a new basket in <code>beforeEach</code>. The option <code>--sequence.shuffle.tests</code> belongs into the pipeline, so that such threads are found on the day when they are spun. Vitest prints the seed of the order, and with the same seed you get the same order again. I used 7.</p>
<h3>Reason two: not waiting, or waiting for the clock</h3>
<p>A missing <code>await</code> before <code>expect(...).rejects</code> lets the test end before the check is made. The test is green, whatever happens. The opposite is a fixed pause. A test that sleeps for 500 milliseconds and hopes that the mail has been sent by then fails on a slow day. Wait for the thing itself. <code>vi.waitFor</code> asks again and again until a check is true or a limit is reached. It is fast on good days and patient on bad ones.</p>
<p>I met the third reason while writing this page. The first version of the file <code>test.db.ts</code> deleted its database right after the pool was closed. In some runs, all six tests had a tick and Vitest ended with an error all the same. A few connections were not quite closed when the database was taken from under them. I moved the deleting to the very end, after all files. It took me five runs in a row to see it and five more to believe that it was gone. A test suite is a program as well, and it can have races.</p>
<h3>A race that you want to find</h3>
<p>Now the good use of chance. Some mistakes only appear when two requests meet, as you know from {{ch:js-express-data}}. An ordinary test sends one after the other and never sees them. So let ten come at once. Here are two ways to sell a portion. The first one reads the number, thinks, and writes. The second is one UPDATE with a condition.</p>
[[race]]
<p>The first two tests are green for both ways. One portion is sold, and after five sales nothing is left. Most projects would stop here. The third test sends ten guests at the same time. The version that reads first sells ten portions of five. All ten have read the number 5 before the first one wrote. The version with one statement sells exactly five.</p>
<p>Notice the preparation in <code>beforeAll</code>. The pool opens its ten connections first. Without this, opening them would take longer than the queries, the requests would come one after the other, and the race might not show. When you write such a test, first see it red with the bad code. A race test that has never been red proves nothing.</p>
<h3>The machine that is not yours</h3>
<p>Tests that run only when somebody remembers are a hobby. A <b>pipeline</b> runs them on a fresh machine for each push, and nobody can merge while it is red. This is called continuous integration. Here is a complete file for GitHub Actions.</p>
[[ci]]
<p>Read it from top to bottom. It starts a real PostgreSQL 16 beside the job and waits until it answers. It installs exactly the versions from the lock file with <code>npm ci</code>, checks the types, and runs the tests in a random order. The time limit of ten minutes is there for the forgotten <code>app.close()</code>.</p>
<h3>How much is enough</h3>
<p>Vitest can count which lines were run by the tests, the <b>coverage</b>. A line that no test has touched is surely not tested. A line that was touched is only touched. A test without any <code>expect</code> gives you coverage, too. So use the number to find forgotten corners, and do not make it a goal. If a team must reach 90 percent, it will get there with tests that check nothing.</p>
<p>A better question is whether a test would notice if you broke the code. You can simply try it, and the second assignment does so with a small script. For a start, write a test for each mistake that reaches your users, before you repair it. It is red, then you repair it, and it is green. After a year you have a collection of the mistakes that your service really makes.</p>
<p>The last wrong belief is that more tests always make a project safer. Tests cost time to read and to change. Ten that you trust are worth more than a hundred that you click away. Delete a test that has cried wolf three times and that nobody can repair, and write down what is no longer checked.</p>
''', qa=True, qa_why='Run the whole suite in random order, and send at least one group of simultaneous requests to each place where something can run out.',
        kw=['flaky test', 'shuffle', 'test order', 'race condition test', 'Promise.all', 'continuous integration', 'GitHub Actions', 'coverage', 'vi.waitFor', 'retry', 'mutation testing', 'Google flaky tests', 'npm ci', 'regression test']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Give the notes service its safety net. Plan three hours. You will find at least one mistake in it, and if you do not, look at the limits again.</p>
<div class="lab"><p><b>Lab: notes that can be changed without fear.</b></p>
<ol><li>Install the packages and write one test for a plain function of the service. Break the function and see the test turn red.</li>
<li>Test the service class with a fake repository. Let the repository fail once and check what the caller sees.</li>
<li>Move everything from <code>main.ts</code> into <code>configure(app)</code>. Send one good and one bad request with supertest.</li>
<li>Build the template database with your real migrations, and test the repository against it.</li>
<li>Run the tests of the fake against the repository as well, as one contract.</li>
<li>Register the guard with <code>useExisting</code>. Write <code>tokenFor(user)</code> and test that the second user cannot read the note of the first.</li>
<li>Run everything ten times with <code>--sequence.shuffle.tests</code>. Repair what is red even once.</li>
<li>Put it into a pipeline, and try to merge something broken.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>In {{ch:nest-data}} a list of 50 orders needed 51 queries, and no test noticed. Write a test that turns red as soon as the number of queries grows with the number of orders.
<details class="sol"><summary>Solution</summary>[[budget]]<p>The test asks for the list twice, once with 2 orders and once with 20, and counts the calls of <code>db.query</code> each time. The loop needed 3 and then 21, so the test is red. The version with two queries needs 2 in both cases. The test does not say which number is right. It says that the number must not depend on the data, and so it will survive when you add a third query one day. <code>vi.spyOn</code> puts a counter in front of the real method and still calls it, so the queries really run. A test with a fixed number, such as at most five, is also good, and it is easier to read for a colleague.</p></details></div>
<div><b class="lv">Medium</b>A function has three tests, and every line of it is run by them. Find out if the tests would notice a mistake, by making five mistakes on purpose.
<details class="sol"><summary>Solution</summary>[[mutants]]<p>The script changes one place, runs all tests, writes down the result and puts the file back. A changed program is called a <b>mutant</b>, and the tests should kill it. Here three of five survive. Nobody tested the bill of exactly 1,000, nobody tested the negative sum, and in all tests the result is a whole number, so the rounding was never needed. Three more tests are enough to catch all five. Every line was covered before, and still more than half of the mistakes went through. This is the difference between running a line and checking it. The tool Stryker does the same with hundreds of changes, and it is worth running for code that handles money.</p></details></div>
<div><b class="lv">Hard</b>The bank must answer within five seconds, or the guest gets a 503. Test the limit without waiting five seconds, and test that nothing is left behind.
<details class="sol"><summary>Solution</summary>[[slow]]<p>All timers are replaced here, since no real request is sent. The bank is a promise that never ends. After 4,999 milliseconds the signal is still quiet, and after one more it is set. Look at the order in the first test. <code>expect(...).rejects</code> is called before the clock is turned and awaited afterwards. If you turned the clock first, the promise would fail while nobody was listening, and Node.js would report an unhandled rejection. The second test asks how many timers are waiting after a quick answer. Without the <code>clearTimeout</code> it would be one, and in production each payment would keep a timer alive for five seconds. The <code>AbortSignal</code> tells the bank client to close its connection, which <code>Promise.race</code> alone does not do.</p></details></div>
</div>
''', qa=True, qa_why='Breaking the code on purpose is the quickest way to find out what a green suite is worth.',
        kw=['lab', 'query count test', 'vi.spyOn', 'N+1 test', 'mutation testing', 'Stryker', 'timeout test', 'AbortSignal', 'advanceTimersByTimeAsync', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>A plain class is tested with <code>new</code>, at the limits of its rules. For a group of classes, take the real module and exchange the bank, the mail and the clock. A stand-in with rules of its own has to pass the same contract as the real thing. Over HTTP you prove that everything is connected, with an app that is dressed by the same function as in <code>main.ts</code>. Repositories meet a real PostgreSQL, one database per worker, copied from a template. Guards are registered with <code>useExisting</code>, and time is turned and not waited for. And the whole suite runs in random order on a machine that is not yours.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>injected parts are undefined, only in tests</td><td><code>emitDecoratorMetadata</code> in tsconfig.json</td></tr>
<tr><td>a wrong body gets 201 in the test</td><td>the pipe is only registered in main.ts</td></tr>
<tr><td>a replaced guard still says 401</td><td><code>useClass</code> behind <code>APP_GUARD</code></td></tr>
<tr><td>red together, green alone</td><td>shared data, in memory or in a table</td></tr>
<tr><td>the test run does not end</td><td>a missing <code>app.close()</code> or <code>pool.end()</code></td></tr>
<tr><td>a request in a test waits for ever</td><td>fake timers that also stopped the timers of Node.js</td></tr>
<tr><td>green tests, and the insert fails for users</td><td>a fake without the rules of the table, or a test that never commits</td></tr></table></div>
<p>The restaurant can now be changed without fear. In the next chapter it learns not to let its guests wait. Mails, receipts and reports move behind the counter into a queue, and there it becomes important what happens when something is done twice.</p>
''', kw=['recap', 'summary', 'troubleshooting tests', 'NestJS testing checklist']),
]

INFO = {'title': 'From the spoon to the guest', 'panels': [
    panel([['e', '🥄'], ['t', '999, 1000, 1001', {'b': 1, 'size': 11}]], 'The spoon', 'One class, tested with new.', 'Mistakes sit on the limit.'),
    panel([['e', '🎭'], ['t', '.overrideProvider(Bank)', {'b': 1, 'size': 11}]], 'The understudy', 'The real module, one part exchanged.', 'Let the bank say no.'),
    panel([['e', '🐘'], ['t', 'template menu_template', {'b': 1, 'size': 11}]], 'The water', 'A real database for each worker.', 'Ten guests, five portions.'),
    panel([['e', '🎲'], ['t', '--sequence.shuffle.tests', {'b': 1, 'size': 11}]], 'The alarm', 'A red light must mean something.', 'Random order, every day.')],
    'remember': 'Test at the limits. Exchange as little as possible, and compare every stand-in with the real thing. Dress the app in one function, use a real PostgreSQL, turn the clock, and repair a test that cries wolf on the day you hear it.'}

REAL = [
    ['🛰️', 'Two units, one missing test', 'The <a href="https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf" target="_blank" rel="noopener">report on the Mars Climate Orbiter</a> names a file with values in pound-seconds where newton-seconds were expected. An end to end test of this software did not appear to have been done.'],
    ['🎲', 'Toast in the office', 'In 2016 Google wrote that <a href="https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html" target="_blank" rel="noopener">about 84 percent of the changes from green to red</a> involved a flaky test.'],
    ['📘', 'One word for global guards', 'The <a href="https://docs.nestjs.com/fundamentals/testing" target="_blank" rel="noopener">documentation of Nest</a> explains why a global guard has to be registered with useExisting before a test can replace it.'],
]

SAY = [
    say('top', 'Welcome', 'The restaurant can be changed every day. In this chapter it gets a safety net, so that nobody is afraid of it.',
        'Restaurant रोज़ बदल सकता है। इस chapter में उसे safety net मिलता है, ताकि कोई डरे नहीं।',
        'Restaurant ಅನ್ನು ಪ್ರತಿದಿನ ಬದಲಿಸಬಹುದು. ಈ chapter ನಲ್ಲಿ ಅದಕ್ಕೆ ರಕ್ಷಣಾ ಬಲೆ ಸಿಗುತ್ತದೆ, ಯಾರೂ ಹೆದರಬೇಕಿಲ್ಲ.',
        'Restaurant ପ୍ରତିଦିନ ବଦଳିପାରେ। ଏହି chapter ରେ ତାକୁ ସୁରକ୍ଷା ଜାଲ ମିଳେ, ଯାହାଫଳରେ କେହି ଡରିବେ ନାହିଁ।',
        'يمكن تغيير المطعم كل يوم. في هذا الفصل يحصل على شبكة أمان حتى لا يخاف أحد.',
        'Das Restaurant kann jeden Tag verändert werden. In diesem Kapitel bekommt es ein Sicherheitsnetz, damit niemand Angst davor hat.'),
    say('setup', 'Setup', 'You need Vitest, the testing package of Nest, supertest, and a PostgreSQL that holds nothing important.',
        'आपको Vitest, Nest का testing package, supertest और एक PostgreSQL चाहिए जिसमें कुछ ज़रूरी न हो।',
        'Vitest, Nest ನ testing package, supertest ಮತ್ತು ಮುಖ್ಯವಾದದ್ದು ಏನೂ ಇಲ್ಲದ PostgreSQL ಬೇಕು.',
        'Vitest, Nest ର testing package, supertest ଓ ଗୁରୁତ୍ୱପୂର୍ଣ୍ଣ କିଛି ନଥିବା PostgreSQL ଦରକାର।',
        'تحتاج إلى Vitest وحزمة الاختبار من Nest و supertest وقاعدة PostgreSQL لا تحوي شيئاً مهماً.',
        'Du brauchst Vitest, das Testpaket von Nest, supertest und ein PostgreSQL, in dem nichts Wichtiges liegt.'),
    say('plain', 'One class', 'Taste the soup with a spoon before the plate goes out. And test the value that stands exactly on the limit.',
        'Plate जाने से पहले soup चम्मच से चखें। और ठीक सीमा वाली value को test करें।',
        'Plate ಹೋಗುವ ಮೊದಲು ಚಮಚದಿಂದ soup ರುಚಿ ನೋಡಿ. ಮಿತಿಯ ಮೇಲೆ ನಿಖರವಾಗಿ ಇರುವ ಮೌಲ್ಯವನ್ನು ಪರೀಕ್ಷಿಸಿ.',
        'Plate ଯିବା ପୂର୍ବରୁ ଚାମଚରେ soup ଚାଖନ୍ତୁ। ଏବଂ ଠିକ ସୀମାରେ ଥିବା ମୂଲ୍ୟକୁ ପରୀକ୍ଷା କରନ୍ତୁ।',
        'تذوق الحساء بالملعقة قبل أن يخرج الطبق. واختبر القيمة الواقعة على الحد تماماً.',
        'Koste die Suppe mit dem Löffel, bevor der Teller hinausgeht. Und teste den Wert, der genau auf der Grenze liegt.'),
    say('module', 'The understudy', 'An understudy plays the bank in the rehearsal. Let him refuse the card once, and see that the kitchen cooks nothing.',
        'Rehearsal में bank की जगह एक stand-in खेलता है। उसे एक बार card मना करने दें और देखें कि kitchen कुछ न पकाए।',
        'Rehearsal ನಲ್ಲಿ bank ಬದಲು ಬದಲಿ ನಟ ಆಡುತ್ತಾನೆ. ಒಮ್ಮೆ card ನಿರಾಕರಿಸಲಿ, kitchen ಏನೂ ಬೇಯಿಸಬಾರದು.',
        'Rehearsal ରେ bank ବଦଳରେ ଜଣେ ବଦଳି ଖେଳେ। ଥରେ card ମନା କରୁ, ଏବଂ ଦେଖନ୍ତୁ kitchen କିଛି ରାନ୍ଧୁନାହିଁ।',
        'يمثل البديل دور البنك في التدريب. دعه يرفض البطاقة مرة، وتأكد أن المطبخ لا يطبخ شيئاً.',
        'Eine Zweitbesetzung spielt in der Probe die Bank. Lass sie die Karte einmal ablehnen und sieh nach, dass die Küche nichts kocht.'),
    say('contract', 'The contract', 'A simulator is useful only if someone compares it with a real car. Run the same tests against the fake and the real store.',
        'Simulator तभी काम का है जब कोई उसे असली car से मिलाए। Fake और असली store पर वही tests चलाएँ।',
        'ನಿಜವಾದ car ಜೊತೆ ಹೋಲಿಸಿದರೆ ಮಾತ್ರ simulator ಉಪಯುಕ್ತ. Fake ಮತ್ತು ನಿಜವಾದ store ಮೇಲೆ ಒಂದೇ tests ನಡೆಸಿ.',
        'ଅସଲି car ସହ ତୁଳନା କଲେ ହିଁ simulator କାମର। Fake ଓ ଅସଲି store ଉପରେ ସେହି tests ଚଳାନ୍ତୁ।',
        'المحاكي مفيد فقط إذا قارنه أحد بسيارة حقيقية. شغّل الاختبارات نفسها على البديل وعلى المخزن الحقيقي.',
        'Ein Simulator nützt nur, wenn ihn jemand mit einem echten Auto vergleicht. Lass dieselben Tests gegen die Attrappe und den echten Speicher laufen.'),
    say('http', 'The front door', 'Send a friend to the front door. Dress the app in one function, so that the tested house is the real one.',
        'एक दोस्त को सामने के दरवाज़े से भेजें। App को एक ही function में सजाएँ, ताकि जाँचा गया घर असली हो।',
        'ಗೆಳೆಯನನ್ನು ಮುಂಬಾಗಿಲಿಗೆ ಕಳುಹಿಸಿ. App ಅನ್ನು ಒಂದೇ function ನಲ್ಲಿ ಸಜ್ಜುಗೊಳಿಸಿ, ಪರೀಕ್ಷಿಸಿದ ಮನೆ ನಿಜವಾದದ್ದಾಗಿರಲಿ.',
        'ଜଣେ ସାଙ୍ଗକୁ ସାମ୍ନା ଦ୍ୱାରକୁ ପଠାନ୍ତୁ। App କୁ ଗୋଟିଏ function ରେ ସଜାନ୍ତୁ, ଯାହାଫଳରେ ପରୀକ୍ଷା ହୋଇଥିବା ଘର ଅସଲି ହେବ।',
        'أرسل صديقاً إلى الباب الأمامي. جهّز التطبيق في دالة واحدة حتى يكون البيت المختبر هو البيت الحقيقي.',
        'Schick einen Freund zur Vordertür. Kleide die App in einer Funktion ein, damit das geprüfte Haus das echte ist.'),
    say('database', 'The real database', 'You learn to swim in the water. Copy a ready database for each worker, and never trust a test that does not commit.',
        'तैरना पानी में ही सीखते हैं। हर worker के लिए तैयार database की copy बनाएँ, और बिना commit वाले test पर भरोसा न करें।',
        'ಈಜುವುದನ್ನು ನೀರಿನಲ್ಲಿ ಕಲಿಯುತ್ತೇವೆ. ಪ್ರತಿ worker ಗೆ ಸಿದ್ಧ database ನಕಲು ಮಾಡಿ, commit ಇಲ್ಲದ test ನಂಬಬೇಡಿ.',
        'ପହଁରିବା ପାଣିରେ ଶିଖାଯାଏ। ପ୍ରତି worker ପାଇଁ ପ୍ରସ୍ତୁତ database ର ନକଲ କରନ୍ତୁ, commit ନଥିବା test କୁ ବିଶ୍ୱାସ କରନ୍ତୁ ନାହିଁ।',
        'نتعلم السباحة في الماء. انسخ قاعدة بيانات جاهزة لكل عامل، ولا تثق باختبار لا ينفذ commit.',
        'Schwimmen lernt man im Wasser. Kopiere für jeden Worker eine fertige Datenbank und traue keinem Test, der nie einen Commit macht.'),
    say('guards', 'Guard and clock', 'Give the guard a name, so that a test can replace it. And turn the clock forward and do not wait for it.',
        'Guard को नाम दें ताकि test उसे बदल सके। और घड़ी आगे घुमाएँ, उसका इंतज़ार न करें।',
        'Guard ಗೆ ಹೆಸರು ಕೊಡಿ, test ಅದನ್ನು ಬದಲಿಸಬಹುದು. ಗಡಿಯಾರವನ್ನು ಮುಂದೆ ತಿರುಗಿಸಿ, ಕಾಯಬೇಡಿ.',
        'Guard କୁ ନାମ ଦିଅନ୍ତୁ, ଯାହାଫଳରେ test ତାକୁ ବଦଳାଇପାରିବ। ଘଣ୍ଟାକୁ ଆଗକୁ ଘୁରାନ୍ତୁ, ଅପେକ୍ଷା କରନ୍ତୁ ନାହିଁ।',
        'أعط الحارس اسماً حتى يستطيع الاختبار استبداله. وقدّم الساعة ولا تنتظرها.',
        'Gib dem Wächter einen Namen, damit ein Test ihn ersetzen kann. Und stell die Uhr vor, statt auf sie zu warten.'),
    say('trust', 'Trust', 'An alarm that rings for toast is ignored when it burns. Repair a test that fails by chance on the same day.',
        'जो alarm toast पर बजता है, उसे आग लगने पर कोई नहीं सुनता। संयोग से fail होने वाला test उसी दिन ठीक करें।',
        'Toast ಗೆ ಬಾರಿಸುವ alarm ಅನ್ನು ಬೆಂಕಿ ಬಿದ್ದಾಗ ಯಾರೂ ಕೇಳುವುದಿಲ್ಲ. ಆಕಸ್ಮಿಕವಾಗಿ ವಿಫಲವಾಗುವ test ಅದೇ ದಿನ ಸರಿಪಡಿಸಿ.',
        'Toast ପାଇଁ ବାଜୁଥିବା alarm କୁ ନିଆଁ ଲାଗିଲେ କେହି ଶୁଣନ୍ତି ନାହିଁ। ଅଚାନକ ବିଫଳ ହେଉଥିବା test କୁ ସେହି ଦିନ ସଜାଡ଼ନ୍ତୁ।',
        'الإنذار الذي يرن بسبب الخبز المحمص يُهمل عند الحريق. أصلح الاختبار الذي يفشل بالصدفة في اليوم نفسه.',
        'Ein Alarm, der bei Toast läutet, wird beim Brand überhört. Repariere einen Test, der zufällig scheitert, noch am selben Tag.'),
    say('lab', 'Lab', 'Give your notes service a safety net. Then break the code on purpose and count what the tests notice.',
        'अपनी notes service को safety net दें। फिर जानबूझकर code तोड़ें और गिनें कि tests क्या पकड़ते हैं।',
        'Notes service ಗೆ ರಕ್ಷಣಾ ಬಲೆ ಕೊಡಿ. ನಂತರ ಬೇಕೆಂದೇ code ಮುರಿದು tests ಏನು ಗಮನಿಸುತ್ತವೆ ಎಂದು ಎಣಿಸಿ.',
        'Notes service କୁ ସୁରକ୍ଷା ଜାଲ ଦିଅନ୍ତୁ। ତାପରେ ଜାଣିଶୁଣି code ଭାଙ୍ଗି ଗଣନ୍ତୁ tests କଣ ଧରନ୍ତି।',
        'أعط خدمة الملاحظات شبكة أمان. ثم اكسر الشيفرة عمداً وعدّ ما تلاحظه الاختبارات.',
        'Gib deinem Notizdienst ein Sicherheitsnetz. Mach dann den Code absichtlich kaputt und zähle, was die Tests bemerken.'),
    say('recap', 'Recap', 'The spoon, the understudy, the front door, the water and the clock. Each test answers a different question.',
        'चम्मच, stand-in, सामने का दरवाज़ा, पानी और घड़ी। हर test अलग सवाल का जवाब देता है।',
        'ಚಮಚ, ಬದಲಿ ನಟ, ಮುಂಬಾಗಿಲು, ನೀರು ಮತ್ತು ಗಡಿಯಾರ. ಪ್ರತಿ test ಬೇರೆ ಪ್ರಶ್ನೆಗೆ ಉತ್ತರಿಸುತ್ತದೆ.',
        'ଚାମଚ, ବଦଳି, ସାମ୍ନା ଦ୍ୱାର, ପାଣି ଓ ଘଣ୍ଟା। ପ୍ରତି test ଅଲଗା ପ୍ରଶ୍ନର ଉତ୍ତର ଦିଏ।',
        'الملعقة والبديل والباب الأمامي والماء والساعة. كل اختبار يجيب عن سؤال مختلف.',
        'Der Löffel, die Zweitbesetzung, die Vordertür, das Wasser und die Uhr. Jeder Test beantwortet eine andere Frage.'),
    say('practice', 'Practice', 'Write a small mock, a clock that you can turn, a list of boundary values and a fake that keeps its promises.',
        'एक छोटा mock, घुमाई जा सकने वाली घड़ी, boundary values की list और वादे निभाने वाला fake लिखें।',
        'ಚಿಕ್ಕ mock, ತಿರುಗಿಸಬಹುದಾದ ಗಡಿಯಾರ, boundary values ಪಟ್ಟಿ ಮತ್ತು ಮಾತು ಉಳಿಸುವ fake ಬರೆಯಿರಿ.',
        'ଛୋଟ mock, ଘୁରାଯାଇପାରୁଥିବା ଘଣ୍ଟା, boundary values ର ତାଲିକା ଓ କଥା ରଖୁଥିବା fake ଲେଖନ୍ତୁ।',
        'اكتب بديلاً صغيراً يسجل النداءات، وساعة يمكنك تدويرها، وقائمة قيم الحدود، وبديلاً يفي بوعوده.',
        'Schreibe einen kleinen Mock, eine Uhr zum Drehen, eine Liste von Grenzwerten und eine Attrappe, die ihre Versprechen hält.'),
]

QUIZ = spread([
    quiz('e', 'The rule says that delivery is free from 500 rupees on. Which three sums do you test first?', ['499, 500 and 501', '100, 500 and 1000', '1, 2 and 3', '500, 600 and 700'], 0, 'Where would a wrong sign show up?', 'A mistake between greater and greater or equal shows only at 500 itself, and the neighbours prove that the line is in the right place. Round numbers far away agree with both versions.'),
    quiz('e', 'Which test finds out that somebody forgot to register the validation pipe?', ['A request over HTTP with a wrong body', 'A unit test of the schema', 'A call of the controller method with a wrong object', 'A check of the types with tsc'], 0, 'Who runs the pipe?', 'The pipe works only when a request passes through the app. The schema can be perfect and still not be connected, and a direct call skips the pipe.'),
    quiz('e', 'What is a mock, compared with a simple fake?', ['It also remembers how it was called', 'It is faster', 'It uses a real database', 'It is made by Nest'], 0, 'What did we ask the bank object after the order?', 'With vi.fn the test could ask how often charge was called and with which values. A fake just works in a small way, such as a menu in memory.'),
    quiz('m', '<code>overrideProvider(AuthGuard)</code> has no effect, and requests still get 401. What is the likely reason?', ['The guard was registered with useClass behind APP_GUARD', 'The token has run out', 'compile() was not awaited', 'The guard is asynchronous'], 0, 'Under which name does the guard stand in the container?', 'With useClass, the only name is APP_GUARD, so AuthGuard is not found and nothing is replaced. An expired token does not matter to a guard that was replaced.'),
    quiz('m', 'The tests are green. In production, a new dish with an existing name gives an error that no test has shown. The tests use a menu in memory. What helps?', ['Run the same contract tests against the fake and the real repository', 'Write more tests with the fake', 'Use a faster fake', 'Catch all errors in the controller'], 0, 'What does the fake not know?', 'The fake has no unique rule, so more tests with it repeat the same mistake. The contract shows the difference on the first day.'),
    quiz('m', 'Each test runs in a transaction that is rolled back. Which mistake can it not find?', ['A rule that PostgreSQL checks only at the commit', 'A wrong column name', 'A missing WHERE', 'A wrong order of a list'], 0, 'What never happens in such a test?', 'A deferred rule is checked at the commit, and there is none. The other three show up as soon as the statement runs.'),
    quiz('m', 'Two test files are green alone. Together, one of them is sometimes red. What do you look for first?', ['Data that both of them use', 'A slow computer', 'A bug in Vitest', 'A missing type'], 0, 'What do two files share?', 'Most often it is a table or a file on the disk. One of them empties or fills it while the other one is counting. Give each worker its own database.'),
    quiz('m', 'Why does the test for the token use <code>toFake: ["Date"]</code>?', ['Real requests need the timers of Node.js', 'Dates are faster than timers', 'JWT does not use dates', 'Vitest can only replace dates'], 0, 'What would happen to a request if all timers stood still?', 'Only the question what time it is should get a different answer. If the timers stop as well, a request may never end.'),
    quiz('h', 'A test for a race is written, and it is green at the first run. What should you do before you trust it?', ['Run it against code that has the race, and see it red', 'Run it a hundred times', 'Add a second try', 'Make it slower'], 0, 'What would a test show that cannot find anything?', 'Perhaps the requests never met, for example because connections were still being opened. A test that has been red with the bad code has proved that it can see.'),
    quiz('h', 'Coverage says 100 percent, and a script that changes the code finds that 3 of 5 changes are not noticed. How is this possible?', ['The lines were run, but their results were not checked', 'The script is wrong', 'Coverage counts only files', 'The tests ran in the wrong order'], 0, 'What does coverage count?', 'It counts which lines were touched. Whether an expect would complain about a wrong result is a different question.'),
    quiz('h', '400 tests each fail by chance once in 1,000 runs. About how many of 100 runs are red without any mistake?', ['33', '4', '0', '100'], 0, 'Multiply 0.999 by itself 400 times.', '0.999 to the power of 400 is about 0.67, so 33 of 100 runs are red. Adding up 400 times 0.1 percent gives 40, which is near, but it counts runs with two false alarms twice.'),
    quiz('x', 'All injected parts are <code>undefined</code> in the tests, and the app itself works. What is different in the tests?', ['The files are compiled without emitDecoratorMetadata', 'compile() is slower', 'The decorators are ignored by Node.js', 'The providers have the wrong scope'], 0, 'Who compiles the files in a test, and with which settings?', 'The app was compiled with tsc, and the test by Vitest. If its settings do not write the constructor types, Nest does not know what to bring, and in our run it did not complain.'),
])

CALC = [
    calc('e', 'A route has 4 fields, and each can be wrong in 3 ways. How many different single mistakes are there?', '12', 'Fields times ways.', ['<span class="eq">4 × 3 = 12</span>', 'Test them with the schema alone. Over HTTP one of them is enough.']),
    calc('e', 'The suite has 250 tests over HTTP, each takes 12 ms. How many seconds do they need one after the other?', '3', 'First in milliseconds.', ['<span class="eq">250 × 12 = 3000</span> ms, that is 3 seconds']),
    calc('m', 'Migrating an empty database takes 4 seconds, copying the template 0.1 seconds. 30 test files each need a database. How many seconds do you save when only the template is migrated?', '113', 'Compare 30 migrations with one migration and 30 copies.', ['<span class="eq">30 × 4 = 120</span>', '<span class="eq">4 + 30 × 0.1 = 7</span>', '<span class="eq">120 − 7 = 113</span>']),
    calc('m', 'A test fails by chance in 1 of 50 runs. It may try again once. In how many of 10,000 runs is it still red by chance?', '4', 'It has to fail twice in a row.', ['<span class="eq">1/50 × 1/50 = 1/2500</span>', '<span class="eq">10000 / 2500 = 4</span>']),
    calc('h', 'All 3 tests of a set are each green in 90 percent of the runs, independently. In how many of 1,000 runs are all three green?', '729', 'Multiply the chances.', ['<span class="eq">0.9 × 0.9 × 0.9 = 0.729</span>', 'That is 729 of 1,000. More than a quarter of the runs is red.']),
    calc('h', 'A token is made at 11:55:30 and lives 10 minutes. The check refuses from the second <code>exp</code> on. What is the last second at which it is good? Write it as HHMMSS.', '120529', 'Find the end, then go one second back.', ['The end is 12:05:30.', 'One second before it is 12:05:29.']),
]

EX = [
    ex('limits', 'e', 'Values on the line', '<p>Write <code>limits(low, high)</code> for a rule that allows whole numbers from <code>low</code> to <code>high</code>, both included. Return the six values to test, the one before, the limit and the one after, for each end, sorted, without doubles.</p>',
       'function limits(low, high) {\n  \n}\n',
       [('limits(1, 50)', [0, 1, 2, 49, 50, 51]), ('limits(1, 2)', [0, 1, 2, 3]), ('limits(5, 5)', [4, 5, 6])],
       'function limits(low, high) {\n  const all = [low - 1, low, low + 1, high - 1, high, high + 1];\n  return [...new Set(all)].sort((a, b) => a - b);\n}',
       hint='Put all six into a Set.', why='A mistake at a limit shows only here. sort without a function would put 10 before 9.'),
    ex('spy', 'm', 'A mock in ten lines', '<p>Write <code>makeSpy(answer)</code>. It returns a function that always gives back <code>answer</code> and keeps every call as a list of its arguments in the property <code>calls</code>. If <code>answer</code> is an <code>Error</code>, it is thrown, and the call is kept all the same.</p>',
       'function makeSpy(answer) {\n  \n}\n',
       [('(() => { const s = makeSpy("R-1"); return [s("Ravi", 180), s("Asha", 60), s.calls]; })()', ['R-1', 'R-1', [['Ravi', 180], ['Asha', 60]]]),
        ('(() => { const s = makeSpy(new Error("card refused")); let m; try { s(1); } catch (e) { m = e.message; } return [m, s.calls]; })()', ['card refused', [[1]]]),
        ('makeSpy(1).calls', [])],
       'function makeSpy(answer) {\n  const spy = (...args) => {\n    spy.calls.push(args);\n    if (answer instanceof Error) throw answer;\n    return answer;\n  };\n  spy.calls = [];\n  return spy;\n}',
       hint='A function is an object and can have properties.', why='vi.fn does the same and offers more ways to set the answer.'),
    ex('clock', 'h', 'A clock that you can turn', '<p>Write <code>makeClock()</code> with three methods. <code>now()</code> starts at 0. <code>after(ms, fn)</code> plans a function. <code>turn(ms)</code> moves the time forward and calls all functions that are due, in the order of their time. While a function runs, <code>now()</code> shows the time for which it was planned. A function may plan another one, and if that one is due within the same turn, it runs as well.</p>',
       'function makeClock() {\n  \n}\n',
       [('(() => { const c = makeClock(), log = []; c.after(500, () => log.push(["b", c.now()])); c.after(200, () => log.push(["a", c.now()])); c.turn(499); const early = log.length; c.turn(1); return [early, log, c.now()]; })()', [1, [['a', 200], ['b', 500]], 500]),
        ('(() => { const c = makeClock(), log = []; const tick = () => { log.push(c.now()); c.after(100, tick); }; c.after(100, tick); c.turn(350); return [log, c.now()]; })()', [[100, 200, 300], 350])],
       'function makeClock() {\n  let time = 0;\n  let plans = [];\n  return {\n    now: () => time,\n    after(ms, fn) { plans.push({ at: time + ms, fn }); },\n    turn(ms) {\n      const end = time + ms;\n      for (;;) {\n        const next = plans.filter(p => p.at <= end).sort((a, b) => a.at - b.at)[0];\n        if (!next) break;\n        plans = plans.filter(p => p !== next);\n        time = next.at;\n        next.fn();\n      }\n      time = end;\n    },\n  };\n}',
       hint='Look for the next due plan again after each call, because the list may have changed.', why='This is how fake timers let five seconds pass in no time.'),
    ex('promises', 'x', 'A fake that keeps its word', '<p>Write <code>makeMenu()</code> with <code>add(name, price)</code> and <code>cheap(max)</code>. It must keep the four promises of the contract. Ids start at 1. A name that exists already throws an error with <code>status</code> 409. The list includes dishes at exactly <code>max</code>, sorted by price and then by id. And nobody may change the store through an object that it has given out.</p>',
       'function makeMenu() {\n  \n}\n',
       [('(() => { const m = makeMenu(); m.add("Dosa", 120); m.add("Idli", 60); m.add("Vada", 60); return m.cheap(120).map(d => d.name); })()', ['Idli', 'Vada', 'Dosa']),
        ('(() => { const m = makeMenu(); m.add("Idli", 60); let s; try { m.add("Idli", 70); } catch (e) { s = e.status; } return [s, m.cheap(60), m.cheap(59)]; })()', [409, [{'id': 1, 'name': 'Idli', 'price': 60}], []]),
        ('(() => { const m = makeMenu(); const d = m.add("Idli", 60); d.price = 1; m.cheap(100)[0].price = 2; return m.cheap(100)[0].price; })()', 60)],
       'function makeMenu() {\n  const dishes = [];\n  return {\n    add(name, price) {\n      if (dishes.some(d => d.name === name)) throw Object.assign(new Error(`${name} is on the menu already`), { status: 409 });\n      const dish = { id: dishes.length + 1, name, price };\n      dishes.push(dish);\n      return { ...dish };\n    },\n    cheap(max) {\n      return dishes.filter(d => d.price <= max).sort((a, b) => a.price - b.price || a.id - b.id).map(d => ({ ...d }));\n    },\n  };\n}',
       hint='Give out copies with { ...dish }.', why='A database always gives copies. A fake that hands out its own objects lets tests pass that change them by accident.'),
]

T = {
    'slug': 'nest-test', 'title': 'Testing a NestJS service: Vitest, TestingModule, supertest and a real PostgreSQL', 'short': 'NestJS testing', 'emoji': '🧪',
    'module': MODULE, 'minutes': 80, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz3.js'], 'added': '2026-12-25',
    'lead': 'The restaurant service has a menu, orders and locks on its doors, and until now you have checked it by hand. In this chapter programs do it. You will see a discount that is wrong for exactly one bill, a dish for minus 80 rupees that gets through because the test built another house, a stand-in that lies, a replaced guard that nobody asks, and ten guests who buy the same five portions.',
    'desc': 'Testing NestJS 12 with Vitest 5: plain unit tests and boundary values, TestingModule with overridden providers, CapturingLogger, contract tests for a fake and a real repository, HTTP tests with supertest and one configure function, a PostgreSQL database for each worker from a template, global guards with useExisting, fake clocks for tokens, races, shuffled tests and a pipeline.',
    'summary': 'A bill that is wrong at 1,000 rupees, a bank that says no, a fake that breaks two of four promises, an app without its pipe, six tests on real databases, a rule that is only checked at the commit, a guard that can and cannot be replaced, ten guests and five portions, tests in random order, a test that counts queries, five mistakes on purpose and a timeout tested in a moment.',
    'keywords': ['NestJS testing', 'Vitest', 'TestingModule', 'overrideProvider', 'supertest', 'e2e test', 'integration test', 'PostgreSQL', 'contract test', 'mock', 'fake timers', 'flaky test', 'APP_GUARD', 'mutation testing', 'CI'],
    'qa_intro': 'This whole chapter is about checking software. If you test for a living, read the parts on contracts, the real database and flaky tests first. They show which mistakes a green suite can hide.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
