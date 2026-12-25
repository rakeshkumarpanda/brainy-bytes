# Chapter: the NestJS request pipeline. Middleware, guards, pipes, interceptors, exception filters, and the order of the
# three levels. Every program is compiled with tsc and run. Widgets: assets/nodeviz2.js (ndpipe, ndlevel, ndonion, ndfilter).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}
CALL = r'''
export async function call(method, path, { body, headers = {} } = {}) {
  const res = await fetch(process.env.BASE + path, {
    method,
    headers: body === undefined ? headers : { "content-type": "application/json", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  console.log(`${method} ${path}`.padEnd(24), res.status, await res.text());
  return res;
}
'''
CODES['tour'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";
import { TrailFilter, TrailGuard, TrailInterceptor, TrailPipe } from "./stations.js";

const app = await NestFactory.create(AppModule, { logger: false });
app.useGlobalGuards(new TrailGuard());
app.useGlobalInterceptors(new TrailInterceptor());
app.useGlobalPipes(new TrailPipe());
app.useGlobalFilters(new TrailFilter());
await app.listen(Number(process.env.PORT ?? 3000));
''', 'src/stations.ts': r'''
import { ArgumentsHost, CallHandler, CanActivate, Catch, ExceptionFilter, ExecutionContext, HttpException,
  Injectable, NestInterceptor, NestMiddleware, ParseIntPipe, PipeTransform } from "@nestjs/common";
import type { NextFunction, Request, Response } from "express";
import { tap } from "rxjs";

const trails = new WeakMap<Request, string[]>();                 // one list of stamps for each request
export const stamp = (req: Request, text: string) => trails.get(req)?.push(text);

@Injectable()
export class TrailMiddleware implements NestMiddleware {
  use(req: Request, res: Response, next: NextFunction) {
    trails.set(req, ["middleware"]);
    res.on("finish", () => console.log(req.method, req.originalUrl, res.statusCode + ":", trails.get(req)!.join(" > ")));
    next();
  }
}

export class TrailGuard implements CanActivate {
  canActivate(ctx: ExecutionContext) {
    const req = ctx.switchToHttp().getRequest<Request>();
    stamp(req, "guard");
    return req.headers["x-guest"] !== "banned";                  // false means 403
  }
}

export class TrailInterceptor implements NestInterceptor {
  intercept(ctx: ExecutionContext, next: CallHandler) {
    const req = ctx.switchToHttp().getRequest<Request>();
    stamp(req, "interceptor in");
    return next.handle().pipe(tap(() => stamp(req, "interceptor out")));
  }
}

export class TrailPipe implements PipeTransform {
  transform(value: unknown) { console.log("  the pipe holds", value); return value; }
}

@Catch()
export class TrailFilter implements ExceptionFilter {
  catch(err: unknown, host: ArgumentsHost) {
    const http = host.switchToHttp(), status = err instanceof HttpException ? err.getStatus() : 500;
    stamp(http.getRequest(), "filter");
    http.getResponse<Response>().status(status).json({ status, error: (err as Error).message });
  }
}
''', 'src/app.module.ts': r'''
import { Controller, Get, MiddlewareConsumer, Module, NestModule, Param, ParseIntPipe, Req } from "@nestjs/common";
import type { Request } from "express";
import { stamp, TrailMiddleware } from "./stations.js";

@Controller("menu")
class MenuController {
  @Get(":id")
  one(@Param("id", ParseIntPipe) id: number, @Req() req: Request) {
    stamp(req, "handler");
    if (id === 13) throw new Error("the stove is broken");
    return { id, name: "Masala dosa" };
  }
}

@Module({ controllers: [MenuController] })
export class AppModule implements NestModule {
  configure(consumer: MiddlewareConsumer) { consumer.apply(TrailMiddleware).forRoutes("{*all}"); }
}
''', 'http.mjs': CALL, 'client.mjs': r'''
import { call } from "./http.mjs";
await call("GET", "/menu/1");
await call("GET", "/menu/1", { headers: { "x-guest": "banned" } });
await call("GET", "/menu/abc");
await call("GET", "/menu/13");
await call("GET", "/nothing");
'''}, 'Five requests and the stamps they collect', client='node client.mjs', log=True)

CODES['levels'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { ArgumentMetadata, CallHandler, CanActivate, Catch, Controller, ExceptionFilter, Get, Injectable, Module, NestInterceptor,
  Param, PipeTransform, Query, UseFilters, UseGuards, UseInterceptors, UsePipes } from "@nestjs/common";
import { tap } from "rxjs";

const seen: string[] = [];
const guard = (n: string): CanActivate => ({ canActivate: () => !!seen.push(`guard ${n}`) });
const wrap = (n: string): NestInterceptor => ({ intercept: (_c, next: CallHandler) => {
  seen.push(`in ${n}`); return next.handle().pipe(tap(() => { seen.push(`out ${n}`); })); } });
const pipe = (n: string): PipeTransform => ({ transform: (v: unknown, m: ArgumentMetadata) => { seen.push(`pipe ${n}(${m.data})`); return v; } });
const filter = (n: string): ExceptionFilter => {
  @Catch() class F implements ExceptionFilter { catch(e: Error, h: any) { seen.push(`filter ${n}`); h.switchToHttp().getResponse().status(500).json({ by: n }); } }
  return new F();
};

@Controller("menu")
@UseGuards(guard("controller")) @UseInterceptors(wrap("controller")) @UsePipes(pipe("controller")) @UseFilters(filter("controller"))
class MenuController {
  @Get(":id")
  @UseGuards(guard("route")) @UseInterceptors(wrap("route")) @UsePipes(pipe("route")) @UseFilters(filter("route"))
  one(@Param("id", pipe("value")) id: string, @Query("lang") lang: string) {
    seen.push("HANDLER");
    if (id === "13") throw new Error("broken");
    return id;
  }
  @Get() all() { throw new Error("broken"); }
}
@Module({ controllers: [MenuController] }) class AppModule {}

const app = await NestFactory.create(AppModule, { logger: false });
app.useGlobalGuards(guard("global")).useGlobalInterceptors(wrap("global")).useGlobalPipes(pipe("global")).useGlobalFilters(filter("global"));
await app.listen(0);
for (const path of ["/menu/1?lang=en", "/menu/13", "/menu", "/nothing"]) {
  seen.length = 0;
  const res = await fetch((await app.getUrl()).replace("[::1]", "localhost") + path);
  console.log(`GET ${path} ${res.status}\n  ` + seen.join("\n  "));
}
await app.close();
'''}, 'One of each kind at each level')
MAIN = r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule);
await app.listen(Number(process.env.PORT ?? 3000));
'''
CODES['mw'] = nest({'src/request-id.middleware.ts': r'''
import { Injectable, NestMiddleware } from "@nestjs/common";
import { AsyncLocalStorage } from "node:async_hooks";
import type { NextFunction, Request, Response } from "express";

@Injectable()
export class RequestContext {                                    // the pocket of one request
  private readonly store = new AsyncLocalStorage<{ id: string }>();
  run(id: string, fn: () => void) { this.store.run({ id }, fn); }
  get id() { return this.store.getStore()?.id ?? "none"; }
}

@Injectable()
export class RequestIdMiddleware implements NestMiddleware {
  private count = 0;
  constructor(private readonly context: RequestContext) {}       // a class can have wishes, a plain function cannot

  use(req: Request, res: Response, next: NextFunction) {
    const id = `req-${++this.count}`;                            // short numbers for the page, in real life randomUUID()
    res.setHeader("x-request-id", id);
    this.context.run(id, next);
  }
}
''', 'src/app.module.ts': r'''
import { Controller, Get, MiddlewareConsumer, Module, NestModule, RequestMethod } from "@nestjs/common";
import type { NextFunction, Request, Response } from "express";
import { RequestContext, RequestIdMiddleware } from "./request-id.middleware.js";

const noStore = (req: Request, res: Response, next: NextFunction) => { res.setHeader("cache-control", "no-store"); next(); };

@Controller("menu")
class MenuController {
  constructor(private readonly context: RequestContext) {}
  @Get() list() { return { seenBy: this.context.id }; }
  @Get("photos") photos() { return { seenBy: this.context.id }; }
}
@Controller("health")
class HealthController {
  constructor(private readonly context: RequestContext) {}
  @Get() ok() { return { seenBy: this.context.id }; }
}

@Module({ controllers: [MenuController, HealthController], providers: [RequestContext] })
export class AppModule implements NestModule {
  configure(consumer: MiddlewareConsumer) {
    consumer.apply(RequestIdMiddleware).exclude("health").forRoutes("{*all}");
    consumer.apply(noStore).exclude({ path: "menu/photos", method: RequestMethod.GET }).forRoutes(MenuController);
  }
}
''','src/main.ts':MAIN, 'client.mjs': r'''
for (const path of ["/menu", "/menu/photos", "/health", "/nothing"]) {
  const res = await fetch(process.env.BASE + path);
  const [id, cache] = ["x-request-id", "cache-control"].map(h => res.headers.get(h) ?? "-");
  console.log(path.padEnd(13), res.status, `id ${id}`.padEnd(9), `cache-control ${cache}`.padEnd(23), res.ok ? await res.text() : "");
}
'''}, 'A request id for all, no-store for some', client='node client.mjs', show=['src/request-id.middleware.ts','src/app.module.ts','client.mjs'])

GUARD = r'''
import { CanActivate, ExecutionContext, Injectable, UnauthorizedException } from "@nestjs/common";
import { Reflector } from "@nestjs/core";
import type { Request } from "express";
import { KeysService } from "./keys.service.js";

export const Public = Reflector.createDecorator<boolean>({ transform: () => true });

@Injectable()
export class StaffGuard implements CanActivate {
  constructor(private readonly reflector: Reflector, private readonly keys: KeysService) {}

  canActivate(context: ExecutionContext): boolean {
    const open = this.reflector.getAllAndOverride(Public, [context.getHandler(), context.getClass()]);
    if (open) return true;
    const req = context.switchToHttp().getRequest<Request & { staff?: string }>();
    const name = this.keys.ownerOf(req.header("x-staff-key"));
    if (!name) throw new UnauthorizedException("A staff key is needed");
    req.staff = name;                                            // a note for the handler
    return true;
  }
}
'''
KEYS = r'''
import { Injectable } from "@nestjs/common";
import { createHash } from "node:crypto";

const hash = (text: string) => createHash("sha256").update(text).digest("hex");

@Injectable()
export class KeysService {                                       // keeps hashes only, never the keys
  private readonly owners = new Map([[hash("asha-7Kq2mXw9"), "Asha"], [hash("ravi-4TzP8nLc"), "Ravi"]]);
  ownerOf(key = "") { return this.owners.get(hash(key)); }
}
'''
GAPP = r'''
import { Controller, createParamDecorator, Delete, ExecutionContext, Get, Module, Param, ParseIntPipe } from "@nestjs/common";
import { APP_GUARD } from "@nestjs/core";
import { KeysService } from "./keys.service.js";
import { Public, StaffGuard } from "./staff.guard.js";

const Staff = createParamDecorator((_: unknown, context: ExecutionContext) => context.switchToHttp().getRequest().staff);

@Controller("menu")
class MenuController {
  @Public() @Get()
  list() { return ["Masala dosa", "Idli"]; }

  @Delete(":id")                                                 // nothing written here, so it is closed
  remove(@Param("id", ParseIntPipe) id: number, @Staff() name: string) { return { removed: id, by: name }; }
}

@Module({
  controllers: [MenuController],
  providers: [KeysService, { provide: APP_GUARD, useClass: StaffGuard }],
})
export class AppModule {}
'''
CODES['guard'] = nest({'src/staff.guard.ts':GUARD,'src/keys.service.ts':KEYS,'src/app.module.ts':GAPP,'src/main.ts':MAIN,'http.mjs':CALL,'client.mjs': r'''
import { call } from "./http.mjs";
await call("GET", "/menu");
await call("DELETE", "/menu/2");
await call("DELETE", "/menu/2", { headers: { "x-staff-key": "guess" } });
await call("DELETE", "/menu/2", { headers: { "x-staff-key": "asha-7Kq2mXw9" } });
await call("DELETE", "/menu/abc");
await call("DELETE", "/nothing");
'''}, 'A guard for the whole app and a sign for open doors', client='node client.mjs', show=['src/staff.guard.ts','src/keys.service.ts','src/app.module.ts','client.mjs'])

CODES['guard']['notes'] = {'src/staff.guard.ts': [
    ('Reflector.createDecorator', 'Makes the sign. The transform turns the empty brackets of @Public() into true.'),
    ('getAllAndOverride', 'Looks at the method first and then at the class.'),
    ('if (!name) throw', '401 and not false, because false would become 403.')],
    'src/app.module.ts': [
    ('@Public() @Get()', 'The only open door in this app.'),
    ('provide: APP_GUARD', 'The container builds the guard, so its two wishes are met.')]}

CODES['wrap'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { CallHandler, Controller, ExecutionContext, Get, Injectable, Module, NestInterceptor, NotFoundException, UseInterceptors } from "@nestjs/common";
import { catchError, map, tap, throwError } from "rxjs";

@Injectable()
class TimingInterceptor implements NestInterceptor {
  intercept(context: ExecutionContext, next: CallHandler) {
    const name = `${context.getClass().name}.${context.getHandler().name}`, start = performance.now();
    const done = (how: string) => console.log(`${name} ${how} after about ${Math.round((performance.now() - start) / 100) * 100} ms`);
    return next.handle().pipe(
      tap(() => done("ok")),
      catchError(err => { done(`failed (${err.message})`); return throwError(() => err); }),   // look, then pass it on
    );
  }
}

@Injectable()
class EnvelopeInterceptor implements NestInterceptor {
  intercept(_: ExecutionContext, next: CallHandler) {
    return next.handle().pipe(map(data => ({ data, count: Array.isArray(data) ? data.length : 1 })));
  }
}

@Controller("menu")
@UseInterceptors(TimingInterceptor, EnvelopeInterceptor)
class MenuController {
  @Get() async list() { await new Promise(r => setTimeout(r, 200)); return ["Masala dosa", "Idli"]; }
  @Get("9") async nine() { throw new NotFoundException("Dish 9 is not on the menu"); }
}
@Module({ controllers: [MenuController] }) class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(Number(process.env.PORT ?? 3000));
''','http.mjs':CALL,'client.mjs':r'''
import { call } from "./http.mjs";
await call("GET", "/menu");
await call("GET", "/menu/9");
'''}, 'One interceptor measures, one packs the answer', client='node client.mjs', log=True, show=['src/main.ts'])

CODES['wrap']['notes'] = {'src/main.ts': [
    ('tap(() => done("ok"))', 'Runs for a value and does not change it.'),
    ('catchError(err', 'Runs for an error. It must throw again, or the error is lost.'),
    ('map(data =>', 'What it returns takes the place of the value.'),
    ('@UseInterceptors(TimingInterceptor', 'The first one in the list is the outer layer.')]}

CODES['skip'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { CallHandler, Controller, ExecutionContext, GatewayTimeoutException, Get, Injectable, Module, NestInterceptor, UseInterceptors } from "@nestjs/common";
import { catchError, of, tap, throwError, timeout, TimeoutError } from "rxjs";

@Injectable()
class ShortMemory implements NestInterceptor {                   // remembers each answer for one second
  private readonly kept = new Map<string, { until: number; body: unknown }>();
  intercept(context: ExecutionContext, next: CallHandler) {
    const url: string = context.switchToHttp().getRequest().originalUrl, hit = this.kept.get(url);
    if (hit && hit.until > Date.now()) return of(hit.body);      // next.handle() is not called, so the handler sleeps on
    return next.handle().pipe(tap(body => { this.kept.set(url, { until: Date.now() + 1000, body }); }));
  }
}

@Injectable()
class Patience implements NestInterceptor {
  intercept(_: ExecutionContext, next: CallHandler) {
    return next.handle().pipe(timeout(300),
      catchError(err => throwError(() => err instanceof TimeoutError ? new GatewayTimeoutException("The kitchen is too slow") : err)));
  }
}

const pause = (ms: number) => new Promise(r => setTimeout(r, ms));
let cooked = 0;

@Controller("menu")
class MenuController {
  @UseInterceptors(ShortMemory) @Get("today")
  today() { return { dish: "Masala dosa", cooked: ++cooked }; }

  @UseInterceptors(Patience) @Get("slow")
  async slow() { await pause(800); console.log("slow() is finished, and nobody waits for it"); return "a very good soup"; }
}
@Module({ controllers: [MenuController] }) class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(Number(process.env.PORT ?? 3000));
''','http.mjs':CALL,'client.mjs':r'''
import { call } from "./http.mjs";
await call("GET", "/menu/today");
await call("GET", "/menu/today");
await new Promise(r => setTimeout(r, 1100));
await call("GET", "/menu/today");
await call("GET", "/menu/slow");
await new Promise(r => setTimeout(r, 700));
'''}, 'Answer without the handler, or stop waiting for it', client='node client.mjs', log=True, show=['src/main.ts','client.mjs'])

SVC = r'''
import { Injectable, NotFoundException } from "@nestjs/common";

export interface Dish { id: number; name: string; price: number }

@Injectable()
export class MenuService {
  private readonly dishes: Dish[] = [{ id: 1, name: "Masala dosa", price: 120 }, { id: 2, name: "Idli", price: 60 }];
  all(limit: number) { return this.dishes.slice(0, limit); }
  one(id: number) {
    const dish = this.dishes.find(d => d.id === id);
    if (!dish) throw new NotFoundException(`Dish ${id} is not on the menu`);
    return dish;
  }
  add(name: string, price: number) { const dish = { id: this.dishes.length + 1, name, price }; this.dishes.push(dish); return dish; }
}
'''
CODES['pipes'] = nest({'src/menu.pipes.ts': r'''
import { ArgumentMetadata, BadRequestException, Injectable, PipeTransform } from "@nestjs/common";
import { Dish, MenuService } from "./menu.service.js";

export interface NewDish { name: string; price: number }

@Injectable()
export class NewDishPipe implements PipeTransform<unknown, NewDish> {
  transform(value: unknown, where: ArgumentMetadata): NewDish {
    if (typeof value !== "object" || value === null) throw new BadRequestException(`The ${where.type} must be a JSON object`);
    const { name, price } = value as Record<string, unknown>, wrong: string[] = [];
    if (typeof name !== "string" || name.trim().length < 2) wrong.push("name: a text of 2 letters or more");
    if (typeof price !== "number" || !Number.isInteger(price) || price < 1) wrong.push("price: a whole number from 1");
    if (wrong.length) throw new BadRequestException(wrong);
    return { name: (name as string).trim(), price: price as number };      // a new object, only the two known fields
  }
}

@Injectable()
export class DishByIdPipe implements PipeTransform<number, Dish> {
  constructor(private readonly menu: MenuService) {}
  transform(id: number) { return this.menu.one(id); }                      // a number goes in, a dish comes out, or 404
}
''','src/menu.controller.ts': r'''
import { Body, Controller, DefaultValuePipe, Get, Param, ParseEnumPipe, ParseIntPipe, Post, Query } from "@nestjs/common";
import { DishByIdPipe, NewDishPipe, type NewDish } from "./menu.pipes.js";
import { MenuService, type Dish } from "./menu.service.js";

enum Lang { en = "en", hi = "hi" }

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}

  @Get()
  list(@Query("limit", new DefaultValuePipe(10), ParseIntPipe) limit: number,
       @Query("lang", new DefaultValuePipe("en"), new ParseEnumPipe(Lang)) lang: Lang) {
    return { lang, limit, dishes: this.menu.all(limit).map(d => d.name) };
  }

  @Get(":id")
  one(@Param("id", ParseIntPipe, DishByIdPipe) dish: Dish) { return dish; }

  @Post()
  add(@Body(NewDishPipe) body: NewDish) { return this.menu.add(body.name, body.price); }
}
''','src/menu.service.ts':SVC,'src/app.module.ts': r'''
import { Module } from "@nestjs/common";
import { MenuController } from "./menu.controller.js";
import { MenuService } from "./menu.service.js";

@Module({ controllers: [MenuController], providers: [MenuService] })
export class AppModule {}
''','src/main.ts':MAIN,'http.mjs':CALL,'client.mjs': r'''
import { call } from "./http.mjs";
await call("GET", "/menu");
await call("GET", "/menu?limit=1&lang=hi");
await call("GET", "/menu?limit=two");
await call("GET", "/menu?lang=fr");
await call("GET", "/menu/2");
await call("GET", "/menu/9");
await call("POST", "/menu");
await call("POST", "/menu", { body: { name: "V", price: "80" } });
await call("POST", "/menu", { body: { name: " Vada ", price: 80, admin: true } });
'''}, 'Pipes that turn, fill in, refuse and look up', client='node client.mjs', show=['src/menu.pipes.ts','src/menu.controller.ts','client.mjs'])

CODES['parse'] = nest({'src/main.ts': r'''
import { ParseBoolPipe, ParseFloatPipe, ParseIntPipe, ParseUUIDPipe } from "@nestjs/common";

const where = { type: "query" as const, data: "x", metatype: undefined };
const pipes = { ParseIntPipe: new ParseIntPipe(), ParseFloatPipe: new ParseFloatPipe(), ParseBoolPipe: new ParseBoolPipe(), ParseUUIDPipe: new ParseUUIDPipe() };
const tries: [keyof typeof pipes, string[]][] = [
  ["ParseIntPipe", ["42", "-7", "007", "1.5", "1e3", " 5", "", "99999999999999999999"]],
  ["ParseFloatPipe", ["1.5", "abc"]],
  ["ParseBoolPipe", ["true", "yes"]],
  ["ParseUUIDPipe", ["9f1c1c5e-0f0d-4c43-9d3b-5b6d5f1c2a10", "42"]],
];
for (const [name, texts] of tries) for (const text of texts) {
  try { console.log(name.padEnd(15), JSON.stringify(text).padEnd(24), "gives", await (pipes[name] as any).transform(text, where)); }
  catch (e: any) { console.log(name.padEnd(15), JSON.stringify(text).padEnd(24), e.status, e.message); }
}
'''}, 'What the ready made pipes accept')
FILTERS=r'''
import { ArgumentsHost, Catch, ExceptionFilter, HttpException, Logger } from "@nestjs/common";
import type { Request, Response } from "express";
import { DishNotFound, SoldOut } from "./menu.errors.js";

@Catch(DishNotFound, SoldOut)                                    // our own errors, in our own words
export class MenuFilter implements ExceptionFilter<DishNotFound | SoldOut> {
  catch(err: DishNotFound | SoldOut, host: ArgumentsHost) {
    const status = err instanceof DishNotFound ? 404 : 409;
    host.switchToHttp().getResponse<Response>().status(status).json({ status, code: err.name, message: err.message });
  }
}

@Catch()                                                         // empty brackets: everything
export class LastFilter implements ExceptionFilter {
  private readonly log = new Logger("LastFilter");
  private count = 0;
  catch(err: unknown, host: ArgumentsHost) {
    const http = host.switchToHttp(), req = http.getRequest<Request>(), res = http.getResponse<Response>();
    if (err instanceof HttpException && err.getStatus() < 500) {          // Nest or a pipe said no on purpose
      const status = err.getStatus();
      return res.status(status).json({ status, code: err.name, message: err.message });
    }
    const ref = `E${++this.count}`;                                        // a short number for the page, in real life the request id
    this.log.error(`${ref} ${req.method} ${req.originalUrl}: ${(err as Error)?.message ?? err}`);
    res.status(500).json({ status: 500, code: "Internal", message: `Something went wrong. Quote ${ref}.` });
  }
}
'''
ERRS=r'''
export class DishNotFound extends Error { name = "DishNotFound"; constructor(id: number) { super(`Dish ${id} is not on the menu`); } }
export class SoldOut extends Error { name = "SoldOut"; constructor(dish: string) { super(`${dish} is sold out for today`); } }
'''
FAPP=r'''
import { Controller, Get, Injectable, Module, Param, ParseIntPipe } from "@nestjs/common";
import { APP_FILTER } from "@nestjs/core";
import { DishNotFound, SoldOut } from "./menu.errors.js";
import { LastFilter, MenuFilter } from "./menu.filters.js";

@Injectable()
class MenuService {                                              // not one word about HTTP in here
  one(id: number) {
    if (id === 3) throw new SoldOut("Vada");
    if (id === 4) throw new Error("connect ECONNREFUSED 10.2.0.7:5432");
    if (id > 4) throw new DishNotFound(id);
    return { id, name: "Masala dosa" };
  }
}

@Controller("menu")
class MenuController {
  constructor(private readonly menu: MenuService) {}
  @Get(":id") one(@Param("id", ParseIntPipe) id: number) { return this.menu.one(id); }
}

@Module({
  controllers: [MenuController],
  providers: [MenuService,
    { provide: APP_FILTER, useClass: LastFilter },               // the general one first
    { provide: APP_FILTER, useClass: MenuFilter }],              // the last one in the list is asked first
})
export class AppModule {}
'''
FC=r'''
import { call } from "./http.mjs";
for (const id of ["1", "9", "3", "4", "abc"]) await call("GET", "/menu/" + id);
await call("GET", "/nothing");
'''
F={'src/menu.filters.ts':FILTERS,'src/menu.errors.ts':ERRS,'src/app.module.ts':FAPP,'src/main.ts':MAIN,'http.mjs':CALL,'client.mjs':FC}
CODES['filters']=nest(F,'Our own errors become answers',client='node client.mjs',log=True,log_keep='LastFilter',show=['src/menu.errors.ts','src/menu.filters.ts','src/app.module.ts'])
swap=FAPP.replace('''    { provide: APP_FILTER, useClass: LastFilter },               // the general one first
    { provide: APP_FILTER, useClass: MenuFilter }],              // the last one in the list is asked first''','''    { provide: APP_FILTER, useClass: MenuFilter },
    { provide: APP_FILTER, useClass: LastFilter }],              // now the general one is asked first''')
assert swap!=FAPP
CODES['swapped']=nest({**F,'src/app.module.ts':swap,'client.mjs':'import { call } from "./http.mjs";\nawait call("GET", "/menu/9");\nawait call("GET", "/menu/3");\n'},'The same filters in the other order',client='node client.mjs',show=['client.mjs'])
CODES['nofilter']=nest({**F,'src/app.module.ts':FAPP.replace('''[MenuService,
    { provide: APP_FILTER, useClass: LastFilter },               // the general one first
    { provide: APP_FILTER, useClass: MenuFilter }],              // the last one in the list is asked first''','[MenuService],')},'The same without any filter of ours',client='node client.mjs',log=True,log_keep='ERROR',show=['client.mjs'])

CODES['closed'] = nest({'src/kitchen.guard.ts': r'''
import { CanActivate, Injectable, ServiceUnavailableException } from "@nestjs/common";

@Injectable()
export class Clock { hour() { return new Date().getHours(); } }

@Injectable()
export class KitchenGuard implements CanActivate {
  constructor(private readonly clock: Clock) {}
  canActivate() {
    const h = this.clock.hour();
    if (h >= 8 && h < 22) return true;                           // 8:00 to 21:59
    throw new ServiceUnavailableException("The kitchen opens at 8");
  }
}
''','src/kitchen.test.ts': r'''
import "reflect-metadata";
import { test } from "node:test";
import assert from "node:assert/strict";
import { Test } from "@nestjs/testing";
import { Clock, KitchenGuard } from "./kitchen.guard.js";

const guardAt = async (hour: number) => {
  const box = await Test.createTestingModule({ providers: [KitchenGuard, Clock] })
    .overrideProvider(Clock).useValue({ hour: () => hour }).compile();
  return box.get(KitchenGuard);
};

for (const hour of [8, 21]) test(`open at ${hour}`, async () => assert.equal((await guardAt(hour)).canActivate(), true));
for (const hour of [7, 22]) test(`closed at ${hour}`, async () => {
  const guard = await guardAt(hour);
  assert.throws(() => guard.canActivate(), { status: 503, message: "The kitchen opens at 8" });
});
'''}, 'A guard with a clock that a test can turn', replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)'), (r'duration_ms [\d.]+', 'duration_ms …')])
CODES['closed'].update(pre='tsc -p . && node --test --test-reporter=spec dist/kitchen.test.js', shown_cmd='$ npx tsc -p .\n$ node --test --test-reporter=spec dist/kitchen.test.js')

CODES['audit'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { CallHandler, ConflictException, Controller, Delete, ExecutionContext, Module, NestInterceptor, Param, ParseIntPipe, UseInterceptors } from "@nestjs/common";
import { finalize, tap } from "rxjs";

class LooseAudit implements NestInterceptor {
  intercept(context: ExecutionContext, next: CallHandler) {
    const { method, url } = context.switchToHttp().getRequest();
    return next.handle().pipe(tap(() => console.log("loose:", method, url, "ok")));
  }
}
class FullAudit implements NestInterceptor {
  intercept(context: ExecutionContext, next: CallHandler) {
    const { method, url } = context.switchToHttp().getRequest();
    let how = "cut off";                                         // stays like this if the client leaves
    return next.handle().pipe(
      tap({ complete: () => { how = "ok"; }, error: err => { how = `failed: ${err.message}`; } }),
      finalize(() => console.log("full: ", method, url, how)),
    );
  }
}

@Controller("menu") @UseInterceptors(LooseAudit, FullAudit)
class MenuController {
  @Delete(":id") remove(@Param("id", ParseIntPipe) id: number) {
    if (id === 2) throw new ConflictException("dish 2 stands in an open order");
    return { removed: id };
  }
}
@Module({ controllers: [MenuController] }) class AppModule {}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(Number(process.env.PORT ?? 3000));
''','http.mjs':CALL,'client.mjs':r'''
import { call } from "./http.mjs";
for (const id of ["1", "2", "x"]) await call("DELETE", "/menu/" + id);
'''},'A diary that also writes down the failures',client='node client.mjs',log=True,show=['src/main.ts'])
CODES['bypass'] = nest({'src/main.ts': r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { CanActivate, Controller, Get, MiddlewareConsumer, Module, NestModule, UseGuards, UnauthorizedException } from "@nestjs/common";
import type { NextFunction, Request, Response } from "express";

const lock = (_: Request, res: Response, next: NextFunction) => res.status(401).json({ stoppedBy: "middleware" });
class Lock implements CanActivate { canActivate(): boolean { throw new UnauthorizedException("stopped by the guard"); } }

@Controller() class ReportsController {
  @Get(["reports/sales", "sales"]) byPath() { return "the numbers of the day"; }      // a second address was added later
  @UseGuards(Lock) @Get(["reports/tax", "tax"]) byGuard() { return "the numbers of the year"; }
}
@Module({ controllers: [ReportsController] })
class AppModule implements NestModule {
  configure(consumer: MiddlewareConsumer) { consumer.apply(lock).forRoutes("reports/sales"); }
}
const app = await NestFactory.create(AppModule, { logger: false });
await app.listen(Number(process.env.PORT ?? 3000));
''','http.mjs':CALL,'client.mjs':r'''
import { call } from "./http.mjs";
for (const path of ["/reports/sales", "/sales", "/reports/tax", "/tax"]) await call("GET", path);
'''},'A lock on an address, and a lock on the method',client='node client.mjs',show=['src/main.ts'])

PARTS = [
    part('tour', '🛂', 'The way of one request', '''
<p>Think of an airport. You walk in through the door, and a camera counts you. At the first desk somebody looks at your ticket. At the next one your bag goes through a machine. Then you sit in the plane, which is the reason for the whole trip. When you land, your bag comes back to you on a belt. If something is wrong at any desk, you do not go to the next one. You are led to an office, where somebody explains in a calm voice what the problem is.</p>
<p>The order of the desks is not an accident. Nobody checks the bag of a person without a ticket, because that would be wasted work. And nobody checks the ticket in the plane, because then it is too late. A request in NestJS walks through such a building. The door with the camera is <b>middleware</b>. The desk for tickets is a <b>guard</b>. The machine for bags is a <b>pipe</b>. The plane is your method in the controller. The people who take your bag at the start and give it back at the end are an <b>interceptor</b>. And the office with the calm voice is an <b>exception filter</b>. The comparison fails in one point. At an airport there is one queue. In a server, a thousand requests are in the building at the same moment, and each one is at a different desk.</p>
<h3>What it looks like without a plan</h3>
<p>In {{ch:nest-start}} two things were left open. A POST without a body ended with status 500, and nobody asked who was calling. You could repair both inside the methods. Every method would begin with four lines that check the key, then six lines that check the body, then a <code>try</code> around everything. With 40 routes, that is about 400 lines that all say the same. One day somebody writes route 41 in a hurry and forgets the first four lines. The route works perfectly in every test, for everybody, also for people who should never get in.</p>
<p>So these lines must move out of the methods and stand in front of them, in a place where they cannot be forgotten. You already know such a place. In {{ch:js-express}} it was the line of functions through which each request flows. Express has only one kind of function there, and you decide the order by hand. Nest has five kinds, each with its own job, and the order between the kinds is fixed.</p>
<h3>Let every station leave a stamp</h3>
<p>The next program does no useful work at all. Each station writes its name into a list that belongs to the request, like a stamp in a passport. When the answer has left, the list is printed. Five different requests come in, and you should guess the list for each of them before you look.</p>
[[tour]]
<p>Read the log together with the answers. The first request passes all stations, and the interceptor appears twice, once before the method and once after it. The second comes from a banned guest. The guard returned <code>false</code>, and Nest made a 403 of it. There is no stamp from the interceptor and none from the method. The third has the word <code>abc</code> where a number belongs. The guard let it pass, the first half of the interceptor ran, and then <code>ParseIntPipe</code> threw an error. The fourth reached the method and failed there. In this case the second half of the interceptor is missing as well, because its line waits for a value and no value came. The last request has an address that does not exist. Only the middleware saw it, and then the filter.</p>
<p>So the whole order fits into one line. Middleware, guard, interceptor, pipe, method, interceptor again. An error at any point jumps to the filter. The program also printed what the pipe had in its hands. It was the text <code>abc</code>, and nobody before the pipe had complained about it.</p>
<div class="viz" data-viz="ndpipe"></div>
<p>Play it with a good key and the id 2, and then with the id 7 and with the word seven. Then take the key away. You will see that a request without a key never learns that its id was nonsense. This is how it should be. A stranger should not get a lesson about your API.</p>
<h3>Why it is exactly this order</h3>
<p>You do not have to learn the order by heart, since each step has a reason. The guard comes before the pipe because looking at a key is cheap, while checking a large body or asking the database for a dish may be expensive. A stranger must not be able to make you do expensive work. The interceptor lies around the pipe, so its stopwatch counts the time of the checks too. And middleware is first because it runs in Express, before Nest has even decided which method is meant.</p>
<p>That last sentence explains one more thing. A guard can ask which method will be called and read the labels on it. Middleware cannot. It knows the path and nothing else. A later part of this chapter shows how this small difference has opened real services to strangers.</p>
<h3>How Nest builds the way</h3>
<p>At the start Nest creates one function for each route and gives it to Express. While it does so, it collects the guards, interceptors, pipes and filters for this route and keeps the finished lists inside the function. When a request comes, nothing has to be searched. The function walks through its lists. The guards are awaited one after another. Then the interceptors are put around the rest like the skins of an onion. In the middle, the pipes work on the arguments, and at last your method is called with them. Around everything lies one <code>try</code> and <code>catch</code>, and its <code>catch</code> leads to the filters.</p>
<p>This also explains a route that has no guard and no pipe. Its lists are empty and the steps are skipped. You do not pay for stations that you do not use.</p>
<h3>What it costs, and a wrong belief</h3>
<p>Every station is a function call, and most of them are gone in a few thousandths of a millisecond. The real price is that the code of one request lies in several files. A new colleague reads the method, sees three lines, and does not know that a guard, two interceptors and a filter take part. This is why it helps to keep the global stations few and to list them in one place.</p>
<p>People often believe that these five kinds are five names for the same thing, and that you may use whichever you like. They are different because they know different things and stand at different points. The rest of the chapter takes them one by one, and each lesson begins with the question that this kind can answer and the others cannot.</p>
''', qa=True, qa_why='Knowing the order tells you which error must win. A request without a key and with a broken body has to give 401, never 400.',
        kw=['request lifecycle', 'request pipeline', 'NestJS execution order', 'middleware', 'guard', 'interceptor', 'pipe', 'exception filter', '403 Forbidden']),

    part('middleware', '🚪', 'Middleware: the door that everybody passes', '''
<p>In a large office building the porter gives each visitor a sticker with a number. He does it for the plumber, for the director and for somebody who only asks the way to the station. He does not know on which floor you have a meeting and he does not care. But for the rest of the day, everybody in the building can write down your number. If a cup is broken on the third floor, the note says number 214, and the porter can look up when 214 came in.</p>
<p>This is the kind of work that fits to <b>middleware</b>. It is done for all or nearly all requests, and it does not depend on what the request wants. It is the same thing that you know from Express, a function with <code>req</code>, <code>res</code> and <code>next</code>. It has to call <code>next()</code>, or the request stays at the door for ever. The porter differs from it in one respect. He can see your face and your suitcase. Middleware runs before the body is understood by your code and before the route is chosen, so it sees a method, a path and headers.</p>
<h3>Numbers for all, and a rule for some</h3>
<p>The program below has two pieces of middleware. The first gives every request a number, sends it back in a header, and puts it into the pocket that you met in {{ch:js-express-ship}}, <code>AsyncLocalStorage</code>. The second is only one line long and forbids browsers to keep a copy of the menu.</p>
[[mw]]
<p>There are two ways to write it, and both are here. <code>noStore</code> is a plain function, and that is enough for a header. <code>RequestIdMiddleware</code> is a class with a method <code>use</code>. It costs more lines, and it gets something for them. The container makes the object, so the class can wish for <code>RequestContext</code> in its constructor.</p>
<p>A decorator for middleware does not exist. You write the connection in the module, in a method named <code>configure</code>. Nest calls it once at the start. <code>apply</code> says what, <code>forRoutes</code> says where, and <code>exclude</code> makes exceptions. The place can be a path, a path with a method, or a whole controller. The pattern <code>{*all}</code> means every path. It is the way in which Express 5 writes a wildcard, with a name for the star, and the curly brackets make the empty path count too.</p>
<h3>Reading the four lines</h3>
<p><code>/menu</code> got both, a number and the header. <code>/menu/photos</code> got a number but may be stored by the browser, because of the exception. <code>/health</code> was excluded from the numbers, and the method read <code>none</code> from the empty pocket. A platform calls such an address every few seconds, and nobody wants to see it in the logs. The last line is the interesting one. The path <code>/nothing</code> has no route and gives 404, and still it has the number 3. Middleware ran before anybody knew that there is no such route. If you want to count the requests of a robot that looks for old addresses, this is the only station that sees them.</p>
<p>Look at the method <code>list</code> once more. It never received the number as an argument. It asked the context, and the context looked into the pocket of the request that is running right now. A repository five calls further down could do the same for its log line.</p>
<h3>Why a lock does not belong here</h3>
<p>It is tempting to check the key in middleware as well, since everybody has to pass. Here is a small service in which somebody did that for the sales report, and a guard for the tax report. Later, both reports got a second, shorter address.</p>
[[bypass]]
<p>The second line is the accident. The lock hangs on the address <code>reports/sales</code>, and the same method now also answers at <code>/sales</code>. Nobody touched the lock, and nobody got a warning. The guard hangs on the method. It does not matter through how many doors you can reach this method, the guard stands directly in front of it.</p>
<p>This was not only a small mistake of beginners. In December 2025 an advisory was published for Nest itself, <a href="https://advisories.gitlab.com/npm/@nestjs/platform-fastify/CVE-2025-69211/" target="_blank" rel="noopener">CVE-2025-69211</a>. In projects that used the Fastify adapter in versions before 11.1.11, middleware for a path did not run when one letter of the path was written in its percent form, but the controller behind the path still answered. In March 2025 Next.js had a hole with the same result by another way. A header that was meant for internal use made the framework skip its middleware, and the <a href="https://vercel.com/blog/postmortem-on-next-js-middleware-bypass" target="_blank" rel="noopener">report of Vercel</a> says that middleware should not be the only thing that protects a route. The lesson is the same in both cases. Two parts of a program looked at the same address and understood it in different ways. A lock should not depend on an address.</p>
<h3>How it works inside</h3>
<p>Nest does not run the middleware itself. At the start it gives each piece to Express with its path, before it registers the routes. So the order is the order of Express. The global middleware from <code>app.use()</code> in <code>main.ts</code> is first, and then that of the modules follows. Within one module it is the order of your lines in <code>configure</code>. If a middleware throws an error or calls <code>next(err)</code>, it goes to the filters just like any other error.</p>
<p>The famous packages for Express, such as <code>helmet</code> from {{ch:js-express-ship}}, are middleware of this kind. You use them unchanged with <code>app.use(helmet())</code>. This is a great advantage of having Express below.</p>
<h3>When to leave it out</h3>
<p>Take middleware for numbers, for security headers, for compressed answers and for packages that were written for Express. If you need to know which method is meant, take a guard. If you need the result, take an interceptor. A sign of wrong use is a list of paths in <code>forRoutes</code> that grows with every sprint. The list tries to describe something that would be a simple label on the methods.</p>
<p>Many believe that middleware always sees every request of the app. It sees the requests that reach it. If another middleware before it has answered already, or if somebody excluded the path, it sees nothing. For a count that must be complete, count in the server in front of your app.</p>
''', qa=True, qa_why='Try each protected address in other spellings, with a slash at the end, in capital letters and under old names. The answer must be 401 for all of them.',
        kw=['middleware', 'NestMiddleware', 'MiddlewareConsumer', 'configure', 'forRoutes', 'exclude', 'request id', 'AsyncLocalStorage', 'CVE-2025-69211', 'CVE-2025-29927', 'middleware bypass', 'helmet']),

    part('guards', '💂', 'Guards: may this request go on', '''
<p>A museum has a guard at every room. You show a ticket, and he looks at two things. One is the ticket in your hand. The other is the sign on the door behind him. For the entrance hall the sign says open to all, so he does not even look at your ticket. For the room with the gold he wants the ticket with the red line. The guard decides with the ticket and the sign together. Without the sign, he would need a long list in his head of which room needs what.</p>
<p>A <b>guard</b> in Nest is a class with one method, <code>canActivate</code>. It answers a single question with yes or no, namely may this request reach this method. If it returns <code>true</code>, the request goes on. If it returns <code>false</code>, Nest answers 403. If it throws an error, that error is the answer. The ticket is something in the request. The sign on the door is a label on the method. The museum differs in one thing. Its guard can call a colleague when he is not sure. Your guard must decide, and if it breaks, the answer has to be no.</p>
<h3>Which side should be the normal one</h3>
<p>Suppose that you have 40 routes, and 5 of them are open to the public. You could write <code>@UseGuards(StaffGuard)</code> above the other 35. One day somebody adds a route and forgets the line. The route is open, and nobody notices, because an open door does not complain. Now turn it around. The guard stands before all routes, and 5 of them carry a sign that says public. If somebody forgets the sign, the route is closed. The first customer complains within the hour, and you add the sign. One mistake is silent and dangerous. The other one is loud and harmless.</p>
<p>So the guard has to be global, and it has to read signs. The next program does this for the menu. Everybody may read the list of dishes. To remove a dish, you need a staff key.</p>
[[guard]]
<h3>How the sign is written and read</h3>
<p><code>Reflector.createDecorator</code> makes a new decorator. <code>@Public()</code> above a method writes a note on the method, exactly as you saw in {{ch:nest-start}}, and does nothing else. Reading it is the work of the guard. The <code>context</code> that a guard receives knows more than the request. <code>getHandler()</code> gives the method that will be called, and <code>getClass()</code> gives its controller. <code>getAllAndOverride</code> looks for the note on the method first and then on the class, and takes the first one that it finds. So you can open a whole controller with one sign, and a sign on a single method would still win.</p>
<p>Now the way of the key. Only the hash of each key is stored, as you did with passwords. A fast hash is good enough here, because these keys are long and random and not words that a person has chosen. If the key is known, the guard writes the name of its owner on the request. The method takes it from there with <code>@Staff()</code>. This is a decorator of our own too, made with <code>createParamDecorator</code>. It would be possible to write <code>@Req() req</code> and take the name from it, but then the method would depend on the whole request, and a test would have to pretend one.</p>
<h3>What the six lines say</h3>
<p>The list is open. Removing a dish without a key gives 401, and a guessed key gives the same 401 with the same text, so the answer does not reveal whether a key was close. With the key of Asha the dish is removed, and her name is in the answer although she never sent it. In the fifth line the id is <code>abc</code>, and there is no key either. The answer is 401 and not 400, because the guard stands before the pipe. The last line shows a limit. An address that does not exist gives 404 even without a key, since a guard belongs to methods and there is no method. A stranger can find out in this way which addresses exist. For most services this is no secret worth protecting.</p>
<h3>The line that decides if wishes work</h3>
<p>There are two ways to make a guard global. In <code>main.ts</code> you can write <code>app.useGlobalGuards(new StaffGuard(...))</code>. Then you make the object yourself, outside the container, and you have to hand in the reflector and the keys by hand. The other way is the odd looking provider with the name <code>APP_GUARD</code>. You give the class to the container under a name that Nest knows. The container builds the guard with everything that it wishes for. Take this way. There are three more names of the same kind, <code>APP_PIPE</code>, <code>APP_INTERCEPTOR</code> and <code>APP_FILTER</code>. It does not matter in which module you write such a provider, it is always valid for the whole app. Put them all into the root module, so that nobody has to search.</p>
<p>If there are several guards, they are asked one after another, and the first no ends the matter. The order in the list is the order of asking. A guard that finds out who you are must stand before a guard that asks what you may do, because the second one reads what the first one wrote. The chapter on login with NestJS builds exactly this pair with real tokens.</p>
<h3>What it costs, and when not to use one</h3>
<p>A guard runs for each request, so whatever it does is paid each time. A look into a <code>Map</code> costs nothing. A question to the database for every request may cost more than the work of the method. If it has to be, keep the answer for some seconds, and think about what that means on the day when somebody loses the right.</p>
<p>A guard is the wrong place for a question that depends on the thing itself. An example is whether Ravi may change order 17. To decide that, you must first read order 17, and the method will read it again. Such a check belongs into the service, next to the data. The guard asks about the person and the door. The service asks about the thing.</p>
<p>A common wrong belief is that a guard returning <code>false</code> is a complete answer. It always becomes 403 with the text <code>Forbidden resource</code>. For somebody who has not logged in, 401 would be right. Throw the error that you mean, and return only <code>true</code>.</p>
''', qa=True, qa_why='Write one test that visits every route without a key and expects 401, with a short list of public exceptions. It fails on the day when a new route is open by accident.',
        kw=['guard', 'CanActivate', 'ExecutionContext', 'Reflector', 'createDecorator', 'getAllAndOverride', 'APP_GUARD', '@Public', 'createParamDecorator', 'secure by default', '401 vs 403', 'API key']),

    part('pipes', '🧪', 'Pipes: turn it, or refuse it', '''
<p>In a hospital laboratory nobody works with what comes through the door. Each tube passes a small table first. Somebody checks that it has a label, wipes it, and puts it into a rack of the right size. If the label is missing, the tube goes back at once with a note that says what is missing. Behind the table, the machines can be simple. They never have to ask whether there is a label, because nothing without a label can get there.</p>
<p>A <b>pipe</b> is this table. It gets one value on its way to one argument of your method, and it has two choices. It returns a value, the same one or a better one, or it throws an error. Your method is the machine behind it. The comparison is not complete, because a person at a table can be asked to look again. A pipe sees the value once, without knowing what the caller had in mind, so its message has to say clearly what is wrong.</p>
<h3>What arrives is always text or a guess</h3>
<p>Everything in an address is text. In <code>/menu/2</code> the 2 is a character and not a number, and <code>"2" + 1</code> gives <code>"21"</code>. A body in JSON has real numbers, but nobody guarantees that they are there. In {{ch:nest-start}} the type said <code>{ name: string, price: number }</code>, and the caller sent nothing at all. The type was believed until the program fell over it, and the caller got a 500 for a mistake of their own. A 500 says that we are broken. A 400 says that you sent something wrong. Mixing them up costs real time, because for a 500 somebody on your side starts to search.</p>
<p>Nest brings several finished pipes. This is what they do with good and with odd texts.</p>
[[parse]]
<p>Most lines are what you would hope for. <code>1.5</code>, <code>1e3</code> and a number with a space in front are refused, although the function <code>Number</code> of JavaScript would take all three. Look at the last line for <code>ParseIntPipe</code>. Twenty nines became a one with twenty zeros. The text was a whole number, but JavaScript cannot hold it exactly, and the pipe did not say a word. For the id of a row this is harmless, because such a row does not exist. For an amount of money it would not be. The pipe checks the form. Whether the value makes sense is your question.</p>
<h3>Repair the hole</h3>
<p>Now the menu service again. It uses finished pipes for the address and two pipes of its own.</p>
[[pipes]]
<p>Begin with <code>list</code>. Pipes stand behind the name of the value and work from left to right. For <code>limit</code>, <code>DefaultValuePipe(10)</code> puts a 10 where nothing was sent, and <code>ParseIntPipe</code> then turns text into a number. In the other order, a missing limit would be refused before the default could help. The first two lines of the output show both cases, and the next two show the refusals.</p>
<p><code>NewDishPipe</code> closes the hole. It first makes sure that there is an object at all, and this is the case of the empty POST, which is now a clean 400. Then it looks at each field and collects everything that is wrong, so that a person with two mistakes does not have to send the form twice. At last it builds a new object. The caller in the last line also sent <code>admin: true</code>. This field is not in the new object, so the service never sees it. If the pipe returned the original value, the field would travel on, and some day a line such as <code>save(body)</code> would write it into the database.</p>
<p><code>DishByIdPipe</code> shows another use. A number goes in, and a dish comes out. The method <code>one</code> does not handle ids any more. It receives the dish, or it is not called. The pipe has a wish in its constructor, and that works because we wrote the name of the class and not <code>new DishByIdPipe()</code>. With the class, the container makes the object. With <code>new</code> you make it, and then you must also bring the options, as we did with <code>new DefaultValuePipe(10)</code>.</p>
<h3>The second argument</h3>
<p>The method <code>transform</code> receives a description of the place as well. <code>type</code> is <code>body</code>, <code>query</code>, <code>param</code> or <code>custom</code>. <code>data</code> is the name in the brackets, for example <code>id</code>. <code>metatype</code> is the class that <code>tsc</code> wrote down for this argument, if it is a class. A pipe that is used for the whole app needs these, because it meets every argument of every method and must know which ones concern it. This is how the general pipe in {{ch:nest-validate-config}} works. It looks for a schema at the place, and if there is none, it hands the value on unchanged.</p>
<h3>By hand, step by step</h3>
<p>Take the second bad POST with <code>{ name: "V", price: "80" }</code> and follow it. The value is an object, so the first check passes. <code>name</code> is a text, but after <code>trim()</code> it has one letter, and the first complaint goes on the list. <code>price</code> is the text <code>"80"</code>. Its <code>typeof</code> is <code>string</code>, so the second complaint follows. The list has two entries, the pipe throws, and Nest puts the list into the field <code>message</code>. The pipe could have been kind and turned <code>"80"</code> into 80. In an address this kindness is needed, because there is only text. In a JSON body the caller had the choice, and a text shows that something is wrong on the other side. It is better to say so on the first day.</p>
<h3>What it costs, and when not to use one</h3>
<p>A pipe that asks the database hides a question behind an innocent argument. If two arguments do so, that makes two questions, and they run one after another. A pipe also does not know who is asking, since it only gets the value. If only the owner may see a thing, reading it in a pipe is too early.</p>
<p>And do not write twenty classes like <code>NewDishPipe</code>. One is good for understanding. With the third you will notice that you are building a small language for rules, and that language exists already. It is called zod, you know it from {{ch:js-express}}, and {{ch:nest-validate-config}} connects it to Nest.</p>
<p>One belief is dangerous. Since TypeScript shows no red line, people think that the type after the colon is checked. It is an opinion of the compiler about a value that will arrive months later from another computer. Only a pipe makes it true.</p>
''', qa=True, qa_why='For every number in an address send a word, a decimal, an empty text and twenty nines. For every body send nothing, an empty object and one field too many. None of them may give a 500.',
        kw=['pipe', 'PipeTransform', 'ParseIntPipe', 'DefaultValuePipe', 'ParseEnumPipe', 'ParseUUIDPipe', 'ArgumentMetadata', 'validation', 'transformation', 'mass assignment', '400 Bad Request']),

    part('interceptors', '🎁', 'Interceptors: before and after, in one piece', '''
<p>In a gift shop a clerk takes your order at the counter and goes to the back room. A minute later she comes out with the thing you wanted, and on the way she has put it into a box with a ribbon. The person in the back room does not know about ribbons. If the thing is out of stock, she comes back without a box and with bad news. And sometimes she does not go to the back room at all, because the same thing was asked for a moment ago and one is still lying under the counter.</p>
<p>The clerk is an <b>interceptor</b>. She is the only one in the building who meets the request twice, on the way in and on the way out. This makes four kinds of work possible that no other station can do. She can measure how long it took. She can change the result. She can react to a failure. And she can decide not to go to the back at all. One part of the picture is too simple. The clerk walks and comes back herself. In the program, two different pieces of code do this, and you will see now how they are connected.</p>
<h3>A promise for a value that comes later</h3>
<p>The method <code>intercept</code> receives the context, as a guard does, and an object <code>next</code>. When you call <code>next.handle()</code>, you do not get the result. You get an <b>Observable</b>, a word from the library <code>rxjs</code>. Think of a pipe for water with nothing in it yet. You can fix things to the pipe, a filter, a meter, a valve. When the water comes, it flows through all of them. A promise gives one value once. An Observable can give one value or many. For an ordinary route it is one, and you can think of it as a promise with places to attach things.</p>
<p>The attached things are called operators, and four of them are enough for nearly everything. <code>map</code> changes the value. <code>tap</code> looks at it and changes nothing. <code>catchError</code> is used when an error flows instead of a value. <code>timeout</code> gives up after some time. Here are the first three at work. One interceptor measures, and another packs every answer into an envelope.</p>
[[wrap]]
<p>The list arrived in the envelope, with a count that the method never wrote. The method needed 200 milliseconds, and the log says so. For dish 9 the method threw an error. No envelope was made, because <code>map</code> is only for values, and the client got the usual 404. The timing interceptor still wrote its line, thanks to <code>catchError</code>. Look at what it does with the error. It writes the line and then throws the same error again with <code>throwError</code>. If you forget that and return something else, the error is gone, and the client gets a 200 for a dish that does not exist.</p>
<div class="viz" data-viz="ndonion"></div>
<p>The first name in <code>@UseInterceptors</code> is the outer layer. On the way in it is first, and on the way out it is last. Change the order in the animation and watch what the diary writes. If the packer lies inside, the diary sees the box. If the packer lies outside, the diary sees only the bare value.</p>
<h3>To come back early</h3>
<p>The next program uses the two remaining powers. One interceptor remembers an answer for a second. Another loses patience after 300 milliseconds.</p>
[[skip]]
<p>The number <code>cooked</code> counts how often the method really ran. The first two answers both say 1. The second time, the interceptor returned <code>of(hit.body)</code>, an Observable that already has its value, and never called <code>next.handle()</code>. After a little more than a second the memory was too old, and the method ran again. This is a cache in ten lines. It lives in one process, it never forgets old addresses and it ignores who is asking. So it is a demonstration, and for real use it needs the care of the chapter on caching in the System Design course.</p>
<p>Now the last request and the last line of the log. The client got its 504 after 300 milliseconds. But half a second later the method was finished, and it said so. The interceptor stopped waiting. It did not stop the work. JavaScript has no way to break off a function from outside. If the method was asking the database, the question went on and kept a connection busy. A time limit in an interceptor protects the patience of the client and not your server. For that, you also need limits on the question itself, like the one for Postgres in {{ch:js-express-data}}.</p>
<h3>What happens inside</h3>
<p>Nest builds the onion from the inside. The innermost piece is a function that runs the pipes and then calls your method. Around it comes the last interceptor, around this the one before, and so on. An important detail is hidden in the word handle. Calling <code>next.handle()</code> alone does nothing. The method runs when somebody subscribes to the Observable, and Nest does that at the very end, after all interceptors have returned theirs. If you write a line after <code>next.handle()</code>, it runs before the method, although it stands below. Everything for later must hang on the Observable, inside <code>pipe(...)</code>.</p>
<h3>What it costs, and when not to use one</h3>
<p>An envelope for all answers is a decision about your contract with the clients. Once a hundred apps read <code>body.data</code>, you cannot take it away. An envelope also gets in the way of files and streams. Many teams return the plain thing and put extra facts into headers. Decide it before the first client exists.</p>
<p>Do not use an interceptor to check a key. It could throw an error, and it would even work. But the next reader looks for locks among the guards, and an interceptor sits after them, so you would have the order against you as well.</p>
<p>People who meet <code>rxjs</code> here for the first time often think that they must learn all of it, more than a hundred operators. For HTTP routes you need the four from this lesson and <code>finalize</code>, which you will meet in the assignment. If you see an interceptor with fifteen operators in a row, somebody has moved the kitchen to the counter.</p>
''', qa=True, qa_why='Measure the same route once with a good and once with a failing request. If the failing one leaves no line in the log, the interceptor only listens for success.',
        kw=['interceptor', 'NestInterceptor', 'CallHandler', 'next.handle', 'rxjs', 'Observable', 'map', 'tap', 'catchError', 'timeout', 'response envelope', 'cache interceptor', 'GatewayTimeoutException']),

    part('filters', '🧯', 'Exception filters: one voice for bad news', '''
<p>In a good hotel, the cook does not come to your table when the fish is finished. He says to the waiter that the fish is off. The waiter knows how to say this to a guest, in the right tone and with a suggestion. When a pipe bursts in the cellar, the waiter also comes to you, but he says something else. He says that dinner will be late and that they are sorry. He does not describe the cellar. The plumber gets the description.</p>
<p>So there are two kinds of bad news. The first is expected. It has a name, it is part of daily life, and the guest should know exactly what it is. The second is a surprise. The guest needs to know that it is not his fault, and the staff needs every detail. The waiter in Nest is an <b>exception filter</b>. It gets an error and writes an answer. The picture leaves out one thing. A waiter chooses his words each time. A filter says the same words for the same error on all days, and programs on the other side depend on that.</p>
<h3>What Nest does by itself</h3>
<p>In all programs so far, somebody already did this work. Nest has a filter of its own that is always there. It knows one family, <code>HttpException</code> and all its children such as <code>NotFoundException</code>. These carry a status, and Nest sends it. Every other error is a surprise, and becomes 500.</p>
<p>In {{ch:nest-start}} the service threw a <code>NotFoundException</code>, and I said there that strict teams do not like this. The service knows dishes. The number 404 belongs to HTTP. If the same service is used by a job at night or by a queue, there is no HTTP and no 404. So let the service throw errors with names from its own world. This is what happens if you stop there.</p>
[[nofilter]]
<p>The missing dish became a 500, and so did the dish that is sold out. Nest does not know our names, so it treated them as accidents, with an entry in the error log for each. If an alarm hangs on this log, somebody gets up at night because a customer typed a wrong number.</p>
<h3>Teach Nest our own words</h3>
<p>Two filters repair this. The first knows our two errors. The second takes everything else.</p>
[[filters]]
<p>The decorator <code>@Catch</code> names the classes that a filter is for. <code>MenuFilter</code> translates them into a status, and it also sends a <code>code</code>. The text is for people and may change. The code is for programs, and a client can write <code>if (code === "SoldOut")</code> without comparing sentences. <code>LastFilter</code> has empty brackets, and this means everything. It first lets the honest errors of Nest pass with their own status. Whatever is left is a surprise.</p>
<p>Dish 4 is the burst pipe. The error text holds the address of the database, <code>10.2.0.7:5432</code>. The client reads only a general sentence and a short number. In the log, the same number stands next to the full text. When the customer calls and reads out the number, you find the line in seconds. In real life this is the request id from the lesson about middleware.</p>
<p>The last request is about an address that does not exist, and it has the new form too. A filter for the whole app also covers errors that happened outside of any controller. This is the reason why the form of the answer belongs into a global filter. Your clients then need only one piece of code for all bad news.</p>
<h3>Who is asked first</h3>
<p>Look at the comments in the module. The general filter stands first in the list, and the special one last. That looks upside down. Nest asks the global filters from the end of the list to the beginning, so the one added last is asked first. This is what happens if you list them in the order that feels natural.</p>
[[swapped]]
<p><code>LastFilter</code> was asked first, it takes everything, and <code>MenuFilter</code> never had a chance. Only one filter handles an error. It is not a line through which the error passes. There is no message at the start about this either, so write a test for one 404 and one 409, and it will catch the day when somebody sorts the list by the alphabet.</p>
<div class="viz" data-viz="ndfilter"></div>
<h3>Inside, and at the edges</h3>
<p>Nest compares with <code>instanceof</code>. So a filter for a parent class also catches all children, and an error class that exists twice, because a package was installed in two versions, is not recognised. The second argument of <code>catch</code> has the odd name <code>ArgumentsHost</code>. It holds the arguments of the original call, and <code>switchToHttp()</code> gives you the request and the response. The same filter class could also be used for WebSockets, where there is no response, and that is why it is one step more than you expect.</p>
<p>A filter sees only errors that happen while a request is being handled. An error in a timer or in a promise that nobody awaits belongs to no request, and it ends the process, as you saw in {{ch:js-express}}. And when half of an answer is already sent, no filter can change its status. This happens with streams and large files.</p>
<h3>What it costs, and a wrong belief</h3>
<p>Your own error classes and a filter are more lines than <code>throw new NotFoundException()</code>. For a small service with only HTTP, the exceptions of Nest inside the service are a fair compromise. Change when a second kind of caller appears, or when clients begin to compare texts.</p>
<p>The wrong belief here is that a filter that catches everything makes a service stable. It makes the answers polite. The error is still there. If you do not write the full error into the log, the filter has even made things worse, because now nobody knows. Every filter for everything needs a line that logs.</p>
''', qa=True, qa_why='Collect one example of each error and compare the form. Every answer must have the same fields, and no answer may contain a file name, a table name or an address.',
        kw=['exception filter', 'ExceptionFilter', '@Catch', 'APP_FILTER', 'HttpException', 'ArgumentsHost', 'error format', 'domain errors', 'error code', 'Internal server error', 'filter order']),

    part('levels', '🏢', 'Whole app, one controller, one method', '''
<p>A company has rules at three levels. Some are valid for the whole building, for example no smoking. Some are valid for one department, like white coats in the laboratory. And some hang on a single machine, like glasses on, please. When you walk to the machine, you meet the rules in this order, from the largest to the smallest. When there is trouble at the machine, you go the other way. You first ask the person beside you, then the head of the department, and only at the end the director.</p>
<p>Guards, pipes, interceptors and filters can all stand at these three levels. <b>Global</b> means for all routes, with <code>APP_GUARD</code> and its relatives. <b>Controller</b> means a decorator above the class, such as <code>@UseGuards(...)</code>. <b>Route</b> means the same decorator above one method. Pipes have a fourth level, one single argument, and you have used that in <code>@Param("id", ParseIntPipe)</code>. In the company, a rule of a department can cancel a rule of the building. Here that is not possible. The levels are added, and none replaces another.</p>
<h3>Everything at every level</h3>
<p>This program puts one of each kind at each level. All they do is write their name into a list. There are four requests. The first is fine, the second fails in the method, the third is a route where the method has nothing of its own, and the last does not exist.</p>
[[levels]]
<p>Take the first block slowly. The guards are finished at all three levels before the first interceptor begins. So the kinds come first and the levels second. A guard on a method still runs before a global interceptor. Then the interceptors go in, from the global one to the one at the route.</p>
<p>The pipes surprise nearly everybody. The method has two arguments, <code>id</code> and then <code>lang</code>, and all pipes see <code>lang</code> before <code>id</code>. Nest works on the arguments from the last to the first. The pipe that is fixed to the argument runs at the very end, after the general ones. As long as each pipe looks only at its own value, you will never notice the order. If a pipe depends on something that another pipe did for a different argument, it will break.</p>
<p>On the way out the interceptors appear in the opposite order, the layers of the onion. In the second block, the method threw an error. All the lines with <code>out</code> are missing, and the filter at the route answered. The two other filters were not asked. In the third block, the method has no filter of its own, so the next larger level answered, the controller. The fourth block has no controller at all, and only the global filter was left.</p>
<div class="viz" data-viz="ndlevel"></div>
<h3>How to choose the level</h3>
<p>Begin with the question what should happen when somebody forgets it. A lock that is forgotten is dangerous, so it is global, and the exceptions carry a sign. A form for all errors that is forgotten makes a mess for the clients, so it is global as well. The number of the request and the stopwatch are only useful if they are complete. They are global too.</p>
<p>A rule that belongs to the subject of one controller stands above that class. An example is a guard that says that the kitchen is closed at night. It concerns orders and not the menu. And something that only makes sense for a single method belongs to the method. A pipe that turns an id into a dish is nearly always at one argument.</p>
<div class="tw"><table class="jt"><tr><th>You want to</th><th>Take</th><th>Usual level</th></tr>
<tr><td>number each request, set security headers</td><td>middleware</td><td>all paths</td></tr>
<tr><td>decide if a caller may use a method</td><td>guard</td><td>global, with a sign for exceptions</td></tr>
<tr><td>check or turn one value</td><td>pipe</td><td>argument, or global with schemas</td></tr>
<tr><td>measure, pack, cache, give up after a time</td><td>interceptor</td><td>global for measuring, route for the rest</td></tr>
<tr><td>turn an error into an answer</td><td>filter</td><td>global</td></tr></table></div>
<p>If you are still unsure, ask what the piece has to know. If it needs the result, only an interceptor is left. If it needs one value, it is a pipe. If it needs the method and the caller, it is a guard. If it knows nothing but the path, it is middleware. And if it begins with an error, it is a filter. In nearly all cases this leaves exactly one candidate.</p>
<h3>Several decorators in one</h3>
<p>When the same three decorators stand together above many methods, somebody will forget one of them. Nest has a function for this, <code>applyDecorators</code>. You write your own decorator, for example <code>StaffOnly()</code>, and it returns <code>applyDecorators(UseGuards(...), UseInterceptors(...))</code>. Give it a name that says what it means for the reader. It is a small tool, and it keeps the methods easy to read.</p>
<h3>What it costs, and how it fails</h3>
<p>Global stations are invisible at the place where you read. The most expensive searches begin with the sentence that a route behaves strangely and there is nothing in the method. Look into the root module first. A second trap is to do the same thing twice. If a pipe is global and also stands above a controller, it runs two times, and nothing warns you. For a check this only costs time. For a pipe that changes a value, for example one that turns rupees into paise, the second run makes the number wrong by a factor of one hundred.</p>
<p>The wrong belief is that a decorator closer to the method is stronger. It is only later, or for filters, earlier. A guard at the route cannot open what the global guard has closed. If you need an exception, the global guard must know about it, and that is what the sign <code>@Public()</code> is for.</p>
''', kw=['global guard', 'controller level', 'route level', 'binding order', '@UseGuards', '@UseInterceptors', '@UsePipes', '@UseFilters', 'applyDecorators', 'APP_PIPE', 'APP_INTERCEPTOR', 'parameter pipe order']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>You need nothing new for this lab. It continues the project of {{ch:nest-start}} with the same packages on Windows, macOS and Linux. Plan about two hours.</p>
<div class="lab"><p><b>Lab: put the stations into your notes service.</b></p>
<ol><li>Open the notes project from the last lab. If you want to start fresh, use <code>npx @nestjs/cli@12.1.0 new notes-nest</code>.</li>
<li>Write the request id middleware with <code>randomUUID()</code> and put the id into every line of your log.</li>
<li>Add <code>StaffGuard</code> under the name <code>APP_GUARD</code>. Start, call every route, and watch how all of them give 401. Then open the reading routes with <code>@Public()</code>.</li>
<li>Write a pipe for a new note. Send no body, an empty object, and a title of 500 letters. In a terminal you can use <code>curl -i -X POST http://localhost:3000/notes</code>. In an old Windows PowerShell, write <code>curl.exe</code>.</li>
<li>Take the exceptions of Nest out of your service. Throw <code>NoteNotFound</code> and <code>TitleTaken</code>, and translate them in a filter.</li>
<li>Stop your database and call a route. Check that the answer says nothing about it, and that the log says everything.</li>
<li>Draw the way of one good and one bad request on paper, with all stations of your own project. Hang it next to your screen for a week.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>The kitchen takes orders from 8:00 to 21:59. Write a guard that answers 503 outside of these hours, and test the four hours at the edges without waiting for the evening.
<details class="sol"><summary>Solution</summary>[[closed]]<p>The guard does not call <code>new Date()</code> itself. It wishes for a <code>Clock</code>, and the test replaces the clock. A guard is an ordinary class, so no server and no request are needed. Test the edges, 7, 8, 21 and 22, because mistakes with <code>&lt;</code> and <code>&lt;=</code> hide exactly there. The status is 503 and not 403. The guest did nothing wrong, and the same request will work in the morning. In a real shop, the clock also needs the time zone of the kitchen, since a server in the cloud usually lives in UTC.</p></details></div>
<div><b class="lv">Hard</b>Your boss wants a line in a diary for every attempt to remove a dish, also for the failed ones. A colleague used <code>tap(() => ...)</code> and is done. Show what is missing and repair it. Think also of a client who hangs up in the middle.
<details class="sol"><summary>Solution</summary>[[audit]]<p>The loose diary has one line for three requests. The function that you give to <code>tap</code> is only called for a value. The full diary gives <code>tap</code> an object with one function for success and one for errors, and it writes in <code>finalize</code>, which runs in every case. When the client leaves early, neither of the two functions is called, and the text stays at cut off. Notice the third line. The pipe refused <code>x</code>, and this counts too, because the interceptor lies around the pipes. An attempt that a guard refuses is still missing, since guards run before. If those must be in the diary as well, write it in the guard or in a filter.</p></details></div>
</div>
''', qa=True, qa_why='The seven steps are also a good first day plan for testing an unknown NestJS service.',
        kw=['lab', 'guard test', 'audit log', 'finalize', 'testing guards', '503 Service Unavailable', 'assignments', 'solutions']),

    part('recap', '🧭', 'The chapter in one walk', '''
<p>A request arrives with <code>DELETE /menu/2</code>. Middleware gives it a number and knows only the path. Express finds the route, and from now on Nest knows the method. The guards are asked, first the global one. It reads the labels on the method, finds no <code>@Public()</code>, checks the key and writes the name of the owner on the request. The interceptors go in, layer by layer, and one starts a stopwatch. The pipes take the pieces out of the request, the last argument first, and turn the text 2 into the number 2. Your method runs. Its value flows back through the layers, the stopwatch stops, and JSON leaves the building.</p>
<p>If anybody on this way throws an error, the rest is skipped. The nearest filter that knows the error writes the answer, first at the method, then at the controller, then for the whole app.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>400, but you expected 401</td><td>the check of the key sits in the method or in an interceptor, not in a guard</td></tr>
<tr><td>a new route is open to everybody</td><td>the guard is not global, or it hangs on a path in middleware</td></tr>
<tr><td>a guard has <code>undefined</code> instead of its service</td><td>it was made with <code>new</code> in <code>main.ts</code>. Use <code>APP_GUARD</code></td></tr>
<tr><td>your own error becomes 500 although there is a filter</td><td>a filter for everything is asked first. Change the order</td></tr>
<tr><td>failed requests are missing in the log</td><td><code>tap(fn)</code> listens only for values</td></tr>
<tr><td>a client gets 504 and the server stays busy</td><td>the interceptor stopped waiting, the work goes on</td></tr>
<tr><td>a value is changed twice</td><td>the same pipe at two levels</td></tr></table></div>
<p>The pipe for a new dish was written by hand, field by field. The next chapter replaces it with a schema, and from the same schema come the types, the documentation and the check of the settings.</p>
''', kw=['recap', 'summary', 'troubleshooting NestJS', 'NestJS request order']),
]

INFO = {'title': 'A day at the airport', 'panels': [
    panel([['e', '🚪'], ['t', 'use(req, res, next)', {'b': 1, 'size': 11}]], 'The door', 'Everybody gets a number.', 'It knows only the path.'),
    panel([['e', '💂'], ['t', 'canActivate(context)', {'b': 1, 'size': 11}]], 'The guard', 'Reads the ticket and the sign.', 'Closed unless marked public.'),
    panel([['e', '🧪'], ['t', 'transform(value)', {'b': 1, 'size': 11}]], 'The table', 'Turn it or refuse it.', 'The method gets clean values.'),
    panel([['e', '🎁'], ['t', 'next.handle().pipe(...)', {'b': 1, 'size': 11}]], 'The clerk', 'Goes in and comes out.', 'Errors go to the filter.')],
    'remember': 'Middleware, guards, interceptors, pipes, your method, and the interceptors again on the way out. An error at any point jumps to the nearest filter. Locks are global guards, and exceptions carry a sign.'}

REAL = [
    ['🔓', 'A letter in disguise, December 2025', 'Advisory <a href="https://advisories.gitlab.com/npm/@nestjs/platform-fastify/CVE-2025-69211/" target="_blank" rel="noopener">CVE-2025-69211</a> describes how middleware for a path was skipped in the Fastify adapter of Nest before version 11.1.11. Guards hang on methods and not on paths.'],
    ['🧾', 'The Next.js middleware hole, March 2025', 'An internal header let requests pass without middleware. The <a href="https://vercel.com/blog/postmortem-on-next-js-middleware-bypass" target="_blank" rel="noopener">report by Vercel</a> names the dates and the fixed versions, and advises against middleware as the only protection of a route.'],
    ['📖', 'The official order', 'The page <a href="https://docs.nestjs.com/faq/request-lifecycle" target="_blank" rel="noopener">Request lifecycle</a> in the documentation of Nest lists all stations. The outputs in this chapter show the same order.'],
]

SAY = [
    say('top', 'Welcome', 'A request passes several stations before your method runs. This chapter shows each station and the order in which they stand.',
        'आपके method से पहले request कई stations से गुज़रती है। यह chapter हर station और उनका क्रम दिखाता है।',
        'ನಿಮ್ಮ method ಗೆ ಮೊದಲು request ಹಲವು stations ದಾಟುತ್ತದೆ. ಈ chapter ಪ್ರತಿ station ಮತ್ತು ಅವುಗಳ ಕ್ರಮ ತೋರಿಸುತ್ತದೆ.',
        'ଆପଣଙ୍କ method ପୂର୍ବରୁ request ଅନେକ station ଦେଇ ଯାଏ। ଏହି chapter ପ୍ରତି station ଓ କ୍ରମ ଦେଖାଏ।',
        'يمر الطلب بعدة محطات قبل أن تعمل دالتك. يعرض هذا الفصل كل محطة وترتيبها.',
        'Eine Anfrage durchläuft mehrere Stationen, bevor deine Methode läuft. Dieses Kapitel zeigt jede Station und ihre Reihenfolge.'),
    say('tour', 'The way', 'Middleware, guard, interceptor, pipe, method, and the interceptor again. An error jumps to the filter.',
        'Middleware, guard, interceptor, pipe, method, और फिर interceptor। Error सीधे filter के पास जाता है।',
        'Middleware, guard, interceptor, pipe, method, ಮತ್ತೆ interceptor. Error ನೇರವಾಗಿ filter ಗೆ ಹೋಗುತ್ತದೆ.',
        'Middleware, guard, interceptor, pipe, method, ପୁଣି interceptor। Error ସିଧା filter ପାଖକୁ ଯାଏ।',
        'الوسيط ثم الحارس ثم المعترض ثم الأنبوب ثم الدالة ثم المعترض مرة أخرى. يقفز الخطأ إلى المرشح.',
        'Middleware, Guard, Interceptor, Pipe, Methode und wieder der Interceptor. Ein Fehler springt zum Filter.'),
    say('middleware', 'Middleware', 'Middleware is the porter at the door. It gives everybody a number, but it is not a lock.',
        'Middleware दरवाज़े का porter है। वह सबको number देता है, पर वह ताला नहीं है।',
        'Middleware ಬಾಗಿಲಿನ porter. ಎಲ್ಲರಿಗೂ number ಕೊಡುತ್ತದೆ, ಆದರೆ ಅದು ಬೀಗ ಅಲ್ಲ.',
        'Middleware ଦ୍ୱାରର porter। ସମସ୍ତଙ୍କୁ number ଦିଏ, କିନ୍ତୁ ଏହା ତାଲା ନୁହେଁ।',
        'الوسيط هو البواب. يعطي الجميع رقماً، لكنه ليس قفلاً.',
        'Middleware ist der Pförtner. Er gibt jedem eine Nummer, aber er ist kein Schloss.'),
    say('guards', 'Guards', 'A guard reads the ticket and the sign on the door. Keep every door closed and mark the open ones.',
        'Guard ticket और दरवाज़े का sign पढ़ता है। हर दरवाज़ा बंद रखें और खुले वालों पर निशान लगाएँ।',
        'Guard ticket ಮತ್ತು ಬಾಗಿಲಿನ sign ಓದುತ್ತದೆ. ಎಲ್ಲ ಬಾಗಿಲು ಮುಚ್ಚಿಡಿ, ತೆರೆದವಕ್ಕೆ ಗುರುತು ಹಾಕಿ.',
        'Guard ticket ଓ ଦ୍ୱାରର sign ପଢ଼େ। ସବୁ ଦ୍ୱାର ବନ୍ଦ ରଖନ୍ତୁ, ଖୋଲାକୁ ଚିହ୍ନ ଦିଅନ୍ତୁ।',
        'يقرأ الحارس التذكرة واللافتة على الباب. أبق كل الأبواب مغلقة وضع علامة على المفتوحة.',
        'Ein Guard liest die Karte und das Schild an der Tür. Halte alle Türen zu und markiere die offenen.'),
    say('pipes', 'Pipes', 'A pipe turns one value into a better one, or it refuses it with a clear reason.',
        'Pipe एक value को बेहतर बनाता है, या साफ़ कारण बताकर मना करता है।',
        'Pipe ಒಂದು value ಅನ್ನು ಉತ್ತಮಗೊಳಿಸುತ್ತದೆ, ಅಥವಾ ಸ್ಪಷ್ಟ ಕಾರಣ ಹೇಳಿ ನಿರಾಕರಿಸುತ್ತದೆ.',
        'Pipe ଗୋଟିଏ value କୁ ଭଲ କରେ, କିମ୍ବା ସ୍ପଷ୍ଟ କାରଣ ସହ ମନା କରେ।',
        'يحوّل الأنبوب القيمة إلى قيمة أفضل أو يرفضها مع سبب واضح.',
        'Eine Pipe macht aus einem Wert einen besseren, oder sie lehnt ihn mit klarem Grund ab.'),
    say('interceptors', 'Interceptors', 'An interceptor meets the request twice. It can measure, pack the answer, or answer by itself.',
        'Interceptor request से दो बार मिलता है। वह समय नाप सकता है, जवाब pack कर सकता है, या खुद जवाब दे सकता है।',
        'Interceptor request ಅನ್ನು ಎರಡು ಬಾರಿ ನೋಡುತ್ತದೆ. ಅಳೆಯಬಹುದು, ಉತ್ತರ pack ಮಾಡಬಹುದು, ತಾನೇ ಉತ್ತರಿಸಬಹುದು.',
        'Interceptor request କୁ ଦୁଇଥର ଦେଖେ। ମାପିପାରେ, ଉତ୍ତର pack କରିପାରେ, ନିଜେ ଉତ୍ତର ଦେଇପାରେ।',
        'يقابل المعترض الطلب مرتين. يمكنه القياس أو تغليف الجواب أو الإجابة بنفسه.',
        'Ein Interceptor trifft die Anfrage zweimal. Er kann messen, die Antwort einpacken oder selbst antworten.'),
    say('filters', 'Filters', 'A filter turns errors into answers. Expected errors show their text, surprises go into the log.',
        'Filter errors को जवाब में बदलता है। अपेक्षित errors अपना text दिखाते हैं, अचानक वाले log में जाते हैं।',
        'Filter errors ಅನ್ನು ಉತ್ತರಗಳಾಗಿ ಮಾಡುತ್ತದೆ. ನಿರೀಕ್ಷಿತ errors ತಮ್ಮ text ತೋರಿಸುತ್ತವೆ, ಅನಿರೀಕ್ಷಿತವು log ಗೆ ಹೋಗುತ್ತವೆ.',
        'Filter error କୁ ଉତ୍ତରରେ ବଦଳାଏ। ଜଣା error ନିଜ text ଦେଖାଏ, ଅଜଣା log କୁ ଯାଏ।',
        'يحوّل المرشح الأخطاء إلى إجابات. الأخطاء المتوقعة تعرض نصها، والمفاجآت تذهب إلى السجل.',
        'Ein Filter macht aus Fehlern Antworten. Erwartete Fehler zeigen ihren Text, Überraschungen kommen ins Log.'),
    say('levels', 'Levels', 'Stations stand at three levels. On the way in the largest comes first, and for errors the nearest comes first.',
        'Stations तीन levels पर होते हैं। अंदर जाते समय सबसे बड़ा पहले, और errors के लिए सबसे पास वाला पहले।',
        'Stations ಮೂರು levels ನಲ್ಲಿವೆ. ಒಳಗೆ ಹೋಗುವಾಗ ದೊಡ್ಡದು ಮೊದಲು, errors ಗೆ ಹತ್ತಿರದ್ದು ಮೊದಲು.',
        'Station ତିନି level ରେ ଥାଏ। ଭିତରକୁ ଯିବାବେଳେ ବଡ଼ଟି ପ୍ରଥମେ, error ପାଇଁ ନିକଟତମ ପ୍ରଥମେ।',
        'تقف المحطات على ثلاثة مستويات. عند الدخول الأكبر أولاً، وعند الأخطاء الأقرب أولاً.',
        'Stationen stehen auf drei Ebenen. Auf dem Weg hinein kommt die größte zuerst, bei Fehlern die nächste.'),
    say('lab', 'Lab', 'Put the stations into your notes service, then test a guard with a clock that you can turn.',
        'Stations को अपनी notes service में लगाएँ, फिर एक guard को बदलने वाली घड़ी से test करें।',
        'Stations ಅನ್ನು ನಿಮ್ಮ notes service ಗೆ ಹಾಕಿ, ನಂತರ ತಿರುಗಿಸಬಹುದಾದ ಗಡಿಯಾರದಿಂದ guard ಅನ್ನು test ಮಾಡಿ.',
        'Station ଗୁଡ଼ିକୁ ନିଜ notes service ରେ ଲଗାନ୍ତୁ, ପରେ ବଦଳାଯାଉଥିବା ଘଣ୍ଟା ସହ guard test କରନ୍ତୁ।',
        'ضع المحطات في خدمة الملاحظات، ثم اختبر حارساً بساعة يمكنك تدويرها.',
        'Baue die Stationen in deinen Notizdienst ein und teste dann einen Guard mit einer Uhr, die du stellen kannst.'),
    say('recap', 'Recap', 'Follow one request from the door to the answer, and use the table when something looks odd.',
        'एक request को दरवाज़े से जवाब तक follow करें, और कुछ अजीब लगे तो table देखें।',
        'ಒಂದು request ಅನ್ನು ಬಾಗಿಲಿನಿಂದ ಉತ್ತರದವರೆಗೆ ಅನುಸರಿಸಿ, ವಿಚಿತ್ರವೆನಿಸಿದರೆ table ನೋಡಿ.',
        'ଗୋଟିଏ request କୁ ଦ୍ୱାରରୁ ଉତ୍ତର ଯାଏ ଅନୁସରଣ କରନ୍ତୁ, ଅଜବ ଲାଗିଲେ table ଦେଖନ୍ତୁ।',
        'تتبع طلباً واحداً من الباب إلى الجواب، واستخدم الجدول عندما يبدو شيء غريباً.',
        'Folge einer Anfrage von der Tür bis zur Antwort und nutze die Tabelle, wenn etwas seltsam aussieht.'),
    say('practice', 'Practice', 'Write the rules of the pipeline yourself. Each exercise checks your code at once.',
        'Pipeline के नियम खुद लिखें। हर exercise आपका code तुरंत जाँचता है।',
        'Pipeline ನಿಯಮಗಳನ್ನು ನೀವೇ ಬರೆಯಿರಿ. ಪ್ರತಿ exercise ನಿಮ್ಮ code ಅನ್ನು ತಕ್ಷಣ ಪರೀಕ್ಷಿಸುತ್ತದೆ.',
        'Pipeline ର ନିୟମ ନିଜେ ଲେଖନ୍ତୁ। ପ୍ରତି exercise ଆପଣଙ୍କ code ତୁରନ୍ତ ଯାଞ୍ଚ କରେ।',
        'اكتب قواعد المسار بنفسك. يفحص كل تمرين شيفرتك فوراً.',
        'Schreibe die Regeln der Pipeline selbst. Jede Übung prüft deinen Code sofort.'),
]

QUIZ = spread([
    quiz('e', 'Which station runs first for every request?', ['Middleware', 'A guard', 'A pipe', 'An exception filter'], 0, 'The porter.', 'Middleware runs in Express, before Nest knows the method. A guard feels like the first check, but it waits until the route is found. A pipe comes later, and a filter only runs after an error.'),
    quiz('e', 'What can a pipe do with a value?', ['Return it, changed or not, or throw an error', 'Send the answer to the client', 'Choose another method', 'Measure how long the method takes'], 0, 'The table in the laboratory.', 'A pipe works on one value for one argument. Measuring belongs to an interceptor, and choosing a method to the router. Sending an answer would bypass the filters.'),
    quiz('e', 'A guard returns <code>false</code>. What does the client get?', ['403', '401', '404', '200 with an empty body'], 0, 'Nest chooses the number for you.', 'False always becomes 403 Forbidden resource. For a caller who is not logged in you want 401, so throw an UnauthorizedException instead of returning false.'),
    quiz('m', 'A request has no key and also a broken body. A guard checks the key, a pipe checks the body. Which status comes back?', ['401', '400', '500', 'Both in one answer'], 0, 'Who stands in front?', 'Guards run before pipes, so the body is never looked at. This also saves work, since a stranger cannot make you check large bodies.'),
    quiz('m', 'Why is a lock in middleware for the path <code>admin</code> weaker than a guard on the method?', ['The same method may be reachable under another address', 'Middleware cannot send a status', 'Middleware runs after the method', 'A guard is encrypted'], 0, 'The lock hangs on an address.', 'A second path or another spelling reaches the same method. A guard stands directly before the method. Middleware can send a status, so that is not the difference.'),
    quiz('m', 'You want a service injected into a global guard. How do you register it?', ['As a provider with the name <code>APP_GUARD</code>', '<code>app.useGlobalGuards(new MyGuard())</code>', 'In <code>forRoutes()</code>', 'With <code>@Catch()</code>'], 0, 'Who must make the object?', 'Only what the container makes gets its wishes. With new you make the object yourself and must hand in everything. forRoutes is for middleware and @Catch for filters.'),
    quiz('m', 'Which code changes every answer into <code>{ data: ... }</code>?', ['<code>next.handle().pipe(map(data => ({ data })))</code>', '<code>next.handle().pipe(tap(data => ({ data })))</code>', '<code>return { data: next.handle() }</code>', '<code>next({ data })</code>'], 0, 'Look, or change?', 'map returns a new value. tap only looks, and its result is thrown away, which makes it a tempting mistake. The third one packs the Observable itself.'),
    quiz('m', 'An interceptor has only <code>tap(() => log("ok"))</code>. The method throws. What is in the log from this interceptor?', ['Nothing', 'ok', 'The error text', 'ok, two times'], 0, 'Which kind of thing flows?', 'The function in tap runs for values. For errors use catchError and throw again, or give tap an object with a function for errors.'),
    quiz('h', 'You register <code>[MenuFilter, LastFilter]</code> as APP_FILTER in this order, and LastFilter has empty brackets. Who handles a DishNotFound?', ['LastFilter', 'MenuFilter', 'Both, one after another', 'The filter of Nest'], 0, 'The list is read from the end.', 'The filter added last is asked first, and it takes everything. Only one filter handles an error. Put the general one at the beginning of the list.'),
    quiz('h', 'An interceptor uses <code>timeout(300)</code> and the method needs 800 ms. What happens to the method?', ['It runs to its end', 'It is stopped after 300 ms', 'It is started again', 'It is never started'], 0, 'Who can break off a function?', 'Only the waiting ends. The work goes on and may hold a connection. Put a limit on the slow thing itself too, for example on the database query.'),
    quiz('h', 'In which order run the parts for a route with global and route level guards and interceptors?', ['Global guard, route guard, global interceptor, route interceptor', 'Global guard, global interceptor, route guard, route interceptor', 'Route guard, global guard, route interceptor, global interceptor', 'Global interceptor, global guard, route interceptor, route guard'], 0, 'First the kind, then the level.', 'All guards at all levels are done before the first interceptor. The second answer sorts by level first, which feels natural and is wrong.'),
    quiz('x', 'A pipe that multiplies a price by 100 is registered as APP_PIPE and also with @UsePipes above the controller. The caller sends 80. What arrives in the method?', ['800000', '8000', '80', 'An error at the start'], 0, 'Levels are added.', 'Nothing replaces anything, so it runs twice. 80 times 100 times 100 is 800000. No warning appears. Pipes that change a value belong to one level.'),
    quiz('x', 'After <code>const s = next.handle();</code> you write <code>console.log("done")</code> and return s. When does the line run?', ['Before the method', 'After the method', 'After the answer was sent', 'Never'], 0, 'What starts the water?', 'handle() only gives an Observable. The method runs when Nest subscribes to it, and that happens after your interceptor has returned. Whatever should run later must hang inside pipe(...).'),
])

CALC = [
    calc('e', 'A service has 40 routes. Each one begins with 4 lines for the key and 6 lines for the body. How many of these lines disappear when a guard and a pipe do the work?', '400', 'Lines for one route first.', ['<span class="eq">4 + 6 = 10</span>', '<span class="eq">40 × 10 = 400</span>']),
    calc('e', 'There are 2 global guards, 1 on the controller and 1 on the method. All say yes. How many guard calls happen for 25 requests to this method?', '100', 'Levels are added.', ['<span class="eq">2 + 1 + 1 = 4</span>', '<span class="eq">25 × 4 = 100</span>']),
    calc('m', 'A method has 3 arguments that come from the address. There is 1 global pipe and 1 pipe on the controller, and the first argument has 2 pipes of its own. How many times is a transform method called for one good request?', '8', 'The general ones see every argument.', ['<span class="eq">2 × 3 = 6</span>', '<span class="eq">6 + 2 = 8</span>']),
    calc('m', 'Three interceptors each write one line on the way in and one line with tap on the way out. How many lines are written when the method throws an error?', '3', 'What does tap do with an error?', ['On the way in all three write, which makes 3.', 'On the way out an error flows, and tap(fn) is silent, so 0 are added.', '<span class="eq">3 + 0 = 3</span>']),
    calc('h', 'An interceptor gives up after 300 ms. The method needs 900 ms and holds one database connection during that time. A new request comes every 100 ms. How many connections are busy at the same time once this has run for a while?', '9', 'The work does not stop when the client gets 504.', ['Each request holds its connection for 900 ms, no matter what the client was told.', '<span class="eq">900 ÷ 100 = 9</span>']),
    calc('h', 'A short memory keeps an answer for 1 second. 50 requests per second ask for the same address, spread evenly, for 60 seconds. The method runs once whenever the memory is empty. About how many of the 3,000 requests are answered without the method?', '2940', 'How often does the memory run out in a minute?', ['The method runs about once a second, which makes 60 times.', '<span class="eq">50 × 60 − 60 = 2940</span>']),
]

EX = [
    ex('stamps', 'e', 'Which stamps does it get', '<p>Write <code>stamps(stopAt)</code>. The stations are <code>middleware</code>, <code>guard</code>, <code>in</code>, <code>pipe</code>, <code>handler</code> and <code>out</code>. A request gets a stamp from each station it reaches. If one station throws an error, its name is in <code>stopAt</code>. It still stamps, and then only <code>filter</code> follows. With <code>null</code> nothing goes wrong.</p>',
       'function stamps(stopAt) {\n  \n}\n',
       [('stamps(null)', ['middleware', 'guard', 'in', 'pipe', 'handler', 'out']), ('stamps("guard")', ['middleware', 'guard', 'filter']), ('stamps("handler")', ['middleware', 'guard', 'in', 'pipe', 'handler', 'filter'])],
       'function stamps(stopAt) {\n  const all = ["middleware", "guard", "in", "pipe", "handler", "out"];\n  if (stopAt === null) return all;\n  return [...all.slice(0, all.indexOf(stopAt) + 1), "filter"];\n}',
       hint='Find the place of the station and cut the list behind it.', why='If you can write this function, you can predict the log of any request.'),
    ex('sign', 'm', 'Read the sign', '<p>Write <code>mayPass(sign, person)</code>. <code>sign</code> is <code>{ onMethod, onClass }</code>, where each is <code>"public"</code>, the name of a role, or <code>undefined</code>. The sign on the method wins over the sign on the class. Without any sign, a person is needed, but any role will do. <code>person</code> is <code>null</code> or <code>{ role }</code>. Return the status 200, 401 or 403.</p>',
       'function mayPass(sign, person) {\n  \n}\n',
       [('mayPass({ onMethod: "public" }, null)', 200), ('mayPass({}, null)', 401), ('mayPass({}, { role: "cook" })', 200), ('mayPass({ onClass: "admin" }, { role: "cook" })', 403), ('mayPass({ onMethod: "public", onClass: "admin" }, null)', 200), ('mayPass({ onMethod: "admin", onClass: "public" }, null)', 401)],
       'function mayPass(sign, person) {\n  const need = sign.onMethod ?? sign.onClass;\n  if (need === "public") return 200;\n  if (!person) return 401;\n  return need && need !== person.role ? 403 : 200;\n}',
       hint='First find the sign that counts. Then ask about the person, and only then about the role.', why='This is getAllAndOverride and a guard in five lines.'),
    ex('onion', 'h', 'Build the onion', '<p>Write <code>wrapAll(layers, core)</code>. Each layer is a function that receives <code>next</code> and returns a result. <code>core</code> is the method in the middle. The first layer in the list is the outer one. Return a function without arguments that runs everything.</p>',
       'function wrapAll(layers, core) {\n  \n}\n',
       [('wrapAll([n => "a(" + n() + ")", n => "b(" + n() + ")"], () => "x")()', 'a(b(x))'), ('wrapAll([], () => 7)()', 7), ('wrapAll([n => "early", n => "b" + n()], () => "x")()', 'early')],
       'function wrapAll(layers, core) {\n  return layers.reduceRight((next, layer) => () => layer(next), core);\n}',
       hint='Begin with the core and go over the list from the end.', why='Nest does the same with interceptors, only with Observables between the layers.'),
    ex('pick', 'x', 'Find the filter', '<p>Write <code>pickFilter(filters, error)</code>. <code>filters</code> has the lists <code>global</code>, <code>controller</code> and <code>route</code>. Each entry is <code>{ name, catches }</code>, and <code>catches</code> is a list of names. An empty list means everything. <code>error</code> is the list of its class names, for example <code>["NotFound", "HttpException", "Error"]</code>. Ask the route first, then the controller, then global, and in each list start at the end. Return the name of the filter, or <code>"nest"</code>.</p>',
       'function pickFilter(filters, error) {\n  \n}\n',
       [('pickFilter({ global: [{ name: "Last", catches: [] }, { name: "Menu", catches: ["Dish"] }], controller: [], route: [] }, ["Dish", "Error"])', 'Menu'),
        ('pickFilter({ global: [{ name: "Menu", catches: ["Dish"] }, { name: "Last", catches: [] }], controller: [], route: [] }, ["Dish", "Error"])', 'Last'),
        ('pickFilter({ global: [{ name: "Last", catches: [] }], controller: [], route: [{ name: "Http", catches: ["HttpException"] }] }, ["NotFound", "HttpException", "Error"])', 'Http'),
        ('pickFilter({ global: [], controller: [{ name: "Menu", catches: ["Dish"] }], route: [] }, ["Error"])', 'nest')],
       'function pickFilter(filters, error) {\n  const order = [filters.route, filters.controller, filters.global].flatMap(list => list.toReversed());\n  const hit = order.find(f => f.catches.length === 0 || f.catches.some(name => error.includes(name)));\n  return hit ? hit.name : "nest";\n}',
       hint='Put the three lists behind each other, each one turned around, and take the first that fits.', why='With this rule in your head, a filter that is never called is a short search.'),
]

T = {
    'slug': 'nest-pipeline', 'title': 'The NestJS request pipeline: middleware, guards, pipes, interceptors and exception filters', 'short': 'NestJS request pipeline', 'emoji': '🛂',
    'module': MODULE, 'minutes': 70, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz2.js'], 'added': '2026-12-25',
    'lead': 'Before your method runs, a request passes several stations, and each has one job. One gives it a number, one asks who is there, one checks the values, one measures the time, and one turns errors into calm answers. This chapter lets every station leave a stamp, so you can see the order with your own eyes. Then it builds each of them for the menu service and shows what goes wrong when a job is given to the wrong station.',
    'desc': 'The NestJS 12 request lifecycle in real order: middleware with configure and forRoutes, guards with ExecutionContext, Reflector and APP_GUARD, a Public decorator, pipes such as ParseIntPipe and DefaultValuePipe and your own PipeTransform, interceptors with rxjs map, tap, catchError and timeout, exception filters with @Catch and APP_FILTER, global, controller and route level, custom parameter decorators, and why a lock does not belong in middleware.',
    'summary': 'Five requests with stamps from every station, a request id for all routes, a global guard with a sign for public routes, pipes that repair the empty POST, interceptors that measure, pack, cache and give up, filters for your own errors in the right and in the wrong order, and all levels in one trace.',
    'keywords': ['NestJS', 'request lifecycle', 'middleware', 'guard', 'pipe', 'interceptor', 'exception filter', 'APP_GUARD', 'Reflector', 'ExecutionContext', 'rxjs', 'ParseIntPipe', 'createParamDecorator', 'validation'],
    'qa_intro': 'The order of the stations decides which error a client sees, and that can be tested. The parts on guards, pipes and filters show what to send, which status must win and what an answer must never contain.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
