# Chapter: NestJS 12 from the beginning. Controllers, decorators and the metadata that tsc writes, the container that
# builds objects, modules, providers with tokens, scopes and lifecycle hooks, a first test with a replaced provider.
# Every program is compiled with tsc and run. Widgets: assets/nodeviz.js (ndbox, ndmod, ndscope).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CALL = r'''
export async function call(method, path, body) {
  const res = await fetch(process.env.BASE + path, {
    method,
    headers: body === undefined ? {} : { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  console.log(`${method} ${path}`.padEnd(26), res.status, await res.text());
  return res;
}
'''

MAIN = r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";          // .js, because this names the compiled file

const app = await NestFactory.create(AppModule);
await app.listen(Number(process.env.PORT ?? 3000));
'''

MENU_SVC = r'''
import { Injectable, NotFoundException } from "@nestjs/common";

export interface Dish { id: number; name: string; price: number }

@Injectable()
export class MenuService {
  private readonly dishes: Dish[] = [
    { id: 1, name: "Masala dosa", price: 120 },
    { id: 2, name: "Idli", price: 60 },
  ];

  all(maxPrice = Infinity): Dish[] {
    return this.dishes.filter(d => d.price <= maxPrice);
  }
  one(id: number): Dish {
    const dish = this.dishes.find(d => d.id === id);
    if (!dish) throw new NotFoundException(`Dish ${id} is not on the menu`);
    return dish;
  }
  add(name: string, price: number): Dish {
    const dish = { id: this.dishes.length + 1, name, price };
    this.dishes.push(dish);
    return dish;
  }
}
'''

MENU_CTL = r'''
import { Body, Controller, Get, HttpCode, Param, ParseIntPipe, Post, Query } from "@nestjs/common";
import { MenuService } from "./menu.service.js";

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}

  @Get()
  list(@Query("max") max?: string) {
    return this.menu.all(max === undefined ? undefined : Number(max));
  }

  @Get("today")
  today() { return "Masala dosa"; }                    // a string is sent as text, an object as JSON

  @Get(":id")
  one(@Param("id", ParseIntPipe) id: number) { return this.menu.one(id); }

  @Post()
  add(@Body() body: { name: string; price: number }) { return this.menu.add(body.name, body.price); }

  @Post(":id/order")
  @HttpCode(202)
  order(@Param("id", ParseIntPipe) id: number) { return { ordered: this.menu.one(id).name }; }
}
'''

APPM = r'''
import { Module } from "@nestjs/common";
import { MenuController } from "./menu.controller.js";
import { MenuService } from "./menu.service.js";

@Module({
  controllers: [MenuController],
  providers: [MenuService],
})
export class AppModule {}
'''

CODES = {}
CODES['setup'] = show(r'''
# way 1: the official tool makes a whole project
npx @nestjs/cli@12.1.0 new menu-api          # it asks for the module system (take ESM) and a few extras
cd menu-api
npm run start:dev                            # compiles, starts, and starts again when you save

# way 2: by hand, to see every part. This is what the chapter uses
mkdir menu-api && cd menu-api
npm init -y && npm pkg set type=module
npm install @nestjs/common@12.7.6 @nestjs/core@12.7.6 @nestjs/platform-express@12.7.6 reflect-metadata@0.2.2 rxjs@7.8.2
npm install --save-dev typescript@7.1.2 @types/node @nestjs/testing@12.7.6
npx tsc -p . && node dist/main.js            # after you have written tsconfig.json and src/main.ts
''', 'Two ways to a NestJS 12 project', lang='bash', note='Commands to type on your own computer',
    result='The commands are the same in PowerShell on Windows and in the terminal of macOS and Linux. In an old Windows PowerShell 5 write && as two separate lines.')
CODES['tsconfig'] = show(r'''
{
  "compilerOptions": {
    "target": "es2024",
    "module": "nodenext",
    "moduleResolution": "nodenext",
    "strict": true,
    "experimentalDecorators": true,
    "emitDecoratorMetadata": true,
    "skipLibCheck": true,
    "rootDir": "src",
    "outDir": "dist",
    "types": ["node"]
  },
  "include": ["src"]
}
''', 'tsconfig.json for every program of this chapter', lang='json', note='The file that the builder of this page used',
    result='The two lines with Decorator in their name are the ones that Nest needs. A lesson below shows what they do.')

CODES['first'] = nest({'src/main.ts': MAIN, 'src/app.module.ts': APPM, 'src/menu.controller.ts': MENU_CTL, 'src/menu.service.ts': MENU_SVC, 'http.mjs': CALL, 'client.mjs': r'''
import { call } from "./http.mjs";
await call("GET", "/menu");
await call("GET", "/menu?max=100");
await call("GET", "/menu/today");
await call("GET", "/menu/1");
await call("GET", "/menu/9");
await call("GET", "/menu/abc");
await call("POST", "/menu", { name: "Vada", price: 80 });
await call("POST", "/menu/3/order");
await call("PATCH", "/menu/1");
await call("POST", "/menu");
'''}, 'A menu service: main, module, controller and service', client='node client.mjs', log=True,
    show=['src/main.ts', 'src/app.module.ts', 'src/menu.controller.ts', 'src/menu.service.ts', 'client.mjs'])
CODES['first']['notes'] = {'src/menu.controller.ts': [
    ('@Controller("menu")', 'Every path in this class starts with /menu.'),
    ('constructor(private readonly menu: MenuService)', 'A wish: I need a MenuService. Nobody writes new MenuController(...) anywhere.'),
    ('@Get("today")', 'Stands above :id, or the word today would be taken for an id.'),
    ('ParseIntPipe', 'Turns the text into a number, or answers 400.')],
    'src/menu.service.ts': [
    ('throw new NotFoundException', 'An error class that knows its status, 404.')]}

CODES['strip'] = srv({'package.json': '{"type":"module"}', 'main.ts': r'''
import { Injectable } from "@nestjs/common";

@Injectable()
class MenuService {}
console.log(new MenuService());
'''}, 'Node.js alone cannot run a decorator', client='node main.ts', expect='fail', until=r'^Node\.js')

CODES['compiled'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Controller } from "@nestjs/common";
class MenuService {}

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}
}
'''}, 'What tsc writes for one decorated class')
CODES['compiled'].update(pre="tsc -p . && sed -n '/^let/,$p' dist/main.js", shown_cmd="$ npx tsc -p .\n$ sed -n '/^let/,$p' dist/main.js     # the end of the file, without two helper functions", out_title='dist/main.js')

CODES['meta'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { Controller, Get, Injectable } from "@nestjs/common";

interface Printer { print(text: string): void }

@Injectable()
class MenuService {
  constructor(private readonly vat: number, private readonly printer: Printer) {}
}

@Controller("menu")
class MenuController {
  constructor(private readonly menu: MenuService) {}
  @Get(":id") one() {}
}

const wants = (c: Function) => (Reflect.getMetadata("design:paramtypes", c) ?? []).map((t: Function) => t.name);
console.log("MenuController wants:", wants(MenuController));
console.log("MenuService wants:   ", wants(MenuService));
console.log("path of the class:   ", Reflect.getMetadata("path", MenuController));
console.log("path of one():       ", Reflect.getMetadata("path", MenuController.prototype.one));
console.log("all notes on one():  ", Reflect.getMetadataKeys(MenuController.prototype.one));
'''}, 'Reading the notes that decorators leave behind')

CODES['mini'] = nest({'src/main.ts': r'''
import "reflect-metadata";

type Class<T = any> = new (...args: any[]) => T;
const Injectable = () => (target: Function) => {};         // does nothing, but a decorator makes tsc write the types down

class TinyContainer {
  private made = new Map<Class, unknown>();
  constructor(private known: Class[]) {}

  get<T>(wanted: Class<T>, path: string[] = []): T {
    const way = [...path, wanted.name];
    if (path.includes(wanted.name)) throw new Error("a circle: " + way.join(" -> "));
    if (!this.known.includes(wanted)) throw new Error("nobody registered " + way.join(" -> "));
    if (this.made.has(wanted)) { console.log("reuse ", wanted.name); return this.made.get(wanted) as T; }
    const needs: Class[] = Reflect.getMetadata("design:paramtypes", wanted) ?? [];
    const parts = needs.map(n => this.get(n, way));         // first everything it needs, then the thing itself
    const it = new wanted(...parts);
    console.log("create", wanted.name);
    this.made.set(wanted, it);
    return it;
  }
}

@Injectable() class PriceService { vat = 5; }
@Injectable() class MenuService { constructor(readonly prices: PriceService) {} }
@Injectable() class OrderService { constructor(readonly menu: MenuService, readonly prices: PriceService) {} }

const box = new TinyContainer([PriceService, MenuService, OrderService]);
const orders = box.get(OrderService);
console.log("one shared PriceService:", orders.prices === orders.menu.prices);
try { new TinyContainer([MenuService]).get(MenuService); }
catch (e) { console.log("Error:", (e as Error).message); }
'''}, 'A container in twenty lines')

CODES['missing'] = nest({'src/main.ts': MAIN, 'src/app.module.ts': APPM.replace('providers: [MenuService]', 'providers: []'), 'src/menu.controller.ts': MENU_CTL, 'src/menu.service.ts': MENU_SVC},
    'The service is forgotten in the module', expect='fail', show=['src/app.module.ts'], until=r'^For more')

MOD = {'src/menu/menu.service.ts': r'''
import { Injectable } from "@nestjs/common";

@Injectable()
export class MenuService {
  private prices: Record<string, number> = { dosa: 120, idli: 60 };
  priceOf(dish: string) { return this.prices[dish] ?? 0; }
}
''', 'src/menu/menu.module.ts': r'''
import { Module } from "@nestjs/common";
import { MenuService } from "./menu.service.js";

@Module({ providers: [MenuService], exports: [MenuService] })
export class MenuModule {}
''', 'src/orders/orders.controller.ts': r'''
import { Controller, Get, Param, ParseIntPipe } from "@nestjs/common";
import { MenuService } from "../menu/menu.service.js";

@Controller("orders")
export class OrdersController {
  constructor(private readonly menu: MenuService) {}

  @Get("total/:dish/:count")
  total(@Param("dish") dish: string, @Param("count", ParseIntPipe) count: number) {
    return { dish, total: this.menu.priceOf(dish) * count };
  }
}
''', 'src/orders/orders.module.ts': r'''
import { Module } from "@nestjs/common";
import { MenuModule } from "../menu/menu.module.js";
import { OrdersController } from "./orders.controller.js";

@Module({ imports: [MenuModule], controllers: [OrdersController] })
export class OrdersModule {}
''', 'src/app.module.ts': r'''
import { Module } from "@nestjs/common";
import { OrdersModule } from "./orders/orders.module.js";

@Module({ imports: [OrdersModule] })
export class AppModule {}
''', 'src/main.ts': MAIN}
CODES['modules'] = nest({**MOD, 'http.mjs': CALL, 'client.mjs': r'''
import { call } from "./http.mjs";
await call("GET", "/orders/total/dosa/3");
'''}, 'Two modules, and one uses the service of the other', client='node client.mjs', log=True, show=[k for k in MOD if k != 'src/main.ts'])
CODES['noexport'] = nest({**MOD, 'src/menu/menu.module.ts': MOD['src/menu/menu.module.ts'].replace(', exports: [MenuService]', '')},
    'The same project without exports', expect='fail', show=['src/menu/menu.module.ts'], until=r'^For more')
CODES['twice'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Injectable, Module } from "@nestjs/common";

let made = 0;
@Injectable() class MenuService { readonly nr = ++made; }
@Injectable() class Orders { constructor(readonly menu: MenuService) {} }
@Injectable() class Bills { constructor(readonly menu: MenuService) {} }

// Way 1: MenuService stands in the providers of both modules
@Module({ providers: [Orders, MenuService], exports: [Orders] }) class OrdersA {}
@Module({ providers: [Bills, MenuService], exports: [Bills] }) class BillsA {}
@Module({ imports: [OrdersA, BillsA] }) class Copies {}

// Way 2: one module owns it, and the others import that module
@Module({ providers: [MenuService], exports: [MenuService] }) class MenuModule {}
@Module({ imports: [MenuModule], providers: [Orders], exports: [Orders] }) class OrdersB {}
@Module({ imports: [MenuModule], providers: [Bills], exports: [Bills] }) class BillsB {}
@Module({ imports: [OrdersB, BillsB] }) class Shared {}

for (const root of [Copies, Shared]) {
  made = 0;
  const app = await NestFactory.createApplicationContext(root, { logger: false });
  const same = app.get(Orders, { strict: false }).menu === app.get(Bills, { strict: false }).menu;
  console.log(root.name.padEnd(7), "MenuService objects:", made, "| both use the same one:", same);
  await app.close();
}
'''}, 'One service listed in two modules, or owned by one')

CODES['custom'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Inject, Injectable, Module } from "@nestjs/common";

interface Printer { print(text: string): void }        // an interface is gone after compiling
const PRINTER = Symbol("PRINTER");                      // so the thing needs a name that exists at run time
const VAT = Symbol("VAT");
const RATES = Symbol("RATES");

class ScreenPrinter implements Printer { print(text: string) { console.log("screen:", text); } }
class PaperPrinter implements Printer { print(text: string) { console.log("paper: ", text); } }

@Injectable()
class BillService {
  constructor(
    @Inject(PRINTER) private readonly printer: Printer,
    @Inject(VAT) private readonly vat: number,
    @Inject(RATES) private readonly rates: Record<string, number>,
  ) {}
  bill(price: number) {
    this.printer.print(`${price} + ${this.vat} % = ${price * (1 + this.vat / 100)} rupees, ${(price * this.rates.EUR).toFixed(2)} EUR`);
  }
}

@Module({
  providers: [
    BillService,                                       // short for { provide: BillService, useClass: BillService }
    { provide: PRINTER, useClass: process.env.PAPER ? PaperPrinter : ScreenPrinter },
    { provide: VAT, useValue: 5 },
    { provide: RATES, inject: [VAT], useFactory: async (vat: number) => {      // the start waits for this promise
        console.log("loading rates, vat is already here:", vat);
        await new Promise(r => setTimeout(r, 300));    // stands for a call to a bank
        return { EUR: 0.01 };
      } },
    { provide: "OLD_NAME", useExisting: BillService },  // a second name for the same object
  ],
})
class AppModule {}

const start = performance.now();
const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
console.log("ready after 300 ms or more:", performance.now() - start >= 299);
app.get(BillService).bill(120);
console.log("same object under both names:", app.get("OLD_NAME") === app.get(BillService));
await app.close();
'''}, 'Four ways to provide something, and names that are not classes')
CODES['custom'].update(pre='tsc -p . && node dist/main.js && echo && PAPER=1 node dist/main.js', shown_cmd='$ npx tsc -p .\n$ node dist/main.js\n$ PAPER=1 node dist/main.js')

CODES['iface'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Injectable, Module } from "@nestjs/common";

interface Printer { print(text: string): void }
class ScreenPrinter implements Printer { print(text: string) { console.log(text); } }

@Injectable() class BillService { constructor(private readonly printer: Printer) {} }     // no @Inject
@Module({ providers: [BillService, ScreenPrinter] }) class AppModule {}
await NestFactory.createApplicationContext(AppModule);
'''}, 'An interface is not a name', expect='fail', until=r'^For more')

CODES['scope'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Controller, Get, Injectable, Module, Scope } from "@nestjs/common";

const made: Record<string, number> = {};
const count = (name: string) => (made[name] = (made[name] ?? 0) + 1);

@Injectable() class Shared { nr = count("Shared"); }
@Injectable({ scope: Scope.TRANSIENT }) class Own { nr = count("Own"); }
@Injectable({ scope: Scope.REQUEST }) class PerRequest { nr = count("PerRequest"); }
@Injectable() class Audit { constructor(readonly req: PerRequest) { count("Audit"); } }      // says nothing about its scope

@Controller("first") class FirstController {
  constructor(readonly shared: Shared, readonly own: Own) { count("FirstController"); }
  @Get() get() { return { shared: this.shared.nr, own: this.own.nr }; }
}
@Controller("second") class SecondController {
  constructor(readonly shared: Shared, readonly own: Own) {}
  @Get() get() { return { shared: this.shared.nr, own: this.own.nr }; }
}
@Controller("request") class RequestController {
  constructor(readonly shared: Shared, readonly req: PerRequest, readonly audit: Audit) { count("RequestController"); }
  @Get() get() { return { shared: this.shared.nr, perRequest: this.req.nr, sameInAudit: this.audit.req === this.req }; }
}
@Controller("made") class MadeController { @Get() get() { return made; } }

@Module({ controllers: [FirstController, SecondController, RequestController, MadeController], providers: [Shared, Own, PerRequest, Audit] })
class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(Number(process.env.PORT ?? 3000));
''', 'http.mjs': CALL, 'client.mjs': r'''
import { call } from "./http.mjs";
for (const path of ["/made", "/first", "/first", "/second", "/request", "/request", "/made"]) await call("GET", path);
'''}, 'How many objects are made, for three scopes', client='node client.mjs')

CODES['life'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Controller, Get, Injectable, Module, type BeforeApplicationShutdown, type OnApplicationShutdown, type OnModuleInit } from "@nestjs/common";

const t0 = performance.now();
const log = (text: string) => console.log(`${String(Math.round((performance.now() - t0) / 100) * 100).padStart(5)} ms  ${text}`);
const pause = (ms: number) => new Promise(r => setTimeout(r, ms));

@Injectable()
class Database implements OnModuleInit, BeforeApplicationShutdown, OnApplicationShutdown {
  constructor() { log("constructor: the object exists, nothing is connected"); }
  async onModuleInit() { await pause(200); log("onModuleInit: connected"); }
  beforeApplicationShutdown(signal?: string) { log(`beforeApplicationShutdown: ${signal}, requests may still run`); }
  onApplicationShutdown() { log("onApplicationShutdown: all requests are done, close the pool here"); }
}

@Controller("report")
class ReportController {
  constructor(readonly db: Database) {}
  @Get() async get() { log("request started"); await pause(600); log("request finished"); return { rows: 1000 }; }
}

@Module({ controllers: [ReportController], providers: [Database] })
class AppModule {}

const app = await NestFactory.create(AppModule, { logger: false });
app.enableShutdownHooks();                        // without this line SIGTERM ends the process at once
await app.listen(Number(process.env.PORT ?? 3000));
log("listening");
''', 'client.mjs': r'''
const report = fetch(process.env.BASE + "/report").then(async r => `${r.status} ${await r.text()}`, e => "no answer, " + e.cause.code);
await new Promise(r => setTimeout(r, 200));
process.kill(Number(process.env.SERVER_PID), "SIGTERM");
console.log("the report:", await report);
'''}, 'From the constructor to the last hook, with a real SIGTERM', client='node client.mjs', log=True)

CODES['test'] = nest({'src/orders.ts': r'''
import { Injectable, NotFoundException } from "@nestjs/common";

@Injectable()
export class RatesService {                              // in real life this asks a bank over the network
  async euro(): Promise<number> { throw new Error("no network in a test"); }
}

@Injectable()
export class OrdersService {
  constructor(private readonly rates: RatesService) {}
  async inEuro(rupees: number) {
    if (rupees <= 0) throw new NotFoundException("nothing to pay");
    return Number((rupees * await this.rates.euro()).toFixed(2));
  }
}
''', 'src/orders.test.ts': r'''
import "reflect-metadata";
import { test } from "node:test";
import assert from "node:assert/strict";
import { Test } from "@nestjs/testing";
import { OrdersService, RatesService } from "./orders.js";

const build = async (rate: number) => {
  const box = await Test.createTestingModule({ providers: [OrdersService, RatesService] })
    .overrideProvider(RatesService).useValue({ euro: async () => rate })        // the bank is replaced
    .compile();
  return box.get(OrdersService);
};

test("120 rupees at a rate of 0.01", async () => {
  assert.equal(await (await build(0.01)).inEuro(120), 1.2);
});
test("another rate, another result", async () => {
  assert.equal(await (await build(0.02)).inEuro(120), 2.4);
});
test("nothing to pay is an error with the status 404", async () => {
  await assert.rejects((await build(0.01)).inEuro(0), { status: 404, message: "nothing to pay" });
});
'''}, 'A test that replaces the bank', replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)'), (r'duration_ms [\d.]+', 'duration_ms …')])
CODES['test'].update(pre='tsc -p . && node --test --test-reporter=spec dist/orders.test.js', shown_cmd='$ npx tsc -p .\n$ node --test --test-reporter=spec dist/orders.test.js')

O1 = r'''
import { Injectable } from "@nestjs/common";
import { StockService } from "./stock.service.js";

@Injectable()
export class OrdersService {
  constructor(private readonly stock: StockService) {}
  open = 3;                                                        // orders that wait
  order(dish: string) { return this.stock.has(dish) ? "ok" : "sold out"; }
}
'''
S1 = r'''
import { Injectable } from "@nestjs/common";
import { OrdersService } from "./orders.service.js";

@Injectable()
export class StockService {
  constructor(private readonly orders: OrdersService) {}
  has(dish: string) { return 5 - this.orders.open > 0; }           // five portions, minus those already promised
}
'''
M1 = r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Module } from "@nestjs/common";
import { OrdersService } from "./orders.service.js";
import { StockService } from "./stock.service.js";

@Module({ providers: [OrdersService, StockService] }) class AppModule {}
const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
console.log(app.get(OrdersService).order("dosa"));
'''
CODES['circle'] = nest({'src/orders.service.ts': O1, 'src/stock.service.ts': S1, 'src/main.ts': M1}, 'Two services that need each other', expect='fail',
    show=['src/orders.service.ts', 'src/stock.service.ts'], until=r'^    at ')
CODES['uncircle'] = nest({'src/promises.service.ts': r'''
import { Injectable } from "@nestjs/common";

@Injectable()
export class PromisesService { open = 3; }                         // the fact that both of them needed
''', 'src/orders.service.ts': r'''
import { Injectable } from "@nestjs/common";
import { PromisesService } from "./promises.service.js";
import { StockService } from "./stock.service.js";

@Injectable()
export class OrdersService {
  constructor(private readonly stock: StockService, private readonly promises: PromisesService) {}
  order(dish: string) {
    if (!this.stock.has(dish)) return "sold out";
    this.promises.open++;
    return "ok";
  }
}
''', 'src/stock.service.ts': r'''
import { Injectable } from "@nestjs/common";
import { PromisesService } from "./promises.service.js";

@Injectable()
export class StockService {
  constructor(private readonly promises: PromisesService) {}
  has(dish: string) { return 5 - this.promises.open > 0; }
}
''', 'src/main.ts': M1.replace('import { StockService', 'import { PromisesService } from "./promises.service.js";\nimport { StockService').replace('[OrdersService, StockService]', '[OrdersService, StockService, PromisesService]').replace(
    'console.log(app.get(OrdersService).order("dosa"));', 'const orders = app.get(OrdersService);\nconsole.log(orders.order("dosa"), orders.order("dosa"), orders.order("dosa"));')},
    'The shared fact moves into a third service', show=['src/promises.service.ts', 'src/orders.service.ts', 'src/stock.service.ts'])

CODES['dynamic'] = nest({'src/mail.module.ts': r'''
import { Inject, Injectable, Module, type DynamicModule } from "@nestjs/common";

const MAIL_OPTIONS = Symbol("MAIL_OPTIONS");
export interface MailOptions { from: string; dryRun?: boolean }

@Injectable()
export class MailService {
  constructor(@Inject(MAIL_OPTIONS) private readonly options: MailOptions) {}
  send(to: string) { console.log(`${this.options.dryRun ? "(dry run) " : ""}mail from ${this.options.from} to ${to}`); }
}

@Module({})
export class MailModule {
  static forRoot(options: MailOptions): DynamicModule {
    return {
      module: MailModule,
      providers: [{ provide: MAIL_OPTIONS, useValue: options }, MailService],
      exports: [MailService],                       // the options stay private
    };
  }
}
''', 'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Injectable, Module } from "@nestjs/common";
import { MailModule, MailService } from "./mail.module.js";

@Injectable()
class SignupService {
  constructor(private readonly mail: MailService) {}
  signup(who: string) { this.mail.send(who); }
}

@Module({ imports: [MailModule.forRoot({ from: "shop@shop.test", dryRun: true })], providers: [SignupService] })
class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
app.get(SignupService).signup("asha@shop.test");
'''}, 'A module that is given its settings')

PARTS = [
    part('why', '🏛️', 'Why a framework with an opinion', '''
<p>Two friends open a small kitchen. They put the knives where they like, the spices stand in the order in which they were bought, and everything works, because both know where things are. Three years later they have six kitchens and seventy cooks. A cook who moves from one kitchen to another for a day spends the first hour opening drawers. So they agree on a plan. Knives hang on the left, spices stand by the alphabet, and every order goes over the same board. Nobody cooks better because of the plan. But anybody can walk into any kitchen and start.</p>
<p>In the last three chapters you built such a first kitchen with Express. You decided that the repository gets the pool as an argument, that <code>createApp()</code> builds the app, that the guard stands in the line of the route. These were good decisions, and they were yours. Express has no opinion on any of them. In a second service, a colleague decides differently, also with good reasons. After ten services, you have ten kitchens.</p>
<p><b>NestJS</b> is a framework that has an opinion. It says where a route stands, how a part gets the other parts it needs, where a check belongs and how a test replaces the database. It is written in TypeScript, and this chapter uses version 12.7.6. Below it works something that you know. By default Nest passes the requests to Express 5.3.0. What you learned about HTTP, about order and about limits is still true. The comparison with the kitchen plan has one weak point. A plan on the wall is only read by people. Nest reads your plan as well and builds the kitchen from it.</p>
<h3>The problem that the plan solves</h3>
<p>Think of the notes service and look at who needs whom. The routes need the repository. The repository needs the pool. The pool needs the address from the settings. The guard needs the secret, and that comes from the settings too. Somewhere there is a file that makes all these objects in the right order and hands each to the next.</p>
<p>With five parts this file is short and pleasant. With eighty parts it is the file that everybody changes and nobody likes. A new part in the middle means finding out what must be made before it. Two people add the same thing twice, and suddenly the service has two pools. In the tests, you write the whole order again with small differences.</p>
<p>Nest turns this around. Each part says only what it needs. Nobody writes the order. A piece of the framework, the <b>container</b>, reads the wishes, finds the order and makes the objects. This idea is called <b>dependency injection</b>. A dependency is something that a part needs, and injection means that it is handed in from outside. The words are bigger than the thing. You have done it by hand since the first chapter of this module, each time a function received the pool as an argument.</p>
<h3>What the reversal gives you</h3>
<p>It is worth staying with this idea for a moment, because the rest of the chapter is built on it. In ordinary code, a part that needs a pool makes one or fetches one. It knows where pools come from. When that place changes, the part changes too. After the reversal, the part knows only that it needs a pool. Where it comes from is written down once, somewhere else.</p>
<p>Three practical things follow. You can read the constructor of a class and know everything it depends on, since there is no other way in. You can give it something else, for example a pool for the tests, without touching the class. And the decision how many pools exist is made in one place instead of in every file. None of these needs a framework. The framework makes them the normal way, so that they also happen on a Friday afternoon, when nobody feels like being careful.</p>
<h3>Four words for the whole chapter</h3>
<p>Nearly everything in Nest is a class with a mark above it. The mark begins with an @ and is called a <b>decorator</b>. Four kinds of parts are enough for a complete service.</p>
<div class="tw"><table class="jt"><tr><th>Part</th><th>Its job</th><th>In your Express service it was</th></tr>
<tr><td><b>controller</b></td><td>knows HTTP. Takes the request apart and calls somebody</td><td>a router with its handlers</td></tr>
<tr><td><b>provider</b></td><td>does the work. Often its name ends with Service</td><td>the repository, the logger, the pool</td></tr>
<tr><td><b>module</b></td><td>a box around parts that belong together, with a door</td><td>a folder, and a rule that nobody checked</td></tr>
<tr><td><b>container</b></td><td>makes the objects and connects them</td><td>the lines at the top of <code>server.mjs</code></td></tr></table></div>
<h3>What it costs</h3>
<p>A plan has a price. The smallest Nest service needs four files where Express needs one. There is a step that translates the code before it can run. The start is slower, because the container has to build everything. When something is wrong, the message comes from the framework and speaks its language, and in the first weeks you will read some of these messages several times. This chapter shows the most common ones on purpose.</p>
<p>The requests themselves hardly get slower. Between Express and your method lie a few extra function calls, and one question to a database takes far longer than all of them.</p>
<h3>When to stay with Express</h3>
<p>For a service with ten routes and two people, Express is often the better choice. The same is true for a small function in the cloud that starts anew very often, where a slow start hurts. Nest begins to pay when several people work on one service for years, or when a company has many services and wants them to look alike. If you have to look for the place where a new thing belongs, you miss the plan. If you spend your time filling in the plan, you have too much of it.</p>
<p>A common belief is that a framework makes the design good. It only makes the design similar. You can put all your logic into the controllers of Nest and have the same mess as before, spread over more files. The plan says where the knives hang. It does not teach you to cut.</p>
''', kw=['NestJS', 'NestJS 12', 'framework', 'dependency injection', 'controller', 'provider', 'module', 'container', 'decorator', 'Express vs NestJS', 'architecture']),

    part('setup', '💻', 'Set up a NestJS project', '''
<p>There are two ways to begin. The official tool makes a complete project with tests, a checker for style and a watcher that starts the server again whenever you save. That is the right way for real work. By hand you see each part and why it is there, and the programs of this chapter were made like that.</p>
[[setup]]
<p>Nest 12 needs Node.js 20.19 or newer to run, and the tool asks for at least 22.22.3, 24.15 or 26. Its question about the module system means the choice between <code>import</code>, called ESM, and the older <code>require</code>. Take ESM. Five packages belong to a small project. <code>common</code> has the decorators, <code>core</code> has the container, <code>platform-express</code> is the bridge to Express, <code>reflect-metadata</code> keeps the notes that a later lesson explains, and <code>rxjs</code> is a library that Nest uses inside.</p>
[[tsconfig]]
<p>In your own files, an import ends with <code>.js</code> although the file on the disk ends with <code>.ts</code>. It looks wrong and is right. TypeScript does not change the text of an import, and when the program runs, the folder <code>dist</code> holds only the compiled files.</p>
''', kw=['install NestJS', 'nest new', '@nestjs/cli', 'tsconfig', 'experimentalDecorators', 'emitDecoratorMetadata', 'reflect-metadata', 'ESM', 'Windows', 'macOS', 'Linux']),

    part('first', '🍽️', 'The first service: one controller and one provider', '''
<p>In a good restaurant the waiter does not cook. He takes the order, writes it down in a form that the kitchen understands, and brings back a plate or a polite no. The cook never sees the guest. It would be possible to have one person for both, and in a snack bar it is so. The separation starts to pay when the menu is also needed at the telephone and at the window for taking away. The cook stays the same. Only a new kind of waiter is needed.</p>
<p>The waiter is the <b>controller</b>. It knows addresses, methods, status codes and nothing about how dishes are found. The cook is the <b>service</b>, an ordinary class that knows dishes and nothing about HTTP. The picture is slightly wrong in one place. A cook can shout into the room when something burns. Our service can only return a value or throw an error, and the framework makes an answer out of both.</p>
<p>Here is a complete service about a menu. It has four files, and you should read them from the bottom to the top. The service does the work, the controller asks it, the module names both, and <code>main.ts</code> starts everything.</p>
[[first]]
<h3>How to read the controller</h3>
<p><code>@Controller("menu")</code> gives all routes of the class the beginning <code>/menu</code>. Above each method stands its own part, so <code>@Get(":id")</code> makes <code>GET /menu/:id</code>. The marks inside the brackets of a method say which piece of the request you want. <code>@Param("id")</code> takes a part of the address, <code>@Query("max")</code> takes a value behind the question mark, and <code>@Body()</code> takes the JSON that was sent. You never touch <code>req</code> and <code>res</code>. The method returns a value, and Nest sends it.</p>
<p>Now compare with the output. The status for <code>GET</code> is 200 and for <code>POST</code> it is 201, because Nest assumes that a POST creates something. When that is wrong, as with the order of a dish, <code>@HttpCode(202)</code> changes it. A string is sent as plain text, as you see for <code>/menu/today</code>, and an object is sent as JSON.</p>
<h3>Where the errors come from</h3>
<p>For dish 9 the service threw a <code>NotFoundException</code>. This is an ordinary error class from Nest that carries the status 404. Nobody caught it in our code. Nest has an error handler around everything, and it writes the answer as JSON. In Express you had to build that handler yourself.</p>
<p>For <code>abc</code> the service was never called. <code>ParseIntPipe</code> stands between the address and the method. It turns the text <code>"1"</code> into the number 1 and answers 400 for anything else. Such a thing is called a pipe, and the next chapter is about them.</p>
<p>Look at the last request. A POST without a body ended with 500, and the log shows a <code>TypeError</code>. The type in the brackets, <code>{ name: string, price: number }</code>, looks like a promise. It is only a wish. Types are gone when the program runs, and Nest passed on what had arrived, which was <code>undefined</code>. You know this problem from zod in {{ch:js-express}}, and Nest does not solve it by itself. A body has to be checked, and that is also a topic of the next chapter.</p>
<h3>The start tells you the routes</h3>
<p>Read the log from the top. Nest says which module it has built, and then it lists every route with its method. This list is worth a look whenever an address gives a 404 that you cannot explain. If the route is missing in the list, the controller is missing in the module. The order in the list is the order in the class, and it matters just as in Express. <code>today</code> stands above <code>:id</code>. In the other order, the word today would be taken for an id, and the pipe would answer 400.</p>
<h3>What happens to one request</h3>
<p>Follow <code>GET /menu/1</code> once from the outside to the inside. The request reaches Express, which has a list of routes, just as in your own services. It finds the entry for <code>/menu/:id</code>. The function behind this entry was not written by you. Nest made it at the start, one for each method with a label. It takes the piece <code>1</code> out of the address, hands it to the pipe, and gets a number back. Then it calls <code>one(1)</code> on the controller, which has existed since the start. The controller asks the service, the service returns a dish, and the generated function turns it into JSON with the status 200.</p>
<p>So your method is an ordinary method. You can call it in a test with a number and look at what it returns, and no server is needed. If the method is <code>async</code>, Nest waits for the promise, and an error inside it reaches the same error handler as before. You can also ask for the original response object with <code>@Res()</code>. Then Nest assumes that you will send the answer yourself, and if you only return a value, the client waits for ever. Leave this door closed until you need to send a file or a stream.</p>
<h3>The line that nobody wrote</h3>
<p>There is something odd in this program. The controller uses <code>this.menu</code>, and its constructor asks for a <code>MenuService</code>. But search all four files for <code>new MenuController</code>. It is not there. Nobody writes <code>new MenuService</code> either. The module only lists the two names. Somebody has read the wish in the constructor, made the service first, and handed it over. The next two lessons show who that was and how it could know.</p>
<h3>What it costs, and a wrong belief</h3>
<p>Four files for five routes is a lot. If the service will always be this small, the snack bar is the better model, and a single Express file does the job. The separation pays as soon as something else needs the menu. That may be a second controller, a job at night, or simply a test that wants to ask for a price without sending HTTP.</p>
<p>Many people believe that a service class is good because it is called a service. The test is simple. Look at its imports. If a service imports <code>Req</code>, <code>Res</code> or a status code number, then a piece of the waiter has moved into the kitchen. The exception classes are the one common compromise, and we use it here as well. Strict teams throw their own errors and translate them at the edge.</p>
''', qa=True, qa_why='The list of mapped routes in the log is a free inventory for a tester. Every line needs at least one good and one bad request.',
        kw=['@Controller', '@Get', '@Post', '@Param', '@Query', '@Body', '@HttpCode', 'NotFoundException', 'ParseIntPipe', 'service class', 'NestFactory', 'Mapped route', '201 Created']),

    part('decorators', '🏷️', 'What a decorator really does', '''
<p>When you move house, you write on the boxes. Kitchen, fragile, this side up. The words do nothing. They do not carry the box, and the glasses inside do not notice them. Everything depends on the people who come later and read. If they cannot read, or if nobody looks, the box marked fragile lands under the piano.</p>
<p>A <b>decorator</b> is such a label on a class or a method. In the last lesson, <code>@Get(":id")</code> looked as if it created a route. It did not. It wrote a note on the method that says path <code>:id</code>, method GET. Later, when the app starts, Nest walks through the classes, reads the notes and tells Express about the routes. There is a difference to the boxes that helps you to understand the errors. A label is only paper, but a decorator is a function, and it runs once when the file is loaded.</p>
<h3>Node.js cannot read them</h3>
<p>You know that Node.js 26 can run a TypeScript file directly by removing the types. With a decorator this ends quickly.</p>
[[strip]]
<p>The @ is not JavaScript that this version of Node.js understands, and removing types does not help, because a decorator is not a type. It is something that has to be done. So Nest code is translated first. The program <code>tsc</code> reads the folder <code>src</code> and writes plain JavaScript into <code>dist</code>. This is what it makes of a small controller.</p>
[[compiled]]
<p>The class is an ordinary class again, and the types have gone. Below it stands a call that hands the class to a list of functions. The first is <code>Controller("menu")</code>, which you wrote. The second, <code>__metadata</code>, you did not write. It says that the constructor wants <code>[MenuService]</code>. Here is the whole secret of Nest. Types normally disappear, but for a class with a decorator, <code>tsc</code> writes down the types of the constructor as real values. The setting <code>emitDecoratorMetadata</code> in <code>tsconfig.json</code> asks for this.</p>
<h3>Read the notes yourself</h3>
<p>The notes are kept by the small library <code>reflect-metadata</code>. Its functions are not hidden, and you can read the notes just as Nest does.</p>
[[meta]]
<p>For the controller there is one wish, <code>MenuService</code>, and it is the real class and not a word. The path of the class and the path of the method lie next to each other, ready to be joined to <code>menu/:id</code>. Now look at the second line. This constructor asked for a <code>number</code> and for a <code>Printer</code>, and the notes say <code>Number</code> and <code>Object</code>. An interface exists only for the compiler. At run time there is nothing it could name, so <code>tsc</code> writes the most general thing it has. If a container asked for an <code>Object</code>, it could not know which one you mean. A later lesson shows the error that follows and the cure.</p>
<h3>When the notes are read</h3>
<p>Writing and reading happen at two different moments, and it helps to keep them apart. The labels are written while the files are being loaded. At that time no server exists and no object has been made. <code>NestFactory.create</code> starts the second moment. Nest takes the root module, reads its note with the four lists, goes on to the imported modules, and so gets a list of all classes. For each class, it reads the wishes of the constructor. For each controller it also looks at every method and asks if there is a note with a path. After that, the labels are not needed any more. While requests come in, nobody reads them again.</p>
<p>This explains why decorators cost nothing during a request, and also why they cannot react to one. <code>@Controller(process.env.PREFIX)</code> works, because the variable is there when the file is loaded. A path that depends on the logged in user can never work, because the label is written once, long before anybody logs in.</p>
<p>You can write labels of your own, and it takes one line. A function such as <code>const AdminOnly = () =&gt; SetMetadata("role", "admin")</code> puts the word admin on a method. By itself this protects nothing at all. It needs a guard that reads the note and refuses. People have shipped the label and forgotten the guard, and the route looked safe in every review.</p>
<h3>Three rules that follow</h3>
<p>These few lines explain a surprising number of problems in real projects.</p>
<ul><li>A class without any decorator has no notes. If you forget <code>@Injectable()</code> on a service that itself needs something, the container finds no wish. That is the only job of <code>@Injectable()</code> in the simple case. It is a label with nothing on it, and it makes <code>tsc</code> write the types down.</li>
<li>A class that you want to have injected must be imported as a value. <code>import type { MenuService }</code> removes the import together with the types, and the note has nothing to point at. Some editors and style checkers like to change an import into this form. In a Nest project, tell them not to.</li>
<li>The tool that translates must be able to write these notes. <code>tsc</code> can. Several fast tools that only remove types cannot, and the project then compiles without a complaint and fails at the start.</li></ul>
<h3>What it costs</h3>
<p>The step in between takes time at each start during development, usually a few seconds or less with a watcher. The larger price is the distance. An error points at a line in <code>dist</code>, and you have to find it in <code>src</code>. Turn on <code>sourceMap</code> in <code>tsconfig.json</code> and start with <code>node --enable-source-maps</code>, and the lines fit again.</p>
<p>There is a point you should know about the future. The decorators of Nest are the older kind, and that is why the setting is called <code>experimentalDecorators</code>. The JavaScript language is getting decorators of its own, and they work a little differently and do not write down the types of a constructor. For your work today this changes nothing. It is the reason why the two settings must stay in the file, even when a tool calls them old.</p>
<p>It is tempting to think of decorators as magic and to leave it at that. Then every error is magic too. Keep the picture of the labels. A decorator writes, and somebody else reads. When something does not work, ask who should have read the note, and when. Most often the class was not listed in any module, so nobody came by to look at it.</p>
''', kw=['decorator', 'metadata', 'reflect-metadata', 'design:paramtypes', 'tsc', 'emitDecoratorMetadata', 'experimentalDecorators', '@Injectable', 'type stripping', 'import type', 'source maps', 'SWC']),

    part('container', '📦', 'The container: who makes the objects', '''
<p>Imagine you order a wooden toy train from a workshop. The master does not start with the train. She sees that a train needs an engine and two wagons, that an engine needs wheels and a chimney, and that wheels need a piece of wood. So the wood is cut first, then come the wheels, and the train is put together at the very end. If the wood is missing, she says so before anybody has begun to glue. And she cuts one set of wheels at a time, but there is one glue pot for the whole workshop.</p>
<p>The <b>container</b> is this master. You ask for an object of a class. It reads the notes of the constructor, makes all the parts first, and then calls <code>new</code> with them. A part may have parts of its own, and then the same thing happens one level deeper. In one point it differs from the workshop. A toy factory makes a new wheel for each train. The container makes each part once and hands the same object to everybody who asks. In code, that is nearly always what you want. There should be one pool, not one for each repository.</p>
<h3>Build a small one</h3>
<p>This is not much work. The class <code>TinyContainer</code> below does the essential part of what Nest does, and it can be read in two minutes.</p>
[[mini]]
<p>Follow the output. We asked for <code>OrderService</code>. It needs the menu and the prices. The menu needs the prices as well, so <code>PriceService</code> is made first, although nobody mentioned it first. Then the menu is made. Then the container looks for the second wish of the orders, finds that a <code>PriceService</code> exists, and uses it again. At the end the orders are made. The line with <code>true</code> proves that there is only one <code>PriceService</code>.</p>
<p>The heart of it is the line with <code>needs.map</code>. The function calls itself for each wish before it calls <code>new</code>. You may know this from trees. It goes down to the leaves first and builds on the way back. The variable <code>way</code> is only for good error messages, and the last line of the output shows why it is worth it. It does not just say that <code>PriceService</code> is missing. It says who wanted it.</p>
<div class="viz" data-viz="ndbox"></div>
<h3>The same error in Nest</h3>
<p>In the menu service from the first lesson, somebody forgets to list the service. Only this line of the module has changed.</p>
[[missing]]
<p>You will see this message often, so learn to read it once. <code>MenuController (?)</code> is the one that has a wish. The brackets show its constructor, and each question mark stands for a wish that could not be met. If there were three wishes and the second one failed, you would see <code>(PricesService, ?, Logger)</code>. After that comes the name of the missing class, its place counted from zero, and the module in which Nest has looked. The advice below lists the usual causes. The most common one is the first thing to check. Is the class in the <code>providers</code> of this module, or of a module that is imported here.</p>
<p>Notice the moment. The server did not start. No visitor ever met this mistake. In the Express version, a forgotten argument would have been <code>undefined</code> until somebody called the route. A container pays its price at the start, when you are still watching.</p>
<h3>What the real one does in addition</h3>
<p>The container of Nest is larger than our twenty lines, but the additions are easy to name. It can wait. If a part is made by an <code>async</code> function, the container finishes it before it builds what depends on it. It knows modules, so it does not search one big list but first the list of the module that asks. It can use names that are not classes. And it knows that some objects should be made more than once. Each of these has a lesson of its own below.</p>
<p>One thing stays exactly as in our small version. The order in <code>providers</code> has no meaning. You can sort the list by the alphabet or add new things at the end. The order of building comes only from the constructors. If you ever feel that you have to move a line up in a module to make something work, the real cause lies elsewhere, most likely in a wish that is not written into the constructor.</p>
<h3>Why this helps so much in tests</h3>
<p>Since no class writes <code>new</code> for its parts, somebody else can decide what it gets. A test can say that everybody who asks for the bank gets a small object that always answers 0.01. The class under test does not notice. This is the main reason why people accept all the effort. An assignment at the end does exactly this.</p>
<p>You could have the same freedom without a container. Pass the parts to the constructor by hand, as you did in the Express chapters. The idea is the injection, and the container is only the comfort. In a service with fifteen classes, doing it by hand is perfectly fine and easier to follow.</p>
<h3>What it costs, and a wrong belief</h3>
<p>What you lose is the straight line. In ordinary code, you click on <code>new MenuService()</code> and are there. With a container the connection is made at run time, and you search for the place where something is registered. When a class has nine wishes in its constructor, the container will meet them without a complaint, and nothing hurts. That is a danger. By hand, you would have noticed that the class does too much.</p>
<p>Many people think that dependency injection means decorators and a framework. It means that a class does not make its own tools. The opposite is one line inside a method, <code>const pool = new Pool()</code>, and no framework can help you if you write it. Then each object has its own pool, and the test cannot replace it.</p>
''', qa=True, qa_why='A small test that only starts the application finds every forgotten provider. It takes a second and belongs into every NestJS project.',
        kw=['dependency injection', 'container', 'inversion of control', 'constructor injection', 'UnknownDependenciesException', "Nest can't resolve dependencies", 'singleton', 'object graph', 'providers']),

    part('modules', '🧱', 'Modules: boxes with a door', '''
<p>In an office building every company has its own floor. On its floor it can do what it likes. It moves desks, repaints the walls and keeps odd things in the cupboards. For everybody else there is a reception. What you can ask for there is agreed, and what is behind it is nobody's business. If people from the third floor could walk into the kitchen of the fifth at any time, the fifth could never move its kitchen again without a complaint.</p>
<p>A <b>module</b> is such a floor. It is a class with the decorator <code>@Module</code> and a list of what belongs to it. Four lists are possible.</p>
<div class="tw"><table class="jt"><tr><th>List</th><th>What stands in it</th></tr>
<tr><td><code>controllers</code></td><td>the controllers of this module. Nest makes them and registers their routes</td></tr>
<tr><td><code>providers</code></td><td>the services and other things that the container makes for this module</td></tr>
<tr><td><code>exports</code></td><td>those providers that others may use, the reception</td></tr>
<tr><td><code>imports</code></td><td>other modules whose exports this module wants to use</td></tr></table></div>
<p>In an office you can knock and explain that it is urgent. A module does not discuss. What is not in <code>exports</code> does not exist for the outside.</p>
<h3>One lends, the other borrows</h3>
<p>Here the menu has a module of its own, and the orders use its prices. Read the two module files first. They are short, and they tell the whole story.</p>
[[modules]]
<p>Three dosas cost 360, so the controller of the orders did reach the service of the menu. Two lines made this possible, one on each side. <code>MenuModule</code> has <code>exports: [MenuService]</code>, and <code>OrdersModule</code> has <code>imports: [MenuModule]</code>. Notice what is imported. It is the module, never the service itself. The <code>import</code> at the top of the TypeScript file is a different thing with an unlucky name. It makes the name of the class known in this file. It does not make an object.</p>
<p>The app starts from <code>AppModule</code>, the root. Nest follows the imports from there, and it only finds what can be reached. A module that nobody imports does not exist, and its routes are silently missing. When a whole controller gives 404, look there first.</p>
<h3>Forget one of the two lines</h3>
<p>Now the same project without the word <code>exports</code>.</p>
[[noexport]]
<p>It is the message from the last lesson, and this time look at the module at the end of its first sentence. It says <code>OrdersModule</code>. That is the place where Nest has searched, and the cure lies in another file. The third point of the advice describes the situation. The service is a provider, but of a separate module, and the door is closed. Try all combinations of the switches here.</p>
<div class="viz" data-viz="ndmod"></div>
<h3>The cure that makes it worse</h3>
<p>Under time pressure there is a quick way to make the message go away. You simply write <code>MenuService</code> into the <code>providers</code> of the second module as well. The server starts and all looks good. This program counts the objects.</p>
[[twice]]
<p>In the first way there are two of them. Each module made its own. For a class without memory, you will not notice for a long time. For a class with a cache, a counter or a pool, it is a bug that is hard to find. A price is changed in one object, and the bills still use the other. The rule is short. Each provider stands in the <code>providers</code> of exactly one module, and the others import that module.</p>
<h3>How Nest searches</h3>
<p>When a class in a module has a wish, Nest looks in a fixed order. First it takes the providers of the same module. If the wish is found there, the search is over, even if an imported module has something with the same name. That is why the second entry in the program above wins without a word. Then come the exports of the imported modules, and at last those of the global ones. A module can also export a module that it has imported itself. Then its borrowers get both, which is useful for a small group of modules that always go together.</p>
<p>The search never goes in the other direction. <code>AppModule</code> imports <code>OrdersModule</code>, so it may use what the orders export. The orders cannot use what <code>AppModule</code> provides. Beginners often put a shared service into the root because it feels like the top of everything. But the root is not a sky above the others. It is only the last borrower. A shared thing needs a module of its own.</p>
<h3>How to cut a service into modules</h3>
<p>Cut along the subject. There is a module for the menu, one for orders and one for payments, and each holds its controller, its services and its tests. A module called services with all the services of the company in it is a cupboard and not a floor. A good sign is that you can say in one sentence what a module lends to others. Another is that most of its providers are not exported.</p>
<p>Some things are needed everywhere, such as the settings or the logger. For these there is <code>@Global()</code>. The exports of a global module are visible in all others without an import. It is convenient, and every use takes a little honesty away from the module files, because they no longer say what they need. Two or three global modules in a service are fine. Twenty mean that you have no modules.</p>
<h3>What it costs, and what it does not do</h3>
<p>Each module is another file, and in the beginning they feel like forms to fill in. For a service with one subject, a single <code>AppModule</code> is enough. Split it on the day when two people get in each other's way. Moving a few classes later takes an hour.</p>
<p>It is easy to believe that modules make a program safe from the inside. They only guard the container. Any file can still write an ordinary <code>import</code> and call <code>new MenuService()</code>. If two subjects use the same table in the database, they are tied together, whatever the module files say. The box is a help for people who want to keep order. For the larger question of when to cut a system into separate services, the System Design subject has a chapter on microservices. It is an optional read.</p>
''', qa=True, qa_why='If a whole group of routes answers 404 after a merge, a module has fallen out of the imports. A test that calls one route of each module catches this.',
        kw=['@Module', 'imports', 'exports', 'providers', 'controllers', 'AppModule', 'root module', '@Global', 'feature module', 'encapsulation', 'duplicate provider', 'modular monolith']),

    part('providers', '🎛️', 'Providers: a name, and a way to get the thing', '''
<p>In a hotel you dial 9 and say that you need a taxi. You do not know which company will come. Last year it was one, this year it is another, and at night it is a third. The number 9 has stayed the same, and so has what you get, a car that takes you to the station. The list behind the number lies at the reception, and somebody there can change it without telling the guests.</p>
<p>So far a wish in a constructor was always a class, and the container made an object of exactly this class. That is only the simplest case. In general a <b>provider</b> has two halves, a <b>token</b>, which is the number you dial, and a recipe for the thing that answers. When you write <code>providers: [MenuService]</code>, Nest reads it as <code>{ provide: MenuService, useClass: MenuService }</code>. The class is used as its own number. The hotel has one advantage here. A guest who dials a wrong number hears a voice. A wrong token stops the start of the program, and that is better.</p>
<h3>When a class is not enough</h3>
<p>Three things have no class that you could write into the constructor. The first is a plain value such as a tax rate. The second is an object that somebody else makes, for example the pool of <code>pg</code>. The third is an interface, when you want to choose between two classes. The next program has all three.</p>
[[custom]]
<p>Each name is a <code>Symbol</code>, a value that exists only once in the program, so two libraries can never use the same one by accident. In the constructor, <code>@Inject(PRINTER)</code> says which number to dial. The type behind it, <code>Printer</code>, is only for the compiler.</p>
<p>Now the recipes, one after another.</p>
<ul><li><b>useClass</b> makes an object of a class. Which class can be decided at the start. In the second run the variable <code>PAPER</code> was set, and the same <code>BillService</code> printed on paper. Not one letter in it was changed.</li>
<li><b>useValue</b> hands out something finished, here the number 5. Tests use this form all the time.</li>
<li><b>useFactory</b> calls a function. The list <code>inject</code> says what the function needs, and the values arrive in the same order. The function may be <code>async</code>, and then the whole start waits. In the output, the app was ready only after the 300 milliseconds. This is the right place for a connection to a database. When the first request arrives, the connection exists.</li>
<li><b>useExisting</b> gives a second name to something. It does not make a second object, and the last line of the output proves it. It helps when you rename a thing and old code still uses the old name.</li></ul>
<h3>Choosing a good token</h3>
<p>Three kinds of values can be a token. A class is the best one whenever there is a class, because the type and the name are the same thing and you need no <code>@Inject</code>. A <code>Symbol</code> fits for everything else. A plain text such as <code>"OLD_NAME"</code> works as well, but two packages may choose the same word, and then one silently replaces the other. Put the symbols into a small file of their own, for example <code>tokens.ts</code>, so that the module and the services can both import them without importing each other.</p>
<p>The compiler does not check that the token and the type belong together. If you write <code>@Inject(VAT) private readonly vat: string</code>, everything compiles, and at run time there is a number in it. This is the weak spot of the whole method, and it is one more reason to prefer classes. When you must use a token, keep the type next to it in the same file and give both nearly the same name.</p>
<p>A word about factories and mistakes. If the promise of a factory fails, the start fails, and that is what you want. A service without its database should not claim to be ready. But a factory that waits for ever keeps the start waiting for ever, without a message. Give every connection a time limit, as you did with the pool in {{ch:js-express-data}}.</p>
<h3>The interface that has no name</h3>
<p>What happens without <code>@Inject</code> follows from the lesson about decorators. The notes hold only <code>Object</code>.</p>
[[iface]]
<p>Nest does not know the word <code>Printer</code> and cannot say it. It only tells you that the wish at index 0 is empty. There is a class <code>ScreenPrinter</code> in the module, and it even says that it implements <code>Printer</code>. But this too is a note for the compiler, and nothing of it is left at run time. The advice in the message speaks about <code>import type</code>, which is the other common cause of an empty wish. The cure for an interface is a token and <code>@Inject</code>.</p>
<h3>A module with settings</h3>
<p>The last form builds on this. A module for mails needs the address of the sender, and it differs in every service. You could read it from the environment inside the module, but then nobody sees that it is needed. Instead the module gets a static method that takes the settings and returns the description of a module.</p>
[[dynamic]]
<p><code>MailModule.forRoot({...})</code> is an ordinary call of a function. It returns the same four lists that you know, plus the name of the module. Such a thing is called a <b>dynamic module</b>. The settings become a provider with a private token, and the service has it injected. The names <code>forRoot</code>, for the whole app, and <code>forFeature</code>, for one part, are only a habit, and nearly every package for Nest follows it. When you see <code>TypeOrmModule.forRoot</code> in a later chapter, you will know what is behind it.</p>
<h3>What it costs, and how much is too much</h3>
<p>Every token is a step away from code that you can click through. Before you make an interface, a token and two classes, ask if there will ever be a second class. A test does not need all that, because it can replace a class directly. Use the plain class until you have a real reason. The pool, the settings and the outside services that you pay for are good reasons. A <code>PriceService</code> with an interface that nobody else implements is a taxi number for a hotel with one car.</p>
<p>One belief is worth correcting, because it leads to odd code. People say that you must always depend on an interface and never on a class. The useful part of the rule is that your code should not know how the other thing works inside. A class with clear methods and private fields already gives you that. In TypeScript, a class can even be used like an interface, since anything with the same shape fits.</p>
''', kw=['custom provider', 'useClass', 'useValue', 'useFactory', 'useExisting', '@Inject', 'injection token', 'Symbol', 'async provider', 'dynamic module', 'forRoot', 'interface injection']),

    part('lifetimes', '⏳', 'How long a thing lives', '''
<p>A dentist has three kinds of tools. There is one big lamp for all patients of the day. Every room has its own stool, which stays there and is not carried around. And for every single patient a fresh cup is taken from the cupboard and thrown away afterwards. Nobody would buy a new lamp for each patient. And nobody would give two patients the same cup, although it would be cheaper.</p>
<p>Objects in the container have the same three kinds of lives, and the word for it is <b>scope</b>. The lamp is the <b>default</b>. One object is made at the start and shared by everybody. The stool is <b>transient</b>. Everybody who asks for it gets one of their own and keeps it. The cup is <b>request</b>. It is made for one request and thrown away with it. The comparison is honest in most ways, with one exception that will surprise you in a moment. In the container, the cup makes the lamp disposable as well.</p>
<h3>Count them</h3>
<p>This program counts how often each constructor runs. Two controllers share <code>Shared</code> and each has its <code>Own</code>. A third one uses something that belongs to a request.</p>
[[scope]]
<p>The first line shows the state before any visitor. <code>Shared</code> was made once and <code>Own</code> twice, once for each controller. Nothing with a request has been made. Then the first controller is called two times, and its numbers do not change. This is important and often misunderstood. Transient does not mean new for each call. It means new for each one who asks for it in a constructor, and a constructor runs once.</p>
<p>Then come two requests to the third controller. <code>PerRequest</code> counts 1 and 2, so each had its own. Now read the last line. <code>RequestController</code> and <code>Audit</code> were made twice as well, and neither of them said anything about its scope. They have to be. An object that is made once cannot hold something that is different for each request. So the scope climbs up to everybody who holds it, as far as the controller. If you put it on a logger that all services use, your entire application is built again for every request.</p>
<div class="viz" data-viz="ndscope"></div>
<h3>What this means for you</h3>
<p>Use the default for nearly everything. It is fast, and there is only one rule to obey. Never keep the data of a visitor in a field of such an object. <code>this.currentUser = user</code> in a shared service works on your laptop. On a busy day, two requests are in progress at the same time, one of them waits at an <code>await</code>, and it wakes up with the name of the other user in the field. Pass such things as arguments.</p>
<p>For the id of a request in every log line, people often reach for the request scope. You already know the better tool, <code>AsyncLocalStorage</code> from {{ch:js-express-ship}}. It gives each request its own pocket and leaves the objects alone. The request scope remains useful in rare cases, for example when each customer of your service has a separate database, and even there it is worth a second thought.</p>
<h3>Birth and death</h3>
<p>A constructor cannot wait, because <code>new</code> has no <code>await</code>. So a thing that must connect first needs a second moment. Nest calls certain methods if a class has them. They are named <b>lifecycle hooks</b>. In this run a real SIGTERM arrives in the middle of a request that takes 600 milliseconds.</p>
[[life]]
<p>At the start, the object exists first, then <code>onModuleInit</code> is awaited, and only then does the server listen. No request can arrive before the connection is there. At the end you see the clean shutdown of {{ch:js-express-ship}} again, and this time it was one line. <code>enableShutdownHooks()</code> makes Nest listen for the signals. Then <code>beforeApplicationShutdown</code> runs while requests are still in progress, so this is the place for turning the sign at the door. Then Nest closes the server and waits. The request is finished, and only after it comes <code>onApplicationShutdown</code>. That is the place for closing the pool.</p>
<p>Without the line, nothing of this happens, and no message says so. Nest leaves it off by default, because the listeners cost a little and tests start many apps in one process. Write it into every <code>main.ts</code>. On Windows a program cannot receive SIGTERM, but <code>Ctrl+C</code> works there and takes the same way. For objects with the scope of a request, the hooks are never called.</p>
<p>There are two more hooks for the start and the end that you will see in other code. <code>onApplicationBootstrap</code> runs when every module is ready, and <code>onModuleDestroy</code> runs first when the app closes. You rarely need them. For a test, it is important to know that <code>app.close()</code> runs the same hooks as a signal does. If a test run is finished and the program does not come back to the prompt, somebody forgot to close the app, and a pool is still open.</p>
<h3>What it costs, and a wrong belief</h3>
<p>The default costs nothing for each request. The request scope costs a new set of objects each time, and the more they hold, the more it is. It also makes tests harder, because you need a pretended request to get such an object. Hooks make the start longer, and for a service in the cloud that is started often, a slow connection in <code>onModuleInit</code> is felt by the first visitor.</p>
<p>In other languages and frameworks each request gets its own thread or its own objects, and people who come from there believe that a shared service must be dangerous. In Node.js your JavaScript runs one piece at a time, and nobody interrupts it in the middle of a line. A shared object is safe as long as it does not remember anything about a visitor between two <code>await</code>.</p>
''', qa=True, qa_why='Send two requests for different users at the same moment and compare the answers. Data that leaks between them points to a field in a shared service.',
        kw=['injection scope', 'Scope.DEFAULT', 'Scope.TRANSIENT', 'Scope.REQUEST', 'singleton', 'scope bubbles up', 'lifecycle hooks', 'onModuleInit', 'onApplicationShutdown', 'beforeApplicationShutdown', 'enableShutdownHooks', 'SIGTERM']),

    part('lab', '🧪', 'Hands on lab and assignments', '''
<p>Build the notes service again, this time with Nest. You know every piece of it already, so you can watch where the framework puts things. Plan about two hours.</p>
<div class="lab"><p><b>Lab: the notes API in NestJS.</b></p>
<ol><li>Make a project with <code>npx @nestjs/cli@12.1.0 new notes-nest</code>, or by hand with the files of this chapter. Start it and call it once.</li>
<li>Write a <code>DatabaseModule</code>. It provides the pool under a token with <code>useFactory</code>, exports it, and closes it in <code>onApplicationShutdown</code>.</li>
<li>Write a <code>NotesModule</code> with <code>NotesController</code>, <code>NotesService</code> and <code>NotesRepository</code>. Only the repository asks for the pool.</li>
<li>Take the SQL or the Drizzle calls from the chapter on Postgres. They do not change at all.</li>
<li>Throw <code>NotFoundException</code> for a missing note and <code>ConflictException</code> for a title that is taken.</li>
<li>Remove <code>DatabaseModule</code> from the imports on purpose, start, and read the message until you can explain every word. Then put it back.</li>
<li>Add <code>enableShutdownHooks()</code>, start a slow request and press <code>Ctrl+C</code>.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>A service turns rupees into euros and asks a bank for the rate. Test it without a network and without changing the service.
<details class="sol"><summary>Solution</summary>[[test]]<p><code>Test.createTestingModule</code> makes a small container that holds only what this test needs. <code>overrideProvider</code> then changes the recipe behind the name <code>RatesService</code>. <code>OrdersService</code> asks for the same class as always and gets the small object of the test. The real class throws an error when it is called, so if the replacement ever stops working, the tests turn red. A test here runs with <code>node --test</code> on the compiled files. A project from the official tool uses Vitest, and the part about the container is the same.</p></details></div>
<div><b class="lv">Hard</b>Orders ask the stock if a dish is left, and the stock asks the orders how many portions are already promised. The start fails. First explain the message, then repair the design. There are five portions, and three are promised.
<details class="sol"><summary>Solution</summary>[[circle]]<p>The files import each other in a circle. Node.js has to begin with one of them. <code>orders.service.js</code> needs <code>stock.service.js</code>, so that one is run first, and there the note about the constructor mentions <code>OrdersService</code>, which does not exist yet. The container was never asked. Nest offers a function <code>forwardRef</code> that can postpone such a wish, but the circle in the design stays. Better ask what both really need. It is one fact, the number of promised portions.</p>[[uncircle]]<p>The fact has a place of its own now, and the arrows point in one direction. Two more orders are accepted, and the sixth portion is refused. A circle between two classes nearly always means that a third one is hiding inside them.</p></details></div>
</div>
''', qa=True, qa_why='Replacing an outside service with a small object through the container is the standard way to test NestJS code.',
        kw=['lab', 'notes API', 'NestJS testing', 'Test.createTestingModule', 'overrideProvider', 'circular dependency', 'forwardRef', 'node:test', 'Vitest', 'assignments', 'solutions']),

    part('recap', '🧭', 'The chapter in one walk', '''
<p>You start the program, and <code>main.ts</code> gives the root module to Nest. Nest follows the imports from module to module and collects the names of all controllers and providers. For each of them it reads the notes that <code>tsc</code> has written because of the decorators, and learns what the constructor wants. Then the container builds, the smallest parts first, each one once. It waits for factories and for <code>onModuleInit</code>. If one wish cannot be met, the start stops and says whose it was. At last the paths on the controllers are handed to Express, and the server listens.</p>
<p>A request comes in. Express finds the route, Nest takes the pieces out of the request, and your method is called on a controller that has existed since the start. It asks a service, and what the service returns or throws becomes the answer.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td><code>Nest can't resolve dependencies of the X (?)</code></td><td>is the missing class in <code>providers</code>, exported, and its module imported by the module of X</td></tr>
<tr><td>the same, and the argument has no name or is called <code>Object</code> or <code>Function</code></td><td>an interface without <code>@Inject</code>, or an <code>import type</code></td></tr>
<tr><td><code>Cannot access 'X' before initialization</code></td><td>two files that import each other</td></tr>
<tr><td>a whole controller answers 404</td><td>its module is not imported by anybody, or the controller is not in the list</td></tr>
<tr><td>a change in one place is not seen in another</td><td>a provider that is listed in two modules</td></tr>
<tr><td>a visitor sees the data of another one</td><td>a field in a shared service that remembers a user</td></tr>
<tr><td>the hooks at the end never run</td><td><code>enableShutdownHooks()</code> is missing in <code>main.ts</code></td></tr></table></div>
<p>One hole is still open. A POST without a body gave a 500, and nobody asks who is calling. Nest has fixed places for checks, for guards and for errors, and the order of these places is the topic of the next chapter.</p>
''', kw=['recap', 'summary', 'NestJS errors', 'troubleshooting NestJS', 'request lifecycle']),
]

INFO = {'title': 'A kitchen with a plan', 'panels': [
    panel([['e', '🍽️'], ['t', '@Controller("menu")', {'b': 1, 'size': 11}]], 'The waiter', 'Knows HTTP, asks a service.', 'No logic in here.'),
    panel([['e', '📦'], ['t', 'constructor(menu: MenuService)', {'b': 1, 'size': 11}]], 'The master', 'Says what it needs.', 'The container makes it.'),
    panel([['e', '🧱'], ['t', 'imports / exports', {'b': 1, 'size': 11}]], 'The floor', 'One lends, one borrows.', 'Each provider in one module.'),
    panel([['e', '⏳'], ['t', 'enableShutdownHooks()', {'b': 1, 'size': 11}]], 'The lives', 'Made once, shared by all.', 'Hooks open and close.')],
    'remember': 'A decorator writes a note and Nest reads it. The container makes each provider once and hands it to every constructor that asks, a module shares only what it exports, and mistakes in the wiring stop the start.'}

REAL = [
    ['📦', 'NestJS 12, the packages', 'Version 12 ships its core packages as ES modules, and a new project made by the tool uses them by default. The <a href="https://docs.nestjs.com/migration-guide" target="_blank" rel="noopener">migration guide</a> says that old CommonJS projects can stay as they are.'],
    ['🧪', 'Test runners', 'New ESM projects from the official tool come with Vitest, and CommonJS projects with Jest. The testing package of Nest does not care which one you use, and this chapter used the one built into Node.js.'],
    ['🪟', 'Shutdown on Windows', 'The <a href="https://docs.nestjs.com/fundamentals/lifecycle-events" target="_blank" rel="noopener">page on lifecycle events</a> warns that SIGTERM never works on Windows. Ctrl+C does, so test the shutdown that way.'],
]

SAY = [
    say('top', 'Welcome', 'NestJS is a framework with an opinion. Each part says what it needs, and the framework builds and connects the parts.',
        'NestJS एक ऐसा framework है जिसकी अपनी राय है। हर हिस्सा बताता है कि उसे क्या चाहिए, और framework हिस्सों को बनाकर जोड़ता है।',
        'NestJS ಗೆ ತನ್ನದೇ ಅಭಿಪ್ರಾಯವಿದೆ. ಪ್ರತಿ ಭಾಗ ತನಗೆ ಬೇಕಾದದ್ದನ್ನು ಹೇಳುತ್ತದೆ, framework ಅವನ್ನು ಕಟ್ಟಿ ಜೋಡಿಸುತ್ತದೆ.',
        'NestJS ର ନିଜର ମତ ଅଛି। ପ୍ରତି ଅଂଶ କଣ ଦରକାର କହେ, framework ସେଗୁଡ଼ିକୁ ତିଆରି କରି ଯୋଡ଼େ।',
        'لدى NestJS رأي في كل شيء. كل جزء يقول ما يحتاجه، والإطار يبني الأجزاء ويربطها.',
        'NestJS ist ein Framework mit einer Meinung. Jeder Teil sagt, was er braucht, und das Framework baut und verbindet die Teile.'),
    say('why', 'Why', 'Express lets you decide everything. Nest gives every kitchen the same plan, so anybody can walk in and start.',
        'Express में सब कुछ आप तय करते हैं। Nest हर kitchen को एक ही plan देता है, ताकि कोई भी आकर काम शुरू कर सके।',
        'Express ನಲ್ಲಿ ಎಲ್ಲವನ್ನೂ ನೀವೇ ನಿರ್ಧರಿಸುತ್ತೀರಿ. Nest ಎಲ್ಲ kitchen ಗೂ ಒಂದೇ plan ಕೊಡುತ್ತದೆ.',
        'Express ରେ ସବୁ ଆପଣ ସ୍ଥିର କରନ୍ତି। Nest ସବୁ kitchen କୁ ସମାନ plan ଦିଏ।',
        'يترك لك Express كل القرارات. يعطي Nest كل مطبخ الخطة نفسها فيبدأ أي شخص العمل فوراً.',
        'Bei Express entscheidest du alles. Nest gibt jeder Küche denselben Plan, damit jeder sofort anfangen kann.'),
    say('setup', 'Setup', 'Let the official tool make a project, or install five packages by hand. Two settings for decorators must be on.',
        'Official tool से project बनाएँ या पाँच packages खुद install करें। Decorators की दो settings चालू होनी चाहिए।',
        'Official tool ನಿಂದ project ಮಾಡಿ ಅಥವಾ ಐದು packages ಅನ್ನು ಕೈಯಾರೆ install ಮಾಡಿ. Decorators ನ ಎರಡು settings ಬೇಕು.',
        'Official tool ରେ project କରନ୍ତୁ କିମ୍ବା ପାଞ୍ଚଟି package ନିଜେ install କରନ୍ତୁ। Decorators ର ଦୁଇଟି setting ଦରକାର।',
        'دع الأداة الرسمية تنشئ المشروع أو ثبّت خمس حزم يدوياً. يجب تفعيل إعدادين للمزخرفات.',
        'Lass das offizielle Werkzeug ein Projekt anlegen oder installiere fünf Pakete von Hand. Zwei Einstellungen für Dekoratoren müssen an sein.'),
    say('first', 'First service', 'The controller is the waiter and knows HTTP. The service is the cook and knows the work.',
        'Controller waiter है और HTTP जानता है। Service cook है और काम जानता है।',
        'Controller waiter, ಅದಕ್ಕೆ HTTP ಗೊತ್ತು. Service cook, ಅದಕ್ಕೆ ಕೆಲಸ ಗೊತ್ತು.',
        'Controller waiter, HTTP ଜାଣେ। Service cook, କାମ ଜାଣେ।',
        'المتحكم هو النادل ويعرف HTTP. الخدمة هي الطاهي وتعرف العمل.',
        'Der Controller ist der Kellner und kennt HTTP. Der Service ist der Koch und kennt die Arbeit.'),
    say('decorators', 'Decorators', 'A decorator is a label. It writes a note on a class, and Nest reads the note later.',
        'Decorator एक label है। वह class पर एक note लिखता है और Nest उसे बाद में पढ़ता है।',
        'Decorator ಒಂದು label. ಅದು class ಮೇಲೆ note ಬರೆಯುತ್ತದೆ, Nest ಅದನ್ನು ನಂತರ ಓದುತ್ತದೆ.',
        'Decorator ଗୋଟିଏ label। ଏହା class ଉପରେ note ଲେଖେ, Nest ପରେ ପଢ଼େ।',
        'المزخرف ملصق. يكتب ملاحظة على الصنف، ويقرأها Nest لاحقاً.',
        'Ein Dekorator ist ein Etikett. Er schreibt eine Notiz an eine Klasse, und Nest liest sie später.'),
    say('container', 'Container', 'The container makes the smallest parts first, each one once, and hands them to the constructors.',
        'Container सबसे छोटे हिस्से पहले बनाता है, हर एक को एक बार, और उन्हें constructors को देता है।',
        'Container ಚಿಕ್ಕ ಭಾಗಗಳನ್ನು ಮೊದಲು, ಪ್ರತಿಯೊಂದನ್ನು ಒಮ್ಮೆ ಮಾಡಿ constructors ಗೆ ಕೊಡುತ್ತದೆ.',
        'Container ଛୋଟ ଅଂଶ ପ୍ରଥମେ, ପ୍ରତ୍ୟେକକୁ ଥରେ ତିଆରି କରି constructors କୁ ଦିଏ।',
        'تصنع الحاوية أصغر الأجزاء أولاً، كل واحد مرة واحدة، وتسلمها إلى المنشئات.',
        'Der Container baut die kleinsten Teile zuerst, jedes einmal, und gibt sie an die Konstruktoren.'),
    say('modules', 'Modules', 'A module is a floor with a reception. Others can use only what it exports, and only if they import it.',
        'Module एक मंज़िल है जिसमें reception है। दूसरे केवल वही ले सकते हैं जो export हो, और तभी जब वे import करें।',
        'Module ಒಂದು ಮಹಡಿ, ಅದಕ್ಕೆ reception ಇದೆ. Export ಮಾಡಿದ್ದನ್ನು import ಮಾಡಿದವರು ಮಾತ್ರ ಬಳಸಬಹುದು.',
        'Module ଗୋଟିଏ ମହଲା, ସେଠାରେ reception ଅଛି। Export ହୋଇଥିବା ଜିନିଷ import କଲେ ହିଁ ମିଳେ।',
        'الوحدة طابق له مكتب استقبال. لا يستخدم الآخرون إلا ما تصدّره، وبعد أن يستوردوها.',
        'Ein Modul ist ein Stockwerk mit Empfang. Andere nutzen nur, was es exportiert, und nur, wenn sie es importieren.'),
    say('providers', 'Providers', 'A provider is a name and a recipe. Change the recipe, and nobody who uses the name has to change.',
        'Provider एक नाम और एक recipe है। Recipe बदलें, तो नाम इस्तेमाल करने वालों को कुछ बदलना नहीं पड़ता।',
        'Provider ಎಂದರೆ ಒಂದು ಹೆಸರು ಮತ್ತು ಒಂದು recipe. Recipe ಬದಲಿಸಿದರೆ ಹೆಸರು ಬಳಸುವವರು ಬದಲಾಗಬೇಕಿಲ್ಲ.',
        'Provider ଗୋଟିଏ ନାମ ଓ ଗୋଟିଏ recipe। Recipe ବଦଳିଲେ ନାମ ବ୍ୟବହାରକାରୀ ବଦଳିବା ଦରକାର ନାହିଁ।',
        'المزوّد اسم ووصفة. غيّر الوصفة ولن يحتاج مستخدمو الاسم إلى أي تغيير.',
        'Ein Provider ist ein Name und ein Rezept. Ändere das Rezept, und niemand, der den Namen nutzt, muss sich ändern.'),
    say('lifetimes', 'Lifetimes', 'Most objects are made once and shared. An object for each request makes everybody who holds it new as well.',
        'ज़्यादातर objects एक बार बनते हैं और साझा होते हैं। Request वाला object अपने धारकों को भी हर बार नया बनाता है।',
        'ಹೆಚ್ಚಿನ objects ಒಮ್ಮೆ ಮಾಡಿ ಹಂಚಲಾಗುತ್ತದೆ. Request ಗೆ ಮಾಡಿದ object ಅದನ್ನು ಹಿಡಿದವರನ್ನೂ ಹೊಸದಾಗಿ ಮಾಡುತ್ತದೆ.',
        'ଅଧିକାଂଶ object ଥରେ ତିଆରି ହୋଇ ବଣ୍ଟା ଯାଏ। Request ପାଇଁ object ତାକୁ ଧରିଥିବା ସମସ୍ତଙ୍କୁ ବି ନୂଆ କରେ।',
        'تُصنع معظم الكائنات مرة واحدة وتُشارك. الكائن الخاص بكل طلب يجعل كل من يحمله جديداً أيضاً.',
        'Die meisten Objekte entstehen einmal und werden geteilt. Ein Objekt pro Anfrage macht auch jeden neu, der es hält.'),
    say('lab', 'Lab', 'Build the notes API again with Nest, test it without a network, and take a circle apart.',
        'Notes API को Nest से फिर बनाएँ, बिना network के test करें, और एक circle को सुलझाएँ।',
        'Notes API ಅನ್ನು Nest ನಲ್ಲಿ ಮತ್ತೆ ಕಟ್ಟಿ, network ಇಲ್ಲದೆ test ಮಾಡಿ, ಒಂದು circle ಬಿಡಿಸಿ.',
        'Notes API କୁ Nest ରେ ପୁଣି ତିଆରି କରନ୍ତୁ, network ବିନା test କରନ୍ତୁ, circle ଖୋଲନ୍ତୁ।',
        'ابنِ واجهة الملاحظات من جديد باستخدام Nest، واختبرها دون شبكة، وفكّ حلقة بين خدمتين.',
        'Baue die Notizen-API noch einmal mit Nest, teste sie ohne Netz und löse einen Kreis auf.'),
    say('recap', 'Recap', 'Notes are read, parts are built once, doors are respected, and a mistake in the wiring stops the start.',
        'Notes पढ़े जाते हैं, हिस्से एक बार बनते हैं, और wiring की गलती शुरुआत को रोक देती है।',
        'Notes ಓದಲಾಗುತ್ತದೆ, ಭಾಗಗಳನ್ನು ಒಮ್ಮೆ ಕಟ್ಟಲಾಗುತ್ತದೆ, wiring ತಪ್ಪು start ಅನ್ನು ನಿಲ್ಲಿಸುತ್ತದೆ.',
        'Notes ପଢ଼ାଯାଏ, ଅଂଶ ଥରେ ତିଆରି ହୁଏ, wiring ଭୁଲ start କୁ ଅଟକାଏ।',
        'تُقرأ الملاحظات، وتُبنى الأجزاء مرة واحدة، ويوقف أي خطأ في الربط بدء التشغيل.',
        'Notizen werden gelesen, Teile einmal gebaut, und ein Fehler in der Verdrahtung stoppt den Start.'),
    say('practice', 'Hands-on', 'Practise the order of building, the doors of modules and the counting of objects.',
        'बनाने का क्रम, modules के दरवाज़े और objects की गिनती का अभ्यास करें।',
        'ಕಟ್ಟುವ ಕ್ರಮ, modules ಬಾಗಿಲು ಮತ್ತು objects ಎಣಿಕೆ ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'ତିଆରିର କ୍ରମ, modules ର ଦ୍ୱାର ଓ objects ଗଣନା ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرّب على ترتيب البناء وأبواب الوحدات وعدّ الكائنات.',
        'Übe die Reihenfolge des Bauens, die Türen der Module und das Zählen der Objekte.'),
]

QUIZ = spread([
    quiz('e', 'What is the job of a controller in Nest?', ['It takes the HTTP request apart and calls a service', 'It makes the objects of all classes', 'It stores data in Postgres', 'It compiles TypeScript'], 0, 'The waiter.', 'Making objects is the job of the container, storing data that of a repository, and compiling that of tsc.'),
    quiz('e', 'Who calls <code>new MenuService()</code> in a normal Nest app?', ['The container', 'The controller', 'main.ts', 'Nobody, services are not objects'], 0, 'Search the four files for the word new.', 'The controller only says in its constructor that it needs one. The container makes it and hands it over.'),
    quiz('e', 'Which status does Nest send for a successful POST if you say nothing?', ['201', '200', '204', '202'], 0, 'It assumes that something was created.', 'GET gives 200. With @HttpCode you choose another one.'),
    quiz('m', 'What does <code>@Get(":id")</code> do at the moment the file is loaded?', ['It writes a note on the method', 'It registers the route in Express', 'It starts the server', 'It checks the id'], 0, 'A label on a box.', 'The route is registered later, when Nest reads the notes. If the controller is in no module, nobody ever reads them.'),
    quiz('m', 'Why can Node.js not run a Nest project directly from the .ts files?', ['Decorators and the notes about types need a real translation step', 'Node.js cannot read .ts files at all', 'Nest works only in browsers', 'The files are too large'], 0, 'Removing types is not enough.', 'Node.js 26 can remove types and run simple .ts files. A decorator is code and not a type, and the types of the constructor must be written down by tsc.'),
    quiz('m', 'The start fails with <code>Nest can\'t resolve dependencies of the OrdersController (?)</code>. MenuService is a provider of MenuModule, which is imported. What is missing?', ['<code>exports: [MenuService]</code> in MenuModule', '<code>new MenuService()</code> in the controller', 'An <code>import type</code> line', 'A second entry of MenuService in OrdersModule'], 0, 'Is the door open?', 'A provider is private until it is exported. A second entry would silence the message and make a second object, which is worse.'),
    quiz('m', 'MenuService stands in the <code>providers</code> of two modules. What happens?', ['The app starts and there are two objects', 'The app does not start', 'The second entry is ignored', 'Both modules share one object'], 0, 'Each module makes its own.', 'No error appears, and that makes it dangerous. A cache or a counter then exists twice. Sharing needs exports and imports.'),
    quiz('m', 'A constructor asks for an interface <code>Printer</code>. Why does the start fail?', ['Interfaces are gone at run time, so there is no name to look for', 'Interfaces must be exported', 'Nest allows only one interface', 'Printer is a reserved word'], 0, 'What did the notes say?', 'tsc can only write Object. Use a token such as a Symbol, and @Inject with it.'),
    quiz('h', 'A provider with <code>useFactory</code> returns a promise that needs 300 ms. When does the server start to listen?', ['After the promise is fulfilled', 'At once, and the first requests wait', 'At once, and the value is undefined for 300 ms', 'Never, factories must not be async'], 0, 'The start waits.', 'This is why connections belong into factories or into onModuleInit. When the first request arrives, they exist.'),
    quiz('h', 'A service is TRANSIENT, and two controllers ask for it. 100 requests arrive. How many objects of the service are made?', ['2', '100', '1', '200'], 0, 'Who asks in a constructor, and how often does it run?', 'One for each controller, made at the start. A new one for each request would be the scope REQUEST, and a single one the default.'),
    quiz('h', 'You give a logger the scope REQUEST, and every service uses this logger. What is the effect?', ['All services and controllers are built again for every request', 'Only the logger is built again', 'The logger is made once', 'The app does not start'], 0, 'It climbs up.', 'Whoever holds something that changes for each request must be new as well. AsyncLocalStorage gives you the request id without this price.'),
    quiz('x', 'A shared service does <code>this.user = user</code>, waits for the database and then reads <code>this.user</code>. What can go wrong?', ['Another request may have changed the field during the wait', 'Nothing, Node.js runs one thing at a time', 'The field is deleted after the wait', 'Nest makes a copy for each request'], 0, 'What happens at an await?', 'Node.js runs one piece at a time, but at an await another request gets its turn. Both use the same object. Pass the user as an argument.'),
    quiz('x', 'Two services in two files need each other. The start ends with <code>Cannot access \'OrdersService\' before initialization</code>. Which repair is the best?', ['Move the fact that both need into a third service', 'Put both names into exports', 'Use import type in one of the files', 'Give both the scope REQUEST'], 0, 'What do they really want from each other?', 'The error comes from the files, before the container starts, so exports and scopes do not matter. With import type the notes lose the class, and the next error follows.'),
])

CALC = [
    calc('e', 'A controller has the path <code>shop</code> and 5 methods, and a second one has the path <code>users</code> and 3 methods. Each method has one route decorator. How many lines with "Mapped" does the start write?', '8', 'One line for each route.', ['<span class="eq">5 + 3 = 8</span>']),
    calc('e', 'A route returns the price of 3 dosas at 120 rupees each, with 5 percent tax on top. What is the result?', '378', 'First the sum, then the tax.', ['<span class="eq">3 × 120 = 360</span>', '<span class="eq">360 × 1.05 = 378</span>']),
    calc('m', 'A service with the default scope is used by 6 controllers. 1,000 requests arrive. How many objects of the service are made?', '1', 'Made at the start, shared by all.', ['It does not depend on the controllers or on the requests, so the answer is 1.']),
    calc('m', 'A TRANSIENT helper is wished for by 4 services and by 3 controllers, all with the default scope. How many helpers are made at the start?', '7', 'One for each constructor that asks.', ['<span class="eq">4 + 3 = 7</span>']),
    calc('h', 'A REQUEST provider is held by a service, and the service by a controller. How many objects are made for 50 requests to this controller, counting all three classes?', '150', 'The scope climbs up to the controller.', ['Each request makes one provider, one service and one controller.', '<span class="eq">50 × 3 = 150</span>']),
    calc('h', 'Two async factories do not need each other and take 300 ms and 200 ms. A third one needs both and takes 100 ms. Nest starts factories that do not need each other side by side. How many milliseconds pass until the third is ready?', '400', 'The slower of the first two, then the third.', ['<span class="eq">max(300, 200) = 300</span>', '<span class="eq">300 + 100 = 400</span>']),
    calc('x', 'Class A needs B and C. B needs D. C needs D and E. D and E need nothing. How many times is <code>new</code> called by a container that makes each class once, and how many times by code that makes every part afresh? Give the second number minus the first.', '1', 'Count D twice in the second case.', ['Once each: A, B, C, D, E are 5.', 'Afresh: A, B, D, C, D, E are 6.', '<span class="eq">6 − 5 = 1</span>']),
]

EX = [
    ex('route', 'e', 'Join the paths', '<p>Write <code>fullPath(controller, method)</code>. It joins the path of a controller and the path of a method into one address, as Nest does in its log. The result starts with one slash, has no double slashes and no slash at the end. Both parts can be empty.</p>',
       'function fullPath(controller, method) {\n  \n}\n',
       [('fullPath("menu", ":id")', '/menu/:id'), ('fullPath("menu", "")', '/menu'), ('fullPath("/menu/", "/today/")', '/menu/today'), ('fullPath("", "")', '/'), ('fullPath("", "health")', '/health')],
       'function fullPath(controller, method) {\n  const parts = [controller, method].flatMap(p => p.split("/")).filter(Boolean);\n  return "/" + parts.join("/");\n}',
       hint='Split both at the slash, throw away empty pieces and join the rest.', why='This is the small step between two notes and one line that says Mapped.'),
    ex('order', 'm', 'In which order are they made', '<p>Write <code>buildOrder(needs, wanted)</code>. <code>needs</code> is an object such as <code>{ Menu: ["Price"], Price: [] }</code>. Return the names in the order in which a container makes them. Each name appears once, and parts come in the order in which the constructor lists them.</p>',
       'function buildOrder(needs, wanted) {\n  \n}\n',
       [('buildOrder({ Menu: ["Price"], Price: [] }, "Menu")', ['Price', 'Menu']),
        ('buildOrder({ Orders: ["Menu", "Price", "Log"], Menu: ["Price"], Price: [], Log: [] }, "Orders")', ['Price', 'Menu', 'Log', 'Orders']),
        ('buildOrder({ A: [], B: ["A"] }, "A")', ['A'])],
       'function buildOrder(needs, wanted) {\n  const made = [];\n  const make = name => {\n    if (made.includes(name)) return;\n    for (const part of needs[name]) make(part);\n    made.push(name);\n  };\n  make(wanted);\n  return made;\n}',
       hint='A function that calls itself for every part first, and then adds its own name.', why='This is the heart of every container. The rest is comfort.'),
    ex('door', 'h', 'May this module use it', '<p>Write <code>canUse(modules, from, provider)</code>. <code>modules</code> maps a name to <code>{ providers, exports, imports, global }</code>. A list can be missing. Return the name of the module whose provider is used, or <code>null</code>. A module looks at its own providers first, then at the exports of the modules it imports, in that order, and then at the exports of global modules.</p>',
       'function canUse(modules, from, provider) {\n  \n}\n',
       [('canUse({ menu: { providers: ["Menu"], exports: ["Menu"] }, orders: { imports: ["menu"] } }, "orders", "Menu")', 'menu'),
        ('canUse({ menu: { providers: ["Menu"] }, orders: { imports: ["menu"] } }, "orders", "Menu")', None),
        ('canUse({ menu: { providers: ["Menu"], exports: ["Menu"] }, orders: {} }, "orders", "Menu")', None),
        ('canUse({ log: { providers: ["Log"], exports: ["Log"], global: true }, orders: {} }, "orders", "Log")', 'log'),
        ('canUse({ menu: { providers: ["Menu"], exports: ["Menu"] }, orders: { imports: ["menu"], providers: ["Menu"] } }, "orders", "Menu")', 'orders')],
       'function canUse(modules, from, provider) {\n  const me = modules[from];\n  if (me.providers?.includes(provider)) return from;\n  const globals = Object.keys(modules).filter(name => modules[name].global);\n  for (const name of [...(me.imports ?? []), ...globals]) {\n    if (modules[name].exports?.includes(provider)) return name;\n  }\n  return null;\n}',
       hint='Three places, one after another. Use <code>?.includes</code> for the lists that can be missing.', why='When you can write this rule, you can also explain every message that begins with Nest can\'t resolve dependencies.'),
    ex('climb', 'x', 'How far does the scope climb', '<p>Write <code>perRequest(needs, requestScoped)</code>. <code>needs</code> maps each class to the classes it needs, and <code>requestScoped</code> lists the classes that you marked with the scope REQUEST. Return the sorted names of all classes that are made anew for each request.</p>',
       'function perRequest(needs, requestScoped) {\n  \n}\n',
       [('perRequest({ Ctl: ["Svc"], Svc: ["Req"], Req: [], Other: [] }, ["Req"])', ['Ctl', 'Req', 'Svc']),
        ('perRequest({ A: ["B"], B: [] }, [])', []),
        ('perRequest({ A: ["Log"], B: ["Log"], C: ["Db"], Log: [], Db: [] }, ["Log"])', ['A', 'B', 'Log'])],
       'function perRequest(needs, requestScoped) {\n  const fresh = new Set(requestScoped);\n  let grew = true;\n  while (grew) {\n    grew = false;\n    for (const [name, parts] of Object.entries(needs)) {\n      if (!fresh.has(name) && parts.some(p => fresh.has(p))) { fresh.add(name); grew = true; }\n    }\n  }\n  return [...fresh].sort();\n}',
       hint='Go over all classes again and again, until a round adds nothing.', why='One word on a logger can rebuild half of an application for each request. With this function you see it before you do it.'),
]

T = {
    'slug': 'nest-start', 'title': 'NestJS 12 from the start: controllers, dependency injection, modules and lifetimes', 'short': 'NestJS from the start', 'emoji': '🐈',
    'module': MODULE, 'minutes': 75, 'css': ['spring.css'], 'widgets': ['nodeviz.js'], 'added': '2026-12-25',
    'lead': 'Express lets you decide everything. NestJS decides a great deal for you, so that ten services by ten people look alike. This chapter builds a first service, then opens the lid. You see what a decorator really writes, build a container of your own in twenty lines, put services into modules with a door, replace a bank in a test, and count how long each object lives. Every program was compiled with tsc and run, and the error messages are the real ones.',
    'desc': 'NestJS 12 for beginners: controllers, routes, ParseIntPipe and NotFoundException, decorators and design:paramtypes metadata, tsc with emitDecoratorMetadata, dependency injection and the container, Nest can\'t resolve dependencies explained, modules with imports and exports, @Global, custom providers with useClass, useValue, useFactory and useExisting, injection tokens, dynamic modules with forRoot, default, transient and request scope, lifecycle hooks and enableShutdownHooks, testing with overrideProvider, circular dependencies.',
    'summary': 'A menu service in four files, the output of tsc for one decorated class, a container in twenty lines, the real message for a forgotten provider and a missing export, one service listed twice, four kinds of providers, a dynamic module, object counts for three scopes, lifecycle hooks with a real SIGTERM, a test with a replaced bank and a circle taken apart.',
    'keywords': ['NestJS', 'NestJS 12', 'dependency injection', 'controller', 'provider', 'module', 'decorator', 'metadata', 'container', 'useFactory', 'injection scope', 'lifecycle hooks', 'dynamic module', 'overrideProvider', 'circular dependency'],
    'qa_intro': 'The container is what makes NestJS easy to test. The parts on the container, the modules and the lab show how to replace an outside service, how to catch wiring mistakes with one start test, and how to find data that leaks between users.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
