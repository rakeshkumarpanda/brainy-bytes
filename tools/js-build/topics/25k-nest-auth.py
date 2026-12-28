# Chapter: login and rights in NestJS 12. @nestjs/jwt, global guards, permissions, owner checks in the query, refresh
# token rotation, limits with @nestjs/throttler and Redis, and the official package @nestjs/authentication 1.1.0.
# Every program is compiled with tsc and run. Widgets: assets/nodeviz2.js (ndorder, ndgate, ndrefresh, ndguess).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}
CALL = r'''
export async function call(method, path, { body, token, headers = {}, quiet = false } = {}) {
  const res = await fetch(process.env.BASE + path, {
    method,
    headers: { ...(body !== undefined && { "content-type": "application/json" }), ...(token && { authorization: `Bearer ${token}` }), ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await res.text();
  if (!quiet) console.log(`${method} ${path}`.padEnd(22), res.status, text.length > 110 ? text.slice(0, 110) + "..." : text);
  return { status: res.status, headers: res.headers, data: text ? JSON.parse(text) : undefined };
}
export const login = async (email, password) => (await call("POST", "/auth/login", { body: { email, password }, quiet: true })).data.accessToken;
'''
MAIN = r'''
import "reflect-metadata";
import { StandardSchemaValidationPipe } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule);
app.useGlobalPipes(new StandardSchemaValidationPipe());                // without it, the schemas at @Body are only notes
app.enableShutdownHooks();
await app.listen(Number(process.env.PORT ?? 3000));
'''
PW = r'''
import { randomBytes, scrypt, timingSafeEqual } from "node:crypto";
import { promisify } from "node:util";

const derive = promisify(scrypt) as (password: string, salt: Buffer, length: number, cost: object) => Promise<Buffer>;
const COST = { N: 2 ** 17, r: 8, p: 1, maxmem: 256 * 1024 * 1024 };

export async function hashPassword(password: string) {
  const salt = randomBytes(16);
  return `${salt.toString("base64url")}.${(await derive(password, salt, 32, COST)).toString("base64url")}`;
}
export async function checkPassword(password: string, stored: string) {
  const [salt, key] = stored.split(".").map(part => Buffer.from(part, "base64url")) as [Buffer, Buffer];
  return timingSafeEqual(await derive(password, salt, key.length, COST), key);
}
'''
USERS = r'''
import { Injectable, OnModuleInit } from "@nestjs/common";
import { hashPassword } from "./passwords.js";

export type Role = "admin" | "kitchen" | "customer";
export interface User { id: number; email: string; role: Role; hash: string }

@Injectable()
export class UsersService implements OnModuleInit {               // a table in a real service, see the last chapter
  private readonly users: User[] = [];
  async onModuleInit() {
    this.users.push(
      { id: 7, email: "ravi@menu.test", role: "customer", hash: await hashPassword("two idlis please") },
      { id: 8, email: "asha@menu.test", role: "admin", hash: await hashPassword("correct horse battery") },
    );
  }
  byEmail(email: string) { return this.users.find(u => u.email === email.trim().toLowerCase()); }
}
'''
ASVC = r'''
import { Injectable, UnauthorizedException } from "@nestjs/common";
import { JwtService } from "@nestjs/jwt";
import { checkPassword, hashPassword } from "./passwords.js";
import { UsersService } from "./users.service.js";

const DUMMY = await hashPassword("nobody has this password");       // made once, when the app starts

@Injectable()
export class AuthService {
  constructor(private readonly users: UsersService, private readonly jwt: JwtService) {}

  async login(email: string, password: string) {
    const user = this.users.byEmail(email);
    const good = await checkPassword(password, user?.hash ?? DUMMY);   // always do the slow work
    if (!user || !good) throw new UnauthorizedException("Wrong e-mail or password");
    return { accessToken: await this.jwt.signAsync({ sub: String(user.id), role: user.role }) };
  }
}
'''
ACTL = r'''
import { Body, Controller, HttpCode, Post } from "@nestjs/common";
import { z } from "zod";
import { Public } from "./auth.guard.js";
import { AuthService } from "./auth.service.js";

const Login = z.strictObject({ email: z.string().max(200), password: z.string().min(1).max(200) });

@Controller("auth")
export class AuthController {
  constructor(private readonly auth: AuthService) {}

  @Public() @HttpCode(200) @Post("login")
  login(@Body({ schema: Login }) body: z.infer<typeof Login>) { return this.auth.login(body.email, body.password); }
}
'''
GUARD = r'''
import { CanActivate, createParamDecorator, ExecutionContext, Injectable, UnauthorizedException } from "@nestjs/common";
import { Reflector } from "@nestjs/core";
import { JwtService } from "@nestjs/jwt";
import type { Request } from "express";
import type { Role } from "./users.service.js";

export interface Me { id: number; role: Role }
type AuthRequest = Request & { user?: Me };

export const Public = Reflector.createDecorator<boolean>({ transform: () => true });
export const CurrentUser = createParamDecorator((_: unknown, context: ExecutionContext) =>
  context.switchToHttp().getRequest<AuthRequest>().user);

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(private readonly reflector: Reflector, private readonly jwt: JwtService) {}

  async canActivate(context: ExecutionContext) {
    if (this.reflector.getAllAndOverride(Public, [context.getHandler(), context.getClass()])) return true;
    const req = context.switchToHttp().getRequest<AuthRequest>();
    const [scheme, token] = (req.headers.authorization ?? "").split(" ");
    if (scheme !== "Bearer" || !token) throw new UnauthorizedException("Please log in");
    try {
      const claims = await this.jwt.verifyAsync<{ sub: string; role: Role }>(token);
      req.user = { id: Number(claims.sub), role: claims.role };
    } catch { throw new UnauthorizedException("This token is not valid"); }
    return true;
  }
}
'''
AMOD = r'''
import { Module } from "@nestjs/common";
import { APP_GUARD } from "@nestjs/core";
import { JwtModule } from "@nestjs/jwt";
import { AuthController } from "./auth.controller.js";
import { AuthGuard } from "./auth.guard.js";
import { AuthService } from "./auth.service.js";
import { UsersService } from "./users.service.js";

const issuer = "https://menu.test", audience = "menu-api";

@Module({
  imports: [JwtModule.registerAsync({ useFactory: () => {
    const secret = process.env.JWT_SECRET ?? "";
    if (secret.length < 32) throw new Error("JWT_SECRET needs at least 32 characters");     // better no start than an open door
    return { secret, signOptions: { algorithm: "HS256", expiresIn: "10m", issuer, audience },
             verifyOptions: { algorithms: ["HS256"], issuer, audience } };
  } })],
  controllers: [AuthController],
  providers: [AuthService, UsersService, { provide: APP_GUARD, useClass: AuthGuard }],
})
export class AuthModule {}
'''
APPM = r'''
import { Controller, Get, Module } from "@nestjs/common";
import { AuthModule } from "./auth.module.js";
import { CurrentUser, type Me, Public } from "./auth.guard.js";

@Controller()
class MenuController {
  @Public() @Get("menu") menu() { return ["Masala dosa", "Idli"]; }
  @Get("me") me(@CurrentUser() user: Me) { return user; }              // no word about security, so it is closed
}
@Module({ imports: [AuthModule], controllers: [MenuController] })
export class AppModule {}
'''
ENV={'JWT_SECRET':'a-secret-for-the-course-0123456789abcdef'}
BASE={'src/passwords.ts':PW,'src/users.service.ts':USERS,'src/auth.service.ts':ASVC,'src/auth.controller.ts':ACTL,'src/auth.guard.ts':GUARD,'src/auth.module.ts':AMOD,'src/app.module.ts':APPM,'src/main.ts':MAIN,'http.mjs':CALL}
CODES['login']=nest({**BASE,'client.mjs':r'''
import { call } from "./http.mjs";
const good = await call("POST", "/auth/login", { body: { email: "Asha@menu.test", password: "correct horse battery" }, quiet: true });
const [, claims] = good.data.accessToken.split(".");
console.log("Asha:", good.status, JSON.parse(Buffer.from(claims, "base64url")));
await call("POST", "/auth/login", { body: { email: "asha@menu.test", password: "guess" } });
await call("POST", "/auth/login", { body: { email: "nobody@menu.test", password: "guess" } });

async function time(email) {
  const start = performance.now();
  for (let i = 0; i < 5; i++) await call("POST", "/auth/login", { body: { email, password: "guess" }, quiet: true });
  return performance.now() - start;
}
await time("warm@menu.test");
const ratio = await time("nobody@menu.test") / await time("asha@menu.test");
console.log("an unknown address takes about as long as a known one:", ratio > 0.6 && ratio < 1.6);
'''},'A login with a password check that takes the same time for everybody',client='node client.mjs',env=ENV,show=['src/passwords.ts','src/users.service.ts','src/auth.service.ts','src/auth.controller.ts','client.mjs'],replace=[(r'iat: \d+',"iat: 1766620800"),(r'exp: \d+','exp: 1766621400')])
CODES['guard']=nest({**BASE,'client.mjs':r'''
import { createHmac } from "node:crypto";
import { call, login } from "./http.mjs";
const token = await login("ravi@menu.test", "two idlis please");
await call("GET", "/menu");
await call("GET", "/me");
await call("GET", "/me", { token });

console.log("\nfive tokens that must not work");
const b64 = value => Buffer.from(JSON.stringify(value)).toString("base64url");
const make = (claims, { alg = "HS256", key = process.env.JWT_SECRET } = {}) => {
  const text = `${b64({ alg, typ: "JWT" })}.${b64(claims)}`;
  return `${text}.${alg === "none" ? "" : createHmac("sha256", key).update(text).digest("base64url")}`;
};
const now = Math.floor(Date.now() / 1000), claims = { sub: "7", role: "admin", iat: now, exp: now + 600, iss: "https://menu.test", aud: "menu-api" };
const [head, , signature] = token.split(".");
await call("GET", "/me", { token: `${head}.${b64(claims)}.${signature}` });        // a new role under the old signature
await call("GET", "/me", { token: make(claims, { key: "another secret" }) });
await call("GET", "/me", { token: make(claims, { alg: "none" }) });
await call("GET", "/me", { token: make({ ...claims, aud: "newsletter" }) });         // right key, made for another service
await call("GET", "/me", { token: make({ ...claims, exp: now - 1 }) });
'''},'One guard for the whole app',client='node client.mjs',env=ENV,show=['src/auth.guard.ts','src/auth.module.ts','src/app.module.ts','src/main.ts','client.mjs'])

ROLES=r'''
import { CanActivate, ExecutionContext, ForbiddenException, Injectable } from "@nestjs/common";
import { Reflector } from "@nestjs/core";
import type { Role } from "./users.service.js";

export type Permission = "menu:write" | "orders:cook" | "reports:read";
const MAY: Record<Role, readonly Permission[]> = {                    // the whole policy on one screen
  customer: [],
  kitchen: ["orders:cook"],
  admin: ["menu:write", "orders:cook", "reports:read"],
};
export const Needs = Reflector.createDecorator<Permission>();

@Injectable()
export class PermissionGuard implements CanActivate {
  constructor(private readonly reflector: Reflector) {}
  canActivate(context: ExecutionContext) {
    const needed = this.reflector.getAllAndOverride(Needs, [context.getHandler(), context.getClass()]);
    if (!needed) return true;
    const role: Role | undefined = context.switchToHttp().getRequest().user?.role;
    if (role && Object.hasOwn(MAY, role) && MAY[role].includes(needed)) return true;
    throw new ForbiddenException(`This needs the right ${needed}`);
  }
}
'''
USERS3=USERS.replace('''hash: await hashPassword("correct horse battery") },
''','''hash: await hashPassword("correct horse battery") },
      { id: 9, email: "meena@menu.test", role: "kitchen", hash: await hashPassword("more coconut chutney") },
''')
RAPP=r'''
import { Controller, Delete, Get, Module, Param, ParseIntPipe, Post } from "@nestjs/common";
import { APP_GUARD } from "@nestjs/core";
import { AuthModule } from "./auth.module.js";
import { Public } from "./auth.guard.js";
import { Needs, PermissionGuard } from "./permission.guard.js";

@Controller("menu") @Needs("menu:write")                              // counts for every route below that says nothing else
class MenuController {
  @Public() @Get() menu() { return ["Masala dosa", "Idli"]; }          // public, but does the class still ask for a right
  @Delete(":id") remove(@Param("id", ParseIntPipe) id: number) { return { removed: id }; }
}
@Controller("orders")
class OrdersController {
  @Get("mine") mine() { return []; }                                   // signed in is enough
  @Needs("orders:cook") @Post(":id/ready") ready(@Param("id", ParseIntPipe) id: number) { return { ready: id }; }
}
@Module({ imports: [AuthModule], controllers: [MenuController, OrdersController],
  providers: [{ provide: APP_GUARD, useClass: PermissionGuard }] })     // AuthModule is imported, so its guard runs first
export class AppModule {}
'''
RFILES={**BASE,'src/users.service.ts':USERS3,'src/permission.guard.ts':ROLES,'src/app.module.ts':RAPP}
RCL=r'''
import { call, login } from "./http.mjs";
const who = { nobody: undefined, Ravi: await login("ravi@menu.test", "two idlis please"),
  Meena: await login("meena@menu.test", "more coconut chutney"), Asha: await login("asha@menu.test", "correct horse battery") };
const routes = [["GET", "/menu"], ["DELETE", "/menu/2"], ["GET", "/orders/mine"], ["POST", "/orders/1/ready"]];
console.log("".padEnd(24) + Object.keys(who).map(n => n.padEnd(8)).join(""));
for (const [method, path] of routes) {
  let line = `${method} ${path}`.padEnd(24);
  for (const token of Object.values(who)) line += String((await call(method, path, { token, quiet: true })).status).padEnd(8);
  console.log(line);
}
await call("DELETE", "/menu/2", { token: who.Ravi });
'''
CODES['roles']=nest({**RFILES,'client.mjs':RCL},'One table of rights and a guard that reads it',client='node client.mjs',env=ENV,show=['src/permission.guard.ts','src/app.module.ts','client.mjs'])
CODES['order']=CODES['roles']; CODES['order']['label']='Two guards in two modules, and a surprise'
AMOD2=AMOD.replace('import { UsersService }','import { PermissionGuard } from "./permission.guard.js";\nimport { UsersService }').replace('''providers: [AuthService, UsersService, { provide: APP_GUARD, useClass: AuthGuard }],''','''providers: [AuthService, UsersService,
    { provide: APP_GUARD, useClass: AuthGuard },                      // first who it is
    { provide: APP_GUARD, useClass: PermissionGuard }],               // then what this person may do''')
ROLES2=ROLES.replace('''import type { Role }''','''import { Public } from "./auth.guard.js";
import type { Role }''').replace('''    const needed = this''','''    if (this.reflector.get(Public, context.getHandler())) return true;       // the sign on the method beats the one on the class
    const needed = this''')
RAPP2=RAPP.replace(''',
  providers: [{ provide: APP_GUARD, useClass: PermissionGuard }] })     // AuthModule is imported, so its guard runs first''',' })').replace('import { APP_GUARD } from "@nestjs/core";\n','').replace('Needs, PermissionGuard','Needs').replace('          // public, but does the class still ask for a right','')
CODES['roles']=nest({**RFILES,'src/auth.module.ts':AMOD2,'src/permission.guard.ts':ROLES2,'src/app.module.ts':RAPP2,'client.mjs':RCL},'Both guards in one list, in the right order',client='node client.mjs',env=ENV,show=['src/auth.module.ts','src/permission.guard.ts','client.mjs'])
CODES['order']['show']=['src/permission.guard.ts','src/app.module.ts']

OSQL=r'''
create table orders (id integer generated always as identity primary key, customer_id integer not null,
  dish text not null, count integer not null check (count > 0), state text not null default 'open');
create index on orders (customer_id, id);
insert into orders (customer_id, dish, count) values (7, 'Idli', 2), (8, 'Vada', 1), (7, 'Masala dosa', 1);
'''
OREPO=r'''
import { Inject, Injectable, NotFoundException } from "@nestjs/common";
import { Pool } from "pg";

@Injectable()
export class OrdersRepository {
  constructor(@Inject(Pool) private readonly db: Pool) {}

  async anyById(id: number) {                                          // the name is a warning
    return (await this.db.query("select * from orders where id = $1", [id])).rows[0] ?? null;
  }
  async listOf(customer: number) {
    return (await this.db.query("select id, dish, count, state from orders where customer_id = $1 order by id", [customer])).rows;
  }
  async oneOf(customer: number, id: number) {
    const { rows } = await this.db.query("select id, dish, count, state from orders where id = $1 and customer_id = $2", [id, customer]);
    if (!rows.length) throw new NotFoundException(`Order ${id} not found`);
    return rows[0];
  }
  async add(customer: number, dish: string, count: number) {
    return (await this.db.query("insert into orders (customer_id, dish, count) values ($1, $2, $3) returning id, dish, count, state", [customer, dish, count])).rows[0];
  }
  async cancelOf(customer: number, id: number) {
    const { rows } = await this.db.query("update orders set state = 'cancelled' where id = $1 and customer_id = $2 and state = 'open' returning id, state", [id, customer]);
    if (!rows.length) throw new NotFoundException(`No open order ${id} found`);
    return rows[0];
  }
}
'''
OCTL=r'''
import { Body, Controller, Get, HttpCode, Param, ParseIntPipe, Post } from "@nestjs/common";
import { z } from "zod";
import { CurrentUser, type Me } from "./auth.guard.js";
import { OrdersRepository } from "./orders.repository.js";

const NewOrder = z.strictObject({ dish: z.string().trim().min(2).max(40), count: z.int().min(1).max(50) });

@Controller("orders")
export class OrdersController {
  constructor(private readonly orders: OrdersRepository) {}

  @Get("careless/:id") careless(@Param("id", ParseIntPipe) id: number) { return this.orders.anyById(id); }     // the mistake

  @Get() list(@CurrentUser() me: Me) { return this.orders.listOf(me.id); }
  @Get(":id") one(@CurrentUser() me: Me, @Param("id", ParseIntPipe) id: number) { return this.orders.oneOf(me.id, id); }
  @Post() add(@CurrentUser() me: Me, @Body({ schema: NewOrder }) body: z.infer<typeof NewOrder>) { return this.orders.add(me.id, body.dish, body.count); }
  @HttpCode(200) @Post(":id/cancel") cancel(@CurrentUser() me: Me, @Param("id", ParseIntPipe) id: number) { return this.orders.cancelOf(me.id, id); }
}
'''
OAPP=r'''
import { Module } from "@nestjs/common";
import { Pool } from "pg";
import { AuthModule } from "./auth.module.js";
import { OrdersController } from "./orders.controller.js";
import { OrdersRepository } from "./orders.repository.js";

@Module({ imports: [AuthModule], controllers: [OrdersController], providers: [OrdersRepository,
  { provide: Pool, useFactory: () => new Pool({ connectionString: process.env.DATABASE_URL, max: 5 }) }] })
export class AppModule {}
'''
SEED=r'''
import pg from "pg"; import { readFileSync } from "node:fs";
const db = new pg.Client(process.env.DATABASE_URL); await db.connect(); await db.query(readFileSync("schema.sql", "utf8")); await db.end();
'''
def prep(k): CODES[k]['pre']='tsc -p . && node seed.mjs'; CODES[k]['shown_cmd']='$ npx tsc -p .\n$ psql "$DATABASE_URL" -f schema.sql\n$ node dist/main.js          # terminal 1: start the server\n$ node client.mjs          # terminal 2: send real requests'
CODES['owner']=nest({**BASE,'schema.sql':OSQL,'seed.mjs':SEED,'src/orders.repository.ts':OREPO,'src/orders.controller.ts':OCTL,'src/app.module.ts':OAPP,'client.mjs':r'''
import { call, login } from "./http.mjs";
const token = await login("ravi@menu.test", "two idlis please");         // Ravi is customer 7, order 2 belongs to Asha
await call("GET", "/orders/careless/2", { token });
console.log();
await call("GET", "/orders", { token });
await call("GET", "/orders/1", { token });
await call("GET", "/orders/2", { token });
await call("GET", "/orders/999", { token });
await call("POST", "/orders/2/cancel", { token });
await call("POST", "/orders/1/cancel", { token });
await call("POST", "/orders/1/cancel", { token });
await call("POST", "/orders", { token, body: { dish: "Vada", count: 2 } });
await call("POST", "/orders", { token, body: { dish: "Vada", count: 2, customer_id: 8 } });
'''},'Orders that belong to somebody',client='node client.mjs',env=ENV,db=True,show=['schema.sql','src/orders.repository.ts','src/orders.controller.ts','client.mjs'])
prep('owner')

SSQL=r'''
create table sessions (
  id uuid primary key default gen_random_uuid(),
  user_id integer not null,
  secret_hash text not null,                  -- of the refresh token that is valid now
  previous_hash text,                         -- of the one before it
  rotated_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '30 days'
);
create index on sessions (user_id);
'''
SSVC=r'''
import { Inject, Injectable, UnauthorizedException } from "@nestjs/common";
import { createHash, randomBytes } from "node:crypto";
import { Pool } from "pg";

const newSecret = () => randomBytes(32).toString("base64url");
const hash = (text: string) => createHash("sha256").update(text).digest("hex");    // 256 random bits need no slow hash
const bad = () => new UnauthorizedException("Please log in again");

@Injectable()
export class SessionsService {
  constructor(@Inject(Pool) private readonly db: Pool) {}

  async open(userId: number) {
    const secret = newSecret();
    const { rows } = await this.db.query("insert into sessions (user_id, secret_hash) values ($1, $2) returning id", [userId, hash(secret)]);
    return { sid: rows[0].id as string, refreshToken: `${rows[0].id}.${secret}` };
  }

  async rotate(refreshToken: string) {
    const [sid = "", secret = ""] = refreshToken.split(".");
    if (!/^[0-9a-f-]{36}$/.test(sid)) throw bad();
    const next = newSecret(), old = hash(secret);
    const { rows } = await this.db.query(`update sessions set previous_hash = secret_hash, secret_hash = $3, rotated_at = now()
      where id = $1 and secret_hash = $2 and expires_at > now() returning user_id`, [sid, old, hash(next)]);
    if (rows.length) return { sid, userId: rows[0].user_id as number, refreshToken: `${sid}.${next}` };

    // the token is not the valid one. Was it used before
    const stolen = await this.db.query("delete from sessions where id = $1 and previous_hash = $2 returning user_id", [sid, old]);
    if (stolen.rowCount) console.log(`a used refresh token came back, session of user ${stolen.rows[0].user_id} closed`);
    throw bad();
  }

  async close(sid: string) { await this.db.query("delete from sessions where id = $1", [sid]); }
  async closeAll(userId: number) { return (await this.db.query("delete from sessions where user_id = $1", [userId])).rowCount; }
}
'''
GUARD_S=GUARD.replace('role: Role }\ntype','role: Role; sid: string }\ntype').replace('{ sub: string; role: Role }','{ sub: string; role: Role; sid: string }').replace('role: claims.role }','role: claims.role, sid: claims.sid }')
USERS_S=USERS.replace("  byEmail(","  byId(id: number) { return this.users.find(u => u.id === id); }\n  byEmail(")
ASVC_S=ASVC.replace('import { UsersService }','import { SessionsService } from "./sessions.service.js";\nimport { type User, UsersService }').replace('private readonly jwt: JwtService)','private readonly jwt: JwtService, private readonly sessions: SessionsService)').replace('''    return { accessToken: await this.jwt.signAsync({ sub: String(user.id), role: user.role }) };
  }''','''    const { sid, refreshToken } = await this.sessions.open(user.id);
    return { accessToken: await this.access(user, sid), refreshToken };
  }
  async refresh(old: string) {
    const { sid, userId, refreshToken } = await this.sessions.rotate(old);
    const user = this.users.byId(userId);                               // read again, so a new role counts from now on
    if (!user) throw new UnauthorizedException("Please log in again");
    return { accessToken: await this.access(user, sid), refreshToken };
  }
  private access(user: User, sid: string) { return this.jwt.signAsync({ sub: String(user.id), role: user.role, sid }); }''')
ACTL_S=r'''
import { Body, Controller, HttpCode, Post, Req, Res } from "@nestjs/common";
import type { CookieOptions, Request, Response } from "express";
import { z } from "zod";
import { CurrentUser, type Me, Public } from "./auth.guard.js";
import { AuthService } from "./auth.service.js";
import { SessionsService } from "./sessions.service.js";

const Login = z.strictObject({ email: z.string().max(200), password: z.string().min(1).max(200) });
const COOKIE: CookieOptions = { httpOnly: true, secure: true, sameSite: "strict", path: "/auth/refresh", maxAge: 30 * 24 * 3600 * 1000 };
const fromCookie = (req: Request) => /(?:^|;\s*)refresh=([^;]+)/.exec(req.headers.cookie ?? "")?.[1] ?? "";

@Controller("auth")
export class AuthController {
  constructor(private readonly auth: AuthService, private readonly sessions: SessionsService) {}

  @Public() @HttpCode(200) @Post("login")
  async login(@Body({ schema: Login }) body: z.infer<typeof Login>, @Res({ passthrough: true }) res: Response) {
    return this.answer(res, await this.auth.login(body.email, body.password));
  }
  @Public() @HttpCode(200) @Post("refresh")                                             // public, because the access token has just run out
  async refresh(@Req() req: Request, @Res({ passthrough: true }) res: Response) {
    return this.answer(res, await this.auth.refresh(fromCookie(req)));
  }
  @HttpCode(200) @Post("logout")
  async logout(@CurrentUser() me: Me, @Res({ passthrough: true }) res: Response) {
    await this.sessions.close(me.sid);
    res.clearCookie("refresh", COOKIE);
    return { ok: true };
  }
  @HttpCode(200) @Post("logout-everywhere")
  async logoutAll(@CurrentUser() me: Me) { return { closed: await this.sessions.closeAll(me.id) }; }

  private answer(res: Response, { accessToken, refreshToken }: { accessToken: string; refreshToken: string }) {
    res.cookie("refresh", refreshToken, COOKIE);                         // never in the body, so no script can read it
    return { accessToken };
  }
}
'''
AMOD_S=AMOD.replace('import { UsersService }','import { SessionsService } from "./sessions.service.js";\nimport { UsersService }').replace('import { AuthController }','import { Pool } from "pg";\nimport { AuthController }').replace('providers: [AuthService,','providers: [{ provide: Pool, useFactory: () => new Pool({ connectionString: process.env.DATABASE_URL, max: 5 }) }, SessionsService, AuthService,')
SFILES={**BASE,'schema.sql':SSQL,'seed.mjs':SEED,'src/sessions.service.ts':SSVC,'src/auth.guard.ts':GUARD_S,'src/users.service.ts':USERS_S,'src/auth.service.ts':ASVC_S,'src/auth.controller.ts':ACTL_S,'src/auth.module.ts':AMOD_S}
CODES['refresh']=nest({**SFILES,'client.mjs':r'''
import { call } from "./http.mjs";
const cookieOf = answer => answer.headers.get("set-cookie")?.split(";")[0];
const refresh = async (name, cookie) => {
  const answer = await call("POST", "/auth/refresh", { headers: { cookie }, quiet: true });
  console.log(name.padEnd(36), answer.status, answer.data.message ?? "new tokens");
  return answer;
};
const enter = () => call("POST", "/auth/login", { body: { email: "ravi@menu.test", password: "two idlis please" }, quiet: true });

const start = await enter();
console.log(start.headers.get("set-cookie").replace(/refresh=[^;]+/, "refresh=<session>.<secret>").replace(/Expires=[^;]+/, "Expires=<date>"));
const first = cookieOf(start);
const second = cookieOf(await refresh("Ravi, with the first token", first));
const third = cookieOf(await refresh("Ravi, with the second token", second));
await refresh("a thief, with the second token", second);
await refresh("Ravi, with his newest token", third);

console.log();
const phone = await enter(), laptop = await enter();
await call("POST", "/auth/logout", { token: phone.data.accessToken });
await refresh("the phone, after its logout", cookieOf(phone));
await refresh("the laptop, still open", cookieOf(laptop));
await call("GET", "/me", { token: phone.data.accessToken });             // the access token of the phone, ten minutes long
await call("POST", "/auth/logout-everywhere", { token: laptop.data.accessToken });
'''},'Two tokens, one of them for a single use',client='node client.mjs',env=ENV,db=True,log=True,show=['schema.sql','src/sessions.service.ts','src/auth.service.ts','src/auth.controller.ts','client.mjs'],log_keep='refresh token')
prep('refresh')
STORE=r'''
import { Injectable, OnApplicationShutdown } from "@nestjs/common";
import type { ThrottlerStorage } from "@nestjs/throttler";
import { Redis } from "ioredis";

// count and set the end in one step, so no key can stay for ever
const HIT = `local n = redis.call("incr", KEYS[1])
if n == 1 then redis.call("pexpire", KEYS[1], ARGV[1]) end
return { n, redis.call("pttl", KEYS[1]) }`;

@Injectable()
export class RedisStorage implements ThrottlerStorage, OnApplicationShutdown {
  private readonly redis = new Redis(process.env.REDIS_URL!);

  async increment(key: string, ttl: number, limit: number) {
    const [totalHits, left] = await this.redis.eval(HIT, 1, `limit:${key}`, ttl) as [number, number];
    const timeToExpire = Math.ceil(left / 1000), isBlocked = totalHits > limit;
    return { totalHits, timeToExpire, isBlocked, timeToBlockExpire: isBlocked ? timeToExpire : 0 };
  }
  async onApplicationShutdown() { await this.redis.quit(); }
}
'''
TAPP=r'''
import { Body, Controller, Get, HttpCode, Module, Post, UnauthorizedException } from "@nestjs/common";
import { APP_GUARD } from "@nestjs/core";
import { Throttle, ThrottlerGuard, ThrottlerModule } from "@nestjs/throttler";
import { RedisStorage } from "./redis.storage.js";

const account = (req: Record<string, any>) => "account:" + String(req.body?.email ?? "").trim().toLowerCase().slice(0, 200);

@Controller()
export class DoorController {
  @Get("menu") menu() { return ["Masala dosa", "Idli"]; }

  @Throttle({ default: { limit: 10, ttl: 60_000 }, account: { limit: 5, ttl: 60_000, getTracker: account } })
  @HttpCode(200) @Post("auth/login") login(@Body() body: { password?: string }) {
    if (body?.password !== "correct horse battery") throw new UnauthorizedException("Wrong e-mail or password");
    return { ok: true };
  }
}
export const appWith = (shared: boolean) => {
  const limits = [{ name: "default", limit: 100, ttl: 60_000 }, { name: "account", limit: 100, ttl: 60_000 }];
  @Module({
    imports: [ThrottlerModule.forRootAsync({ extraProviders: [], useFactory: () => shared ? { throttlers: limits, storage: new RedisStorage() } : { throttlers: limits } } as any)],
    controllers: [DoorController], providers: [{ provide: APP_GUARD, useClass: ThrottlerGuard }],
  })
  class AppModule {}
  return AppModule;
};
'''.replace('extraProviders: [], ','').replace(' } as any)',' })')
TAPP=TAPP.replace('{ name: "account", limit: 100, ttl: 60_000 }]','{ name: "account", limit: 1000, ttl: 60_000 }]')
CODES['throttle']=nest({'src/redis.storage.ts':STORE,'src/app.module.ts':TAPP,'src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import type { NestExpressApplication } from "@nestjs/platform-express";
import { appWith } from "./app.module.js";

async function twoServers(shared: boolean) {
  const apps = await Promise.all([1, 2].map(async () => {
    const app = await NestFactory.create<NestExpressApplication>(appWith(shared), { logger: ["error"] });
    app.set("trust proxy", 1);                                         // one proxy in front of us writes the address
    await app.listen(0, "127.0.0.1");
    return app;
  }));
  const urls = await Promise.all(apps.map(app => app.getUrl()));
  let turn = 0;
  const guess = async (ip: string, email: string, password = "guess") => {
    const res = await fetch(urls[turn++ % 2] + "/auth/login", { method: "POST", body: JSON.stringify({ email, password }),
      headers: { "content-type": "application/json", "x-forwarded-for": ip } });
    return res;
  };
  return { guess, close: () => Promise.all(apps.map(app => app.close())) };
}
const codes = (list: Response[]) => list.map(r => r.status).join(" ");
const times = async (n: number, one: (i: number) => Promise<Response>) => { const list = []; for (let i = 0; i < n; i++) list.push(await one(i)); return list; };

for (const shared of [false, true]) {
  const { guess, close } = await twoServers(shared);
  console.log(shared ? "\ntwo servers, one count in Redis" : "two servers, each with its own memory");
  console.log("  one address, one account  ", codes(await times(12, () => guess("198.51.100.7", "asha@menu.test"))));
  const many = await times(12, i => guess(`203.0.113.${i + 1}`, "Ravi@menu.test"));
  console.log("  12 addresses, one account ", codes(many));
  if (shared) {
    const last = many.at(-1)!;
    console.log("  the answer to number 12   ", last.status, await last.text(), "retry-after-account:", last.headers.get("retry-after-account"));
    console.log("  Ravi with his own password", (await guess("192.0.2.9", "ravi@menu.test", "correct horse battery")).status);
  }
  await close();
}
'''},'Counting per address and per account, on two servers',redis=True,show=['src/redis.storage.ts','src/app.module.ts','src/main.ts'],replace=[(r'retry-after-account: \d+','retry-after-account: 60')])

WALK=r'''
import { RequestMethod } from "@nestjs/common";
import { METHOD_METADATA, PATH_METADATA } from "@nestjs/common/constants.js";
import { DiscoveryService, MetadataScanner, Reflector } from "@nestjs/core";
import { Public } from "./auth.guard.js";
import { Needs } from "./permission.guard.js";

const first = (path: string | string[] | undefined) => (Array.isArray(path) ? path : [path ?? ""]);

export function allRoutes(discovery: DiscoveryService, scanner: MetadataScanner, reflector: Reflector) {
  return discovery.getControllers().flatMap(({ metatype, instance }) => {
    if (!metatype || !instance) return [];
    const proto = Object.getPrototypeOf(instance);
    return scanner.getAllMethodNames(proto).flatMap(name => {
      const method = Reflect.getMetadata(METHOD_METADATA, proto[name]);
      if (method === undefined) return [];                             // a helper, not a route
      const sign = reflector.getAllAndOverride(Public, [proto[name], metatype as Function]) ? "public"
        : reflector.getAllAndOverride(Needs, [proto[name], metatype as Function]) ?? "signed in";
      return first(Reflect.getMetadata(PATH_METADATA, metatype)).flatMap(a => first(Reflect.getMetadata(PATH_METADATA, proto[name]))
        .map(b => ({ route: `${RequestMethod[method]} /${[a, b].join("/").split("/").filter(Boolean).join("/")}`, sign })));
    });
  });
}
'''
WTEST=r'''
import "reflect-metadata";
import { test } from "node:test";
import assert from "node:assert/strict";
import { DiscoveryModule, DiscoveryService, MetadataScanner, Reflector } from "@nestjs/core";
import { Test } from "@nestjs/testing";
import { AppModule } from "./app.module.js";
import { allRoutes } from "./routes.js";

const PUBLIC = ["GET /menu", "POST /auth/login"];                        // the only list that a person has to keep

const box = await Test.createTestingModule({ imports: [AppModule, DiscoveryModule] }).compile();
const app = await box.createNestApplication().listen(0, "127.0.0.1").then(() => box.createNestApplication);
'''
WTEST=r'''
import "reflect-metadata";
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import type { INestApplication } from "@nestjs/common";
import { DiscoveryModule, DiscoveryService, MetadataScanner, Reflector } from "@nestjs/core";
import { Test } from "@nestjs/testing";
import { AppModule } from "./app.module.js";
import { allRoutes } from "./routes.js";

const PUBLIC = ["GET /menu", "POST /auth/login"];                        // the only list that a person has to keep
let app: INestApplication, routes: ReturnType<typeof allRoutes>;

before(async () => {
  const box = await Test.createTestingModule({ imports: [AppModule, DiscoveryModule] }).compile();
  app = box.createNestApplication({ logger: false });
  await app.listen(0, "127.0.0.1");
  routes = allRoutes(app.get(DiscoveryService), app.get(MetadataScanner), app.get(Reflector));
  for (const { route, sign } of routes) console.log(route.padEnd(26), sign);
});
after(() => app.close());

test("only the known routes are public", () =>
  assert.deepEqual(routes.filter(r => r.sign === "public").map(r => r.route).sort(), PUBLIC));

test("every other route sends a stranger away", async () => {
  for (const { route } of routes.filter(r => r.sign !== "public")) {
    const [method, path] = route.split(" ") as [string, string];
    const res = await fetch(await app.getUrl() + path.replaceAll(/:\w+/g, "1"), { method });
    assert.equal(res.status, 401, `${route} answered ${res.status}`);
  }
});
'''
RAPP4=RAPP2.replace('''  @Delete(":id") remove''','''  @Public() @Get("export") export() { return "all prices and what they cost us"; }     // added on a Friday
  @Delete(":id") remove''')
CODES['walk']=nest({**RFILES,'src/auth.module.ts':AMOD2,'src/permission.guard.ts':ROLES2,'src/app.module.ts':RAPP4,'src/routes.ts':WALK,'src/doors.test.ts':WTEST},'A test that tries every door of the house',env=ENV,show=['src/routes.ts','src/doors.test.ts'],expect='fail',
  replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)')],keep=r'^\s*(GET|POST|DELETE|✔|✖|ℹ (tests|pass|fail)|[+-] |\[|\]|AssertionError)|"GET /menu/export"|GET /menu/export')
CODES['walk'].update(pre='tsc -p . && node --test --test-reporter=spec dist/doors.test.js',shown_cmd='$ npx tsc -p .\n$ node --test --test-reporter=spec dist/doors.test.js')

# assignments
SSVC_G=SSVC.replace('''    // the token is not the valid one. Was it used before
    const stolen = await this.db.query("delete from sessions where id = $1 and previous_hash = $2 returning user_id", [sid, old]);
''','''    const twin = await this.db.query("select 1 from sessions where id = $1 and previous_hash = $2 and rotated_at > now() - make_interval(secs => $3)", [sid, old, GRACE]);
    if (twin.rowCount) throw new ConflictException("Just renewed, try again");         // a second tab, a moment too late

    const stolen = await this.db.query("delete from sessions where id = $1 and previous_hash = $2 returning user_id", [sid, old]);
''').replace('import { Inject,','import { ConflictException, Inject,').replace('const newSecret','const GRACE = Number(process.env.GRACE_SECONDS ?? 10);\nconst newSecret')
CODES['tabs']=nest({**SFILES,'src/sessions.service.ts':SSVC_G,'client.mjs':r'''
import { call } from "./http.mjs";
let jar;                                                                // the tabs of a browser share one cookie jar
const refresh = async cookie => {
  const answer = await call("POST", "/auth/refresh", { headers: { cookie }, quiet: true });
  if (answer.status === 200) jar = answer.headers.get("set-cookie").split(";")[0];
  return answer.status;
};
jar = (await call("POST", "/auth/login", { body: { email: "ravi@menu.test", password: "two idlis please" }, quiet: true })).headers.get("set-cookie").split(";")[0];
const old = jar;
console.log("two tabs at once:   ", (await Promise.all([refresh(old), refresh(old)])).sort().join(" "));
console.log("the late tab again: ", await refresh(jar));
await new Promise(done => setTimeout(done, 1500));
const used = jar; await refresh(jar);
await new Promise(done => setTimeout(done, 1500));
console.log("a thief, much later:", await refresh(used));
console.log("and the session:    ", await refresh(jar));
'''},'Two tabs are not a thief',client='node client.mjs',env={**ENV,'GRACE_SECONDS':'1'},db=True,show=['src/sessions.service.ts','client.mjs'])
prep('tabs')
GUARD_R=GUARD_S.replace('constructor(private readonly reflector: Reflector, private readonly jwt: JwtService)','constructor(private readonly reflector: Reflector, private readonly jwt: JwtService, private readonly closed: ClosedSessions)').replace('import type { Role }','import { ClosedSessions } from "./closed.sessions.js";\nimport type { Role }').replace('''    } catch { throw new UnauthorizedException("This token is not valid"); }
''','''    } catch { throw new UnauthorizedException("This token is not valid"); }
    if (await this.closed.has(req.user.sid)) throw new UnauthorizedException("This session was closed");
''')
CLOSED=r'''
import { Injectable, OnApplicationShutdown } from "@nestjs/common";
import { Redis } from "ioredis";

const ACCESS_SECONDS = 10 * 60;                                       // no access token lives longer, so no entry has to

@Injectable()
export class ClosedSessions implements OnApplicationShutdown {
  private readonly redis = new Redis(process.env.REDIS_URL!);
  async add(sids: string[]) {
    const many = this.redis.pipeline();
    for (const sid of sids) many.set(`closed:${sid}`, 1, "EX", ACCESS_SECONDS);
    await many.exec();
  }
  async has(sid: string) { return await this.redis.exists(`closed:${sid}`) === 1; }
  async onApplicationShutdown() { await this.redis.quit(); }
}
'''
SSVC_R=SSVC.replace('constructor(@Inject(Pool) private readonly db: Pool)','constructor(@Inject(Pool) private readonly db: Pool, private readonly closed: ClosedSessions)').replace('''const newSecret''','''import { ClosedSessions } from "./closed.sessions.js";

const newSecret''',1).replace('''  async close(sid: string) { await this.db.query("delete from sessions where id = $1", [sid]); }
  async closeAll(userId: number) { return (await this.db.query("delete from sessions where user_id = $1", [userId])).rowCount; }
''','''  async close(sid: string) {
    await this.db.query("delete from sessions where id = $1", [sid]);     // no new access tokens from here on
    await this.closed.add([sid]);                                       // and the old ones stop now
  }
  async closeAll(userId: number) {
    const { rows } = await this.db.query("delete from sessions where user_id = $1 returning id", [userId]);
    await this.closed.add(rows.map(r => r.id));
    return rows.length;
  }
''')
CODES['atonce']=nest({**SFILES,'src/closed.sessions.ts':CLOSED,'src/auth.guard.ts':GUARD_R,'src/sessions.service.ts':SSVC_R,'src/auth.module.ts':AMOD_S.replace('SessionsService, AuthService','ClosedSessions, SessionsService, AuthService').replace('import { SessionsService }','import { ClosedSessions } from "./closed.sessions.js";\nimport { SessionsService }'),'client.mjs':r'''
import { call, login } from "./http.mjs";
const phone = await login("ravi@menu.test", "two idlis please"), laptop = await login("ravi@menu.test", "two idlis please");
const asha = await login("asha@menu.test", "correct horse battery");
const state = async when => console.log(when.padEnd(26), ...(await Promise.all([phone, laptop, asha].map(token => call("GET", "/me", { token, quiet: true })))).map(a => a.status));
await state("phone, laptop, Asha");
await call("POST", "/auth/logout", { token: phone, quiet: true });
await state("after the phone's logout");
await call("POST", "/auth/logout-everywhere", { token: laptop, quiet: true });
await state("after logout everywhere");
'''},'A logout that works at once',client='node client.mjs',env=ENV,db=True,redis=True,show=['src/closed.sessions.ts','src/sessions.service.ts','src/auth.guard.ts','client.mjs'])
prep('atonce')
PSVC=r'''
import { Injectable, UnauthorizedException } from "@nestjs/common";
import { AuthenticationRegistry, JwtBearerProvider, type JwtClaims, PasswordHasher, RefreshTokenError, TokenService } from "@nestjs/authentication";
import { type User, UsersService } from "./users.service.js";

@Injectable()
export class JwtAuth extends JwtBearerProvider<User> {                  // who is behind this token
  constructor(private readonly users: UsersService, registry: AuthenticationRegistry) { super(); registry.registerProvider(this); }
  validate({ sub }: JwtClaims) { return this.users.byId(Number(sub)) ?? null; }     // asked for every request, so roles are fresh
}

@Injectable()
export class AuthService {
  constructor(private readonly users: UsersService, private readonly hasher: PasswordHasher, private readonly tokens: TokenService) {}

  async login(email: string, password: string) {
    const user = this.users.byEmail(email);
    if (!await this.hasher.verify(password, user?.hash) || !user) throw new UnauthorizedException("Wrong e-mail or password");
    return this.tokens.issue(String(user.id));
  }
  async refresh(token: string) {
    try { return await this.tokens.refresh(token); }
    catch (e) { if (e instanceof RefreshTokenError) throw new UnauthorizedException("Please log in again"); throw e; }
  }
}
'''
PUSERS=r'''
import { Injectable, OnModuleInit } from "@nestjs/common";
import { PasswordHasher } from "@nestjs/authentication";

export interface User { id: number; email: string; role: "admin" | "customer"; hash: string }

@Injectable()
export class UsersService implements OnModuleInit {
  private readonly users: User[] = [];
  constructor(private readonly hasher: PasswordHasher) {}
  async onModuleInit() {
    this.users.push({ id: 7, email: "ravi@menu.test", role: "customer", hash: await this.hasher.hash("two idlis please") });
  }
  byId(id: number) { return this.users.find(u => u.id === id); }
  byEmail(email: string) { return this.users.find(u => u.email === email.trim().toLowerCase()); }
}
'''
PAPP=r'''
import { Body, Controller, Get, HttpCode, Module, Post } from "@nestjs/common";
import { AuthenticationModule, CurrentUser, Public } from "@nestjs/authentication";
import { z } from "zod";
import { AuthService, JwtAuth } from "./auth.service.js";
import { type User, UsersService } from "./users.service.js";

const Login = z.strictObject({ email: z.string().max(200), password: z.string().min(1).max(200) });
const Refresh = z.strictObject({ refreshToken: z.string().max(300) });

@Controller()
class DoorController {
  constructor(private readonly auth: AuthService) {}
  @Public() @Get("menu") menu() { return ["Masala dosa", "Idli"]; }
  @Get("me") me(@CurrentUser() user: User) { return { id: user.id, role: user.role }; }
  @Public() @HttpCode(200) @Post("auth/login") login(@Body({ schema: Login }) b: z.infer<typeof Login>) { return this.auth.login(b.email, b.password); }
  @Public() @HttpCode(200) @Post("auth/refresh") refresh(@Body({ schema: Refresh }) b: z.infer<typeof Refresh>) { return this.auth.refresh(b.refreshToken); }
}
@Module({
  imports: [AuthenticationModule.forRoot({
    accessToken: { key: process.env.JWT_SECRET!, issuer: "https://menu.test", audience: "menu-api", ttl: "10m" },
    allowInMemoryStorage: process.env.DEMO === "yes",                   // only for this page. A real app registers a store
  })],
  controllers: [DoorController], providers: [UsersService, AuthService, JwtAuth],
})
export class AppModule {}
'''
CODES['package']=nest({'src/users.service.ts':PUSERS,'src/auth.service.ts':PSVC,'src/app.module.ts':PAPP,'src/main.ts':MAIN,'http.mjs':CALL,'client.mjs':r'''
import { call } from "./http.mjs";
await call("GET", "/menu");
await call("GET", "/me");
const { data } = await call("POST", "/auth/login", { body: { email: "ravi@menu.test", password: "two idlis please" }, quiet: true });
console.log("login gives:", Object.keys(data).join(", "));
await call("GET", "/me", { token: data.accessToken });

const refresh = refreshToken => call("POST", "/auth/refresh", { body: { refreshToken }, quiet: true });
const second = await refresh(data.refreshToken);
console.log("first use:             ", second.status);
console.log("the same token again:  ", (await refresh(data.refreshToken)).status);
console.log("and its successor:     ", (await refresh(second.data.refreshToken)).status);
'''},'The official package in the same place',client='node client.mjs',env={**ENV,'DEMO':'yes'},show=['src/users.service.ts','src/auth.service.ts','src/app.module.ts','client.mjs'],log=True)

CODES['setup'] = show(r'''
npm install @nestjs/jwt@12.0.6 @nestjs/throttler@6.8.0 ioredis@6.2.0 pg@8.23.1
npm install @nestjs/authentication@1.1.0             # only for the last lesson

# a secret of 32 random bytes, the same command on every system
node -e "console.log(require('node:crypto').randomBytes(32).toString('base64url'))"

# macOS and Linux
export JWT_SECRET="paste-the-line-from-above"
# PowerShell on Windows
$env:JWT_SECRET = "paste-the-line-from-above"
''', 'The packages, and a secret of your own', lang='bash', note='Commands to type on your own computer',
    result='Postgres and Redis were installed in the earlier chapters of this module. You need them from the fifth part on. Never put the secret into git.')

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>You need the menu project and four more packages. {{ch:js-express-ship}} has explained how a password is stored, what is inside a token, and what a rate limit is. This chapter recalls each of them in a few sentences and then builds them the way Nest likes them, as a module, a guard and labels on methods.</p>
[[setup]]
<p>Two people live in the examples. Ravi is customer number 7. Asha has number 8 and runs the restaurant. Later Meena from the kitchen joins them.</p>
''', kw=['install', '@nestjs/jwt', '@nestjs/throttler', 'ioredis', 'JWT_SECRET', 'randomBytes', 'Windows', 'macOS', 'Linux']),

    part('login', '🔑', 'The front desk: checking a password', '''
<p>In a hotel you show your passport once, at the front desk. The clerk takes his time. He looks at the photo, looks at you, and finds the booking. Then you get a card for the doors, and from now on no door asks for your passport. The desk is slow and careful, and there is only one. The doors are quick, and there are many.</p>
<p>A login works in the same way. The slow part happens once, and it gives out a token for the quick checks that follow. In Nest the desk is a module with a few classes. The comparison fails where the clerk uses his eyes. He can see that a face does not fit. A server sees only text, and it cannot tell a forgetful guest from a program that tries one password after the other.</p>
<h3>A login that looks right</h3>
<p>Most people write the login like this in the first attempt. Search for the user by e-mail. If there is none, answer that this address is unknown. Else check the password, and if it is wrong, answer that the password is wrong. It works, and it is friendly. It also answers a question that nobody should be allowed to ask, whether a certain person has an account here. For a restaurant that is a small matter. For a clinic or a dating site it is not.</p>
<p>So both cases get the same sentence. That is well known. Less well known is that the clock still tells the difference. An unknown address is refused at once, while a known one needs the slow check of the password first. Whoever measures the time can read the answer without the text. Here is a login that closes both holes.</p>
[[login]]
<h3>Who does what</h3>
<p><code>passwords.ts</code> knows how to hash and how to compare, and nothing about Nest. <code>UsersService</code> finds people. <code>AuthService</code> decides whether somebody may come in. <code>AuthController</code> knows about HTTP and nothing about passwords. This is the usual cut, and it helps on the day when the users move from the list into a table. Only one class changes.</p>
<p>Now read <code>login</code> slowly. When there is no user, the password is compared with a <b>dummy hash</b>, which was made when the app started and belongs to nobody. The result is thrown away. The only purpose is to spend the same time. The last line of the output has measured it. An unknown address takes about as long as a known one. The check of <code>!user</code> comes after the slow work and not before it, and this order is the whole trick.</p>
<p>The e-mail was typed with a capital A, and it was found. <code>byEmail</code> trims the text and makes it lower case before it compares. Do the same when somebody registers. Otherwise two accounts can differ only in one capital letter, and a day later nobody understands which of them is the right one.</p>
<h3>What the token says</h3>
<p><code>JwtService</code> comes from <code>@nestjs/jwt</code> and wraps the library <code>jsonwebtoken</code>. The output shows the inside of the token for Asha. <code>sub</code> is her number, <code>role</code> is ours, and the rest was added by the settings of the module that you see in the next part. The token lives for ten minutes, 600 seconds between <code>iat</code> and <code>exp</code>. Notice what is missing. There is no e-mail and no name. The token is signed and not encrypted, so everybody who holds it can read it, and tokens end up in logs.</p>
<h3>Inside the slow check</h3>
<p>The slow function is <b>scrypt</b>, and with these settings it fills about 128 megabytes of memory for each check. That is what makes it expensive for a thief who has stolen the table. It is expensive for you as well. Node.js runs the work on a small team of helper threads, four of them by default, so other requests go on in the meantime. But twenty logins at the same moment wait for each other. Think it through with a pencil. If a check takes 300 milliseconds and four run side by side, then 20 logins need 5 rounds, and the last person waits 1.5 seconds. If somebody sends 200 wrong logins, it is 15 seconds for everybody who wants to come in. The login is the most expensive route of your app, and it is open to strangers. A later part of this chapter puts a limit in front of it.</p>
<p>You could make the check cheaper to win time, and that is a real choice. Each step down in the cost halves the time for you and for the thief as well. The other way is to keep the cost and to make logins rare. That is exactly what the tokens are for. A person logs in once a month, and the slow check runs once a month. A program that sends the password with every request, as some old interfaces do, would pay for it every time.</p>
<h3>The limits in the schema</h3>
<p>The schema for the body allows at most 200 letters for the password. Without an upper end, somebody could send ten megabytes as a password and let you hash them. It says nothing about the smallest length, apart from being there at all. The rule that a password needs twelve letters belongs to the registration. At the login it would only tell strangers about your rules, and it would lock out people who registered before the rule existed.</p>
<h3>What it costs, and when to leave it out</h3>
<p>The honest cost of a login of your own is not this code. It is everything around it. There is a mail for a forgotten password, a second factor, a changed address, and a person on the phone who has lost everything. If your users have accounts at Google or in their company, let these check the password. The Zero Trust subject has a chapter on OAuth and OpenID Connect, an optional read. For a small internal tool, that is often the better way.</p>
<p>A common wrong belief is that hashing in the browser before sending makes the login safer. Then the hash is the password. Whoever steals it can send it. The protection on the way is HTTPS, and the protection in the table is a slow hash on the server.</p>
''', qa=True, qa_why='Send the same wrong password for a known and an unknown address, compare the two answers letter by letter, and compare the times over twenty tries.',
        kw=['login', 'AuthService', 'JwtService', '@nestjs/jwt', 'scrypt', 'dummy hash', 'timing attack', 'user enumeration', 'password hashing', 'access token', 'libuv threads', 'signAsync']),

    part('guard', '🚪', 'Every door is closed until you open it', '''
<p>In a new office building there are two ways to give out locks. Either every door is open, and whoever needs a lock orders one. Or every door is locked from the first day, and the few that should be open get a sign. With the first way, nobody complains about a missing lock. The door to the server room is open for two years, and people think that this is normal. With the second way, a missing sign is noticed within an hour, because somebody stands in front of a closed toilet.</p>
<p>In a program the second way is called <b>secure by default</b>. In Nest it is a guard that is registered for the whole app. You have met such a guard in {{ch:nest-pipeline}}, where it checked a staff key. Now it checks the token. The picture has one gap. A person at a locked door knocks and calls somebody. A forgotten route in a program is silent. That is why the first way is so dangerous.</p>
[[guard]]
<h3>Follow one request through it</h3>
<p>The guard first asks the <code>Reflector</code> whether the method or its class has the label <code>@Public()</code>. For <code>GET /menu</code> it has, so the request passes and no token is needed. <code>GET /me</code> has no label. Nobody has written anything about security there, and still it is closed. Without a token the answer is 401.</p>
<p>With a token, <code>verifyAsync</code> checks the signature, the end of its time, the issuer and the audience. Only then does the guard write <code>{ id, role }</code> to <code>req.user</code>. The decorator <code>@CurrentUser()</code> reads this note and hands it to the method. So the controller never sees a token and never reads a header. If you change to another kind of proof next year, no controller has to be touched.</p>
<h3>Five tokens that must fail</h3>
<p>The second half of the client tries to cheat, five times. In the first token the role was changed to admin, and the old signature was kept. The second is signed with another secret. The third says that it needs no signature. The fourth has the right signature and was made for another service. The fifth ended one second ago. All five get the same 401 with the same text. The caller does not have to know what was wrong. For you it may be useful to count the reasons in the log, since a hundred tokens with a wrong signature in one minute are no accident.</p>
<p>Look at the settings in <code>AuthModule</code> once more, because they do this work. <code>verifyOptions</code> names the algorithm. Newer versions of the library would choose a sensible one by themselves, but the list should be yours and not the choice of a default. <code>issuer</code> and <code>audience</code> stand in both groups, once for writing and once for checking. If you forget them in the second group, the fields are in the token and nobody looks at them. The fourth attack would then succeed, and no test with ordinary users would find it.</p>
<h3>The start that refuses</h3>
<p>The factory throws an error when the secret is shorter than 32 letters. This looks strict, and it is meant to be. An empty secret is the most frequent accident with tokens. Somebody deploys to a new place and forgets the variable. If the service starts anyway, you may only learn about it when somebody else does. A service that does not start is noticed at once, and the old version goes on working. {{ch:nest-validate-config}} has shown how to check all settings in this way.</p>
<p>There is one more line that is easy to miss, in <code>main.ts</code>. <code>app.useGlobalPipes(new StandardSchemaValidationPipe())</code> switches on the check of the schemas. While writing this chapter I forgot it at first. Everything seemed to work, the login too. Then a body with a forbidden field was accepted, because without the pipe, <code>{ schema: Login }</code> is only a note that nobody reads. There is no warning. Put a test into every project that sends a wrong body and expects a 400.</p>
<p>Look at the two kinds of errors in this part. A forgotten <code>@Public()</code> locks people out, and somebody will call you before lunch. A forgotten pipe or a forgotten audience lets things in, and nobody calls. When you decide how something should behave if a line is missing, choose the kind of mistake that makes noise. The guard for the whole app and the start that refuses are both built on this idea. The schema at <code>@Body</code> is not, and so it needs a test.</p>
<h3>Where the browser keeps the token</h3>
<p>In this chapter the page keeps the short token in a variable. It is gone after a reload, and the page gets a new one, as you will see in the part on refresh tokens. Do not put it into <code>localStorage</code>. Every script on the page can read that, also a script that came in with an advertisement or a broken package. A variable is not out of reach either, but it cannot be collected later by a script that runs for one second.</p>
<h3>What it costs, and when you want something else</h3>
<p>A check takes a small part of a millisecond and asks nobody. That is the charm of a token. The price is that the guard believes what was true ten minutes ago. If Asha is fired at noon, her token says admin until ten past twelve. For a restaurant that is fine. For a bank it is not. A <b>session</b> in the database is asked at every request and can be ended at once. For one server with one database it is simpler, and I would start with it. The assignments at the end show a middle way.</p>
<p>The wrong belief here is that a guard on every controller is just as good as one for the app. It is just as good on the day you write it. The difference comes with controller number 31, on a Friday, written by somebody who has never read this page.</p>
''', qa=True, qa_why='Send every route a missing, an expired and a changed token. The list of routes should come from the program and not from your memory, and an assignment shows how.',
        kw=['AuthGuard', 'APP_GUARD', '@Public', 'secure by default', '@CurrentUser', 'createParamDecorator', 'verifyAsync', 'issuer', 'audience', 'alg none', '401 Unauthorized', 'StandardSchemaValidationPipe', 'localStorage', 'XSS']),

    part('roles', '🧑‍🍳', 'Rights: what a person may do', '''
<p>In a theatre everybody who works there has a badge. The badge opens the stage door. It does not open the cash office, and the person with the key to the cash office may not touch the lights. The doorman does not know all these rules by heart. A list hangs on his wall. On the left stand the jobs, and on the right stands what each job may open. When a new job is invented, somebody adds a line, and no door has to be changed.</p>
<p>The guard now knows who you are. The next question is what you may do. The simple way is to write roles at the routes, for example that this one is for admins. It works until the second role arrives. Then you find the word admin at 40 routes and have to decide at each of them whether the kitchen may do this too. It is better to write at the route which <b>right</b> it needs, and to keep one list that says which role has which rights. The list on the wall has a small disadvantage. People can forget to look at it. In the program, the guard always looks.</p>
<h3>Two guards, and a surprise</h3>
<p>The label <code>@Needs("menu:write")</code> names the right. <code>PermissionGuard</code> reads it and looks into the list <code>MAY</code>. The first version puts this guard into <code>AppModule</code>, since the rights belong to the app and not to the login. That sounds tidy. Four people try four routes.</p>
[[order]]
<p>Almost everything is wrong. Asha is admin, and she may not remove a dish. A stranger gets 403 and should get 401. And nobody can read the menu, which is public. Only the route without a label works.</p>
<p>The reason is the order. <code>PermissionGuard</code> was asked before <code>AuthGuard</code>, so <code>req.user</code> was still empty. Nest collects global guards module by module, and here the module of the app came before the module that it imports. The comment in the code says the opposite. I wrote it because I believed it, and the run has corrected me. If two guards depend on each other, they do not belong in two modules.</p>
<div class="viz" data-viz="ndorder"></div>
<h3>One list, in the right order</h3>
<p>In the repaired version both guards stand in one list, first the one that asks who, then the one that asks what. Inside one list, Nest keeps the order in which you wrote it. The second repair is one line in the guard. The controller has the label <code>@Needs</code> on the class, and one method in it is public. The sign on the method has to win.</p>
[[roles]]
<p>Read the table line by line. <code>DELETE /menu/2</code> shows all three answers. A stranger gets 401, because nobody knows him, and logging in may help. Ravi and Meena get 403. They are known, and logging in again changes nothing. Asha gets 200. The right <code>orders:cook</code> belongs to the kitchen and to the admin. And <code>/orders/mine</code> is for everybody who is logged in.</p>
<h3>How the labels are read</h3>
<p><code>getAllAndOverride</code> looks at the method first and then at the class, and it takes the first label that it finds. So a class can give a rule for all its routes, and a single method can say something else. There is also <code>getAllAndMerge</code>, which puts both together. For rights, the first is easier to understand. In both cases, a new method in this controller needs <code>menu:write</code> without anybody thinking of it. That is the closed door again, one floor lower.</p>
<p>In the check, <code>Object.hasOwn(MAY, role)</code> looks like too much care. The role comes from a signed token, so nobody can change it on the way. But roles are renamed. A token from yesterday can hold a role that does not exist any more, and then <code>MAY[role]</code> is undefined and the program crashes with a 500. With the check, an unknown role has no rights. When you are unsure, the answer of a guard has to be no.</p>
<p>There is also a small gift from the compiler. <code>Permission</code> is a list of allowed words, so <code>@Needs("menu:wirte")</code> with a typing mistake does not compile. And because <code>MAY</code> has the type <code>Record&lt;Role, ...&gt;</code>, a new role without a line in the list does not compile either. With free text for roles, both mistakes would only show up as a strange 403 on a busy evening.</p>
<h3>By hand: how a list grows</h3>
<p>Suppose there are 5 roles and 12 rights. The list has 60 fields, and one person can read it in two minutes. If roles were written at 40 routes, a question like what may the kitchen do would need a search through 40 places. Write the list so that somebody from the restaurant can check it with you. This person knows better than you whether a cook may change a price. It is the cheapest security test I know.</p>
<h3>When this is not enough</h3>
<p>A right in this list counts for all orders or for none. It cannot say that Meena may cook only the orders of her own kitchen, or that a manager may give a discount up to 500 rupees. As soon as the answer depends on the thing itself, a label at the route is too early. The guard runs before the order has been read. Such rules belong in the service, next to the data, and the next part shows the most important one.</p>
<p>Leave rights out completely if there is only one kind of user. A list with one role is decoration. And do not build a page where admins can click together new roles before anybody has asked for it. Such pages create roles like <code>admin2</code>, and after a year nobody dares to remove one.</p>
<p>The wrong belief is that hiding a button is a kind of protection. The page should hide it, because it is polite not to offer what will be refused. The request behind the button can be sent without the page, as our client does here all the time.</p>
''', qa=True, qa_why='Print the table of all routes and all roles in a test, as here, and let somebody who knows the business read it. A wrong field is easy to see in a table and invisible in code.',
        kw=['roles', 'permissions', 'RBAC', 'PermissionGuard', 'Reflector', 'getAllAndOverride', 'getAllAndMerge', '403 Forbidden', '401 vs 403', 'guard order', 'APP_GUARD order', 'least privilege']),

    part('owner', '📦', 'Whose is it: the question that is forgotten', '''
<p>You collect a parcel at the post office. You show your card, and the clerk is satisfied. You are who you say. Everybody with a card may collect parcels, so you may do this too. Then you say that you want parcel 2, and he puts it on the counter. It is addressed to your neighbour. Two questions were asked, both were answered correctly, and the parcel is in the wrong hands.</p>
<p>The third question is whose it is. In {{ch:js-express-ship}} you have seen that this mistake leads the list of API risks from OWASP. It is called <b>broken object level authorization</b>. A guard cannot ask this question well, because it runs before anybody has looked at the parcel. A real clerk has one advantage. He has the label with the name before his eyes while he hands it over. Your code has it only if you ask for it.</p>
<h3>The number in the address</h3>
<p>The table holds three orders. 1 and 3 belong to Ravi, 2 belongs to Asha. Ravi is logged in with a perfect token. The controller has a careless route and four careful ones.</p>
[[owner]]
<p>In the first line, Ravi reads the order of Asha. He changed one number in the address. The answer is 200, and no log shows anything unusual. Notice also that the careless route returned <code>customer_id</code>, since <code>select *</code> gives everything. Two mistakes often come together.</p>
<p>All other methods in the repository have the customer as their first argument, and their names end in <code>Of</code>. <code>oneOf(customer, id)</code> puts both numbers into the WHERE. For order 2, no row fits, so the method throws a 404. For order 999 the text is the same. Ravi cannot learn that order 2 exists. That sounds like too much secrecy. But if the numbers are given out one after another, he could count how many orders you have each day, and that is a number which your competitor would pay for.</p>
<div class="viz" data-viz="ndgate"></div>
<h3>Reading is only half of it</h3>
<p>People protect the page that shows an order and forget the button that cancels it. In <code>cancelOf</code>, the owner stands in the UPDATE itself, together with the condition that the order is still open. Database and program do not need two steps, and nothing can happen between them. The second cancel of order 1 finds no open order and gives 404.</p>
<p>The last two lines show a new order. The number of the customer is never read from the body. It comes from the token, <code>me.id</code>. In the last request, Ravi sends <code>customer_id: 8</code> to order food in the name of Asha. The strict schema refuses the unknown field with 400. If the schema had let it through, the repository would still have ignored it, since the column is filled from its first argument. Two walls stand behind each other, and that is good. When I forgot the pipe, the first wall was gone, and the second one held.</p>
<p>Try it by hand with a small table. Write the three orders on paper with their owners. For each request, cross out every row where the number does not fit, and then every row where the owner is not 7. For order 1 one row is left, for order 2 none, for order 999 none. The last two look the same on your paper, so the answers are the same too. With the careless route you cross out only once, and for order 2 a row is left that should not be there.</p>
<h3>Names that warn</h3>
<p>The careless method is called <code>anyById</code>. The admin page needs such a method, because Asha may look at every order. Give it a name that stands out in a review, and use it only behind a route with a right such as <code>orders:read-all</code>. A method called <code>findById</code> looks harmless, and it will be used in a hurry by somebody who finds it in the list of suggestions.</p>
<p>Do the same for lists, counts and exports. <code>GET /orders</code> with a filter in the address, <code>?customer=8</code>, is the same parcel in another form. A search is the same. So is a file for download with the number of the invoice in its name. Go through your routes and ask of each value in the address whose thing it points to.</p>
<h3>A real case</h3>
<p>In September 2022, the data of many customers of the Australian phone company Optus was stolen. The Australian authority ACMA took the company to court. In its papers, as <a href="https://www.itnews.com.au/news/optus-breach-allegedly-enabled-by-access-control-coding-error-608985" target="_blank" rel="noopener">reported by iTnews</a>, it says that a coding mistake had weakened the access control of an interface. According to the authority, Optus noticed the mistake for its main site in August 2021, about three years after it was made. A second address with the same weakness was not in use, and it stayed online. Optus confirmed a historical coding error and said that it would defend itself in court. For us two things follow. Check access where the data is read, so that a second address has no way around it. And switch off what nobody uses.</p>
<h3>Inside the database</h3>
<p>The query with two conditions costs nothing extra. Postgres finds the row by its primary key and then compares one more number. For the list there is an index on <code>(customer_id, id)</code>. Postgres can even keep such a rule by itself with <b>row level security</b>. Then each query is filtered by the database, also the one that somebody has forgotten. You have to tell every transaction who the current user is, and a mistake there with a pool of connections is a new kind of hole. For a service with many customers in one database it is worth learning. For the menu, the method names are enough.</p>
<p>The wrong belief is that long random ids solve this. They make guessing hard, and that helps. But links are shared, screenshots are sent, and browsers keep a history. An id says which thing is meant. It does not say who is asking.</p>
''', qa=True, qa_why='Create the same thing with two users. Then let the first one read, change, cancel and export the thing of the second one. Everything has to end with 404.',
        kw=['BOLA', 'IDOR', 'object level authorization', 'owner check', 'ownership', '404 instead of 403', 'mass assignment', 'row level security', 'OWASP API Security', 'Optus', 'tenant', 'repository']),

    part('refresh', '🔁', 'Staying logged in, and being thrown out', '''
<p>A ski lift gives you a day pass for the gates and a receipt that you keep in your inner pocket. The pass lasts an hour. When it is over, you go to the counter, show the receipt, and get a fresh pass and a fresh receipt. The old receipt is torn. If somebody comes with a torn receipt an hour later, the woman at the counter knows that there are two people with the same one. She cannot tell who is honest. So she blocks both and asks for the passport.</p>
<p>The pass is the <b>access token</b> from the last parts. It lives ten minutes, and nobody wants to type a password every ten minutes. The receipt is the <b>refresh token</b>. It lives thirty days, it is shown to only one route, and it is stored in the database, so it can be taken away. Tearing it at each use is called <b>rotation</b>. There is a difference to the mountain. You notice when your receipt is stolen. A copied token leaves no gap in your pocket.</p>
<h3>Without rotation, nobody notices</h3>
<p>Imagine that a refresh token stays the same for thirty days. Somebody copies it once, from a backup of a phone for example. From then on both people get fresh access tokens. All requests look healthy. You would never find out. Rotation turns the theft into an event, since sooner or later one of the two comes with an old token.</p>
[[refresh]]
<h3>What the row remembers</h3>
<p>A session is one row, one device that is logged in. The refresh token is the id of the row, a dot, and 32 random bytes. The table holds only a SHA-256 hash of the secret part. Whoever reads the table finds nothing that he could send. A slow hash as for passwords is not needed. A password can be guessed because people choose it. 256 random bits cannot.</p>
<p><code>rotate</code> does the important step in one UPDATE. It compares the old hash and writes the new one, and it moves the old hash into <code>previous_hash</code>. If two requests come at the same moment with the same token, only one of them can win, because the row is locked for the first and the second then no longer finds the old value. This is the same idea as the version in {{ch:nest-data}}.</p>
<p>If no row fits, the code asks a second question. It checks whether this is the token that was valid before. If it is, somebody uses a torn receipt. The session is deleted, and a line goes into the log.</p>
<div class="viz" data-viz="ndrefresh"></div>
<p>Compare this with the output. Ravi uses his first token and his second token. Then a thief comes with the second one, which has just been used. He gets 401. And in the next line Ravi, with his newest and completely honest token, gets 401 too. He has to log in again. That is annoying for him, and it is right. The standard <a href="https://www.rfc-editor.org/rfc/rfc9700.html" target="_blank" rel="noopener">RFC 9700</a> describes the same behaviour. The server cannot know which of the two sent the old token, so it takes the active one away, and the honest client has to log in once more.</p>
<h3>The cookie and its settings</h3>
<p>The refresh token is not in the body of the answer. It travels in a cookie, and the first line of the output shows its settings. <code>HttpOnly</code> means that no script can read it. <code>Secure</code> sends it only over HTTPS. <code>SameSite=Strict</code> means that it is not sent when another site starts the request. And <code>Path=/auth/refresh</code> means that it goes to this one route and to no other, so it does not appear in the logs of all the rest. When a page is reloaded, it calls this route once and has a new access token in its variable.</p>
<p>The route <code>refresh</code> is public. This looks wrong for a moment. But the access token has just run out, so the guard would refuse everybody who needs the route. The proof is in the cookie, and <code>rotate</code> checks it.</p>
<h3>Logging out</h3>
<p>For the logout, the access token carries the id of the session in <code>sid</code>. The row is deleted, and the phone cannot get new tokens. The laptop is another row and goes on. <code>logout-everywhere</code> deletes all rows of a person, and you should call the same function when somebody changes the password.</p>
<p>Now look at the line <code>GET /me</code> after the logout of the phone. It says 200. The access token of the phone still works, because the guard asks nobody. It will work until its ten minutes are over. This is not a mistake in the code. It is the price of a token that is checked without a database. Decide how long is acceptable for you, and write the number down. If the answer is zero, look at the second assignment.</p>
<p>The refresh is also the moment when old knowledge is renewed. <code>refresh</code> reads the user again, so a changed role reaches the token after at most ten minutes. Here you can also refuse people whose account was blocked.</p>
<h3>By hand</h3>
<p>Ten thousand people are logged in, and each app asks for a new token every ten minutes. That makes 10,000 / 600, about 17 rotations per second, each with one small UPDATE. Postgres does not notice it. With an access token of one minute it would be 167 per second, and with ten seconds you could as well ask the session on every request. The length of the access token is a choice between load and delay, and ten to fifteen minutes is a usual middle.</p>
<h3>What it costs, and what people believe</h3>
<p>Rotation has one unpleasant side. A browser with two open tabs can send the same token twice within a few milliseconds, and an app that loses the answer in a tunnel comes back with the old token. Both look like a thief. A short time of grace helps, and an assignment builds it. Delete old rows with a small job every night, or the table grows for ever.</p>
<p>A wrong belief says that a longer life for the access token is the same as a refresh token, only simpler. A token for thirty days that nobody can call back is a lost key for thirty days.</p>
''', qa=True, qa_why='Copy the cookie before a refresh and use it afterwards. The answer has to be 401, and the session of the honest user has to be closed as well.',
        kw=['refresh token', 'token rotation', 'reuse detection', 'session', 'logout', 'logout everywhere', 'HttpOnly', 'SameSite', 'Secure cookie', 'RFC 9700', 'SHA-256', 'revocation', 'token lifetime']),

    part('throttle', '🚦', 'Guessing must be slow', '''
<p>A combination lock with three digits has a thousand positions. Somebody with patience opens it in an hour. Now imagine that the lock stops for a minute after each fifth try. The number of positions is the same, and the hour has become more than three hours of standing in the rain, with a good chance that a neighbour comes by. Nothing was made impossible. It only became slow, and slow is often enough.</p>
<p>A login without a limit is the first lock. You know the idea of a <b>rate limit</b> from {{ch:js-express-ship}}. Here are the questions that come next. One is what to count, the address of the caller or the account. The other is where to keep the count when there is more than one server. The lock has one great advantage over us. It hangs in one place, and only one person can turn it at a time.</p>
<h3>Two shares for one door</h3>
<p>Nest has the package <code>@nestjs/throttler</code> with a guard that counts. You give it one or more named limits. Here <code>default</code> counts per address and <code>account</code> counts per e-mail. For the login both are made strict with <code>@Throttle</code>. The program starts two servers, sends guesses to them in turn, first with memory in each server and then with a shared count in Redis.</p>
[[throttle]]
<h3>Read the four rows</h3>
<p>Start with the first block. One address guesses one account twelve times. Five guesses per account were allowed, and ten got through. Each server counted to five on its own. With four servers it would be twenty. The limit in the code says 5, and the limit in the real world is 5 times the number of servers. Nobody is told about it, and on the laptop with one process everything looks right.</p>
<p>In the second block both servers ask Redis, and exactly five get through. The second row in each block is the more interesting attack. All guesses come from different addresses, as from a rented network of infected computers. A limit per address never closes here. The count per account does, after five.</p>
<div class="viz" data-viz="ndguess"></div>
<p>Choose many addresses and many accounts in the animation. All 60 guesses get through, with every limit switched on. This attack has a name, <b>credential stuffing</b>. Lists with addresses and passwords from other broken sites are tried once each, and it works because people use one password in many places. The British authority ICO <a href="https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2025/06/23andme-fined-for-failing-to-protect-uk-users-genetic-data" target="_blank" rel="noopener">fined the company 23andMe</a> 2.31 million pounds in 2025 after such an attack, which ran from April to September 2023. The authority named the missing second factor and the weak watching for unusual logins. A limit alone is not the answer to this one.</p>
<h3>The count in Redis</h3>
<p>The class <code>RedisStorage</code> has one important method. It adds one to a counter and gives the counter an end when it is new. Both happen in one small script inside Redis. If they were two commands and the server died between them, a counter without an end would stay, and this account would be locked for ever. The guard asks an interface called <code>ThrottlerStorage</code>, so it does not know whether memory or Redis answers. This is the idea of the replaceable bank from {{ch:nest-start}} once more.</p>
<p>Our script counts in fixed windows of a minute. It is simple, and somebody can use the end of one window and the start of the next. The storage in memory that comes with the package keeps the time of each hit and is more exact. For logins, the difference does not matter.</p>
<h3>Whose address, and which e-mail</h3>
<p><code>trust proxy</code> is set to 1, because one proxy stands in front of us in this example. You have seen in the last Express chapter what happens with a wrong number there. For addresses of the newer kind, IPv6, the guard does not count single addresses. A home gets billions of them. It puts all addresses with the same first 64 bits together, and this is the default of the package.</p>
<p>The key for the account is made from the raw body, before any schema has looked at it, since guards run before pipes. So the function has to expect everything, a missing body, a number, a text of a megabyte. It turns the value into text, trims it, makes it small and cuts it. Without the lower case, <code>Ravi@menu.test</code> and <code>ravi@menu.test</code> would have two counters, and there are many ways to write one address with capitals.</p>
<h3>The other side of the lock</h3>
<p>Now the last line of the output. Ravi comes from his own address with the right password, and he gets 429. Somebody else has used up the share of his account. A stranger who wants to annoy him can do this every minute. A limit per account always has this side, and you should know it before you switch it on.</p>
<p>Several things make it milder. Keep the time short, a minute and not a day. Count only failed attempts. Give a browser that has logged in before a long lived cookie, and let it have a share of its own. And offer a login by a link in a mail, which needs no guessing at all. What you should not do is to lock the account until somebody calls you. Then the attacker decides who works today.</p>
<h3>What it costs, and where else to put it</h3>
<p>One question to Redis per request takes a fraction of a millisecond in the same building. Decide what happens when Redis is down. With this code, the login waits for a while and then answers with an error. For a login this may be right. For the menu it would be silly, so keep that limit in memory or let it pass. Put strict limits on everything that costs money or sends something, such as a mail for a forgotten password or a message to a phone. For all other routes, a generous limit protects against a program that has run wild.</p>
<p>The wrong belief is that a rate limit protects against large attacks from many computers. For those, the request has already reached you when the guard counts it. They have to be stopped earlier, at your provider.</p>
''', qa=True, qa_why='Repeat the test for the limit on the real system with all servers running. If the limit is five and ten get through, the count is not shared.',
        kw=['rate limiting', '@nestjs/throttler', 'ThrottlerGuard', '@Throttle', 'ThrottlerStorage', 'Redis', 'Lua script', 'credential stuffing', 'brute force', 'account lockout', '429 Too Many Requests', 'Retry-After', 'trust proxy', '23andMe']),

    part('package', '🧳', 'Build it or take it: the official package', '''
<p>Everybody who learns to cook should make bread by hand once. You learn what the dough feels like and why it has to rest. After that most people buy their bread, and they buy better bread than before, because they know what to look for. Nobody would call the hour in the kitchen wasted.</p>
<p>You have built a login by hand. In autumn 2026 the people behind Nest published <code>@nestjs/authentication</code>, a package with most of what this chapter has made, and the <a href="https://docs.nestjs.com/security/authentication" target="_blank" rel="noopener">page on authentication</a> in the documentation now teaches it. So there is a fair question for your next project. The comparison with bread stops at one point. Bread you eat once. A package for the login stays in your house for years, and you have to keep it fresh.</p>
<h3>The same doors with the package</h3>
<p>Here is the same small app again, with the login, the public menu, the closed route and the refresh. Compare it with your own code while you read.</p>
[[package]]
<h3>What you recognise</h3>
<p>Nearly every piece has a partner in your version. The module registers a global guard, so <code>/me</code> is closed without a word. <code>@Public()</code> and <code>@CurrentUser()</code> have the same names and do the same. <code>PasswordHasher</code> uses scrypt with the same cost as ours, 2 to the power of 17. Look at the call <code>verify(password, user?.hash)</code>. When there is no user, it gets undefined, and then it checks a dummy hash by itself. The trick with the clock is built in, and nobody can forget it.</p>
<p><code>TokenService</code> gives out both tokens and rotates the refresh token. The last three lines of the output are the story of the torn receipt. The first use works. The second use of the same token gets 401, and after that the successor is worthless too.</p>
<h3>What is different</h3>
<p><code>JwtAuth</code> has a method <code>validate</code>. It gets the claims of a checked token and returns the user, and the guard calls it for every request. So here the user is read each time. In exchange, a changed role counts at once, and a deleted user is out at once. In our guard, the token was believed for ten minutes without a question. Both are honest choices. If you want ours, return an object made from the claims and ask nobody.</p>
<p>The refresh token is in the body here, because the token part of the package is made for apps on phones and for programs. For websites it has sessions in a cookie, which are another part of it. So a website would use <code>SessionCookieProvider</code> and no tokens at all. That fits what was said above, that a session is the simpler choice for a website with one server.</p>
<p>The package also refuses to start in one more case. I first ran it without the line <code>allowInMemoryStorage</code>. In production it stops with a long and clear message. No store is registered for refresh tokens, and in memory they would be lost at the next restart. In a real app, you write a class with a few methods that keeps them in your Postgres, and you register it. The table looks much like our <code>sessions</code>.</p>
<h3>What it does not do</h3>
<p>It does not know whose order it is. No package can know that. The third question stays in your repository, in the WHERE. It has no limits for guessing passwords either, and for these the documentation uses the throttler from the last part. For rights there is a sister package, <code>@nestjs/authorization</code>. It was not run for this page, so I only mention it.</p>
<p>The pipe is still your work as well. The class <code>AppModule</code> of this example uses schemas for its bodies, and they are checked only because <code>main.ts</code> is the same file as before, with the line for the pipe in it. A package for the login does not look at anything else that you send.</p>
<h3>How to decide</h3>
<p>For a new project with Nest 12, begin with the package. It has a second factor, links by mail, passkeys and a reset for passwords, and each of them would be a week of careful work with new ways to make mistakes. It has no other packages below it, which makes it easy to keep up to date. For a project that has a working login, there is no hurry. Compare your code with the list of this chapter, repair what is missing, and move when you need something that you do not have.</p>
<p>There are reasons for caution too. The package is young. The version used here is 1.1.0, and it appeared in September 2026. Read the notes before each update, and keep the tests from this chapter. They test the behaviour from outside, with five wrong tokens and a used receipt, so they work with your code, with this package and with the next one. That is the best thing about such tests.</p>
<p>And there is the third way, a service that does the login for you, inside your company or rented. Then your app only checks tokens that somebody else has signed. You give up some control over the pages and get people who do nothing else all day.</p>
<h3>What it costs, and a wrong belief</h3>
<p>The cost of a package is knowledge that leaves the house. When a user cannot log in on a Sunday, somebody has to know what a torn receipt is. This is why the chapter was written in this order.</p>
<p>The belief that you should never write your own login is repeated often, and there is truth in it. It is meant for the mathematics. Never invent your own hash or your own signature. We did not do this. We used scrypt and a tested library, and put them together. The dangerous places were elsewhere, in the order of two guards, in a forgotten pipe and in a missing condition in a WHERE. A package takes the first kind of danger from you, and the second kind remains yours.</p>
''', qa=True, qa_why='Keep the tests outside of the login code, as requests over HTTP. Then you can exchange the whole inside and still know that five wrong tokens and a used refresh token are refused.',
        kw=['@nestjs/authentication', 'AuthenticationModule', 'JwtBearerProvider', 'TokenService', 'PasswordHasher', 'SessionCookieProvider', '@nestjs/authorization', 'build or buy', 'passkeys', 'MFA', 'Passport', 'identity provider']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Give the notes service its locks. Every note belongs to somebody now. Plan three hours, and take the parts in this order, since each step needs the one before.</p>
<div class="lab"><p><b>Lab: notes with a lock.</b></p>
<ol><li>Write an <code>AuthModule</code> with a login for two users and a global guard. Check that every old route answers with 401.</li>
<li>Send five wrong tokens, as in the part on the closed doors.</li>
<li>Add <code>user_id</code> to the table of notes with a migration, and change each method of the repository so that it needs the user as its first argument.</li>
<li>Log in as the first user and try to read, change, delete and search the notes of the second.</li>
<li>Add the right <code>notes:read-all</code> for a helper from support, and print the table of routes and roles.</li>
<li>Build the refresh with rotation. Copy the cookie, use it twice, and look at the table of sessions.</li>
<li>Limit the login. Start the app twice with different ports, and count how many guesses get through before and after you use Redis.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>On a Friday, somebody adds a route for an export and copies the line with <code>@Public()</code> from the method above. Write a test that finds all routes by itself, knows which are public, and tries every other door without a token.
<details class="sol"><summary>Solution</summary>[[walk]]<p><code>DiscoveryService</code> knows all controllers, and the labels that Nest reads at the start are there for you as well. The first test compares the public routes with a short list that a person keeps. It is red, because <code>GET /menu/export</code> is not on the list. The second test sends a real request to every other route and expects 401. It would also find a broken guard. The new route now needs a second line in the list, in a file that somebody reviews. That is all the test wants. It does not forbid a public route. It makes sure that somebody has thought about it.</p></details></div>
<div><b class="lv">Medium</b>A user has the shop open in two tabs. After a break, both ask for a new token in the same moment, and the user is thrown out as a thief. Repair it without opening the door for real thieves.
<details class="sol"><summary>Solution</summary>[[tabs]]<p>For a short time after a rotation, the token before it is not a sign of theft. The late tab gets 409, and the session stays open. The tabs of one browser share the cookie, so the late one can try again and has the new token already. A program without a shared cookie would have to log in again in this case. After the time of grace, an old token closes the session as before. The time is one second here, so that the test is quick, and ten seconds is a good value. Note that the late tab gets no token. Some services send the same new token again, and then a thief who is quick gets it too.</p></details></div>
<div><b class="lv">Hard</b>After a logout, the access token works for up to ten minutes. For this service that is too long. End it at once, without asking Postgres on every request.
<details class="sol"><summary>Solution</summary>[[atonce]]<p>The id of a closed session goes into Redis for ten minutes, and the guard asks whether the id of this token is there. After ten minutes the entry disappears by itself. It is not needed any more, since every access token of that session has run out. So the list stays small, however many people log out. Postgres is changed first and Redis second. If it were the other way round, a refresh could slip in between and make a new token. You have paid with one question to Redis per request. At this point it is fair to ask whether a plain session would be simpler, and often the answer is yes.</p></details></div>
</div>
''', qa=True, qa_why='The test that finds all routes by itself is worth more than any list in a document, because it cannot become old.',
        kw=['lab', 'DiscoveryService', 'MetadataScanner', 'route test', 'grace period', 'two tabs', 'revocation list', 'denylist', 'Redis TTL', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>Three questions are asked at three places. Who are you is answered by the login once and by the guard at every request. What may you do is a label at the route and one list for the whole app, and it is asked second. Whose is it can only be answered where the data is read, so it stands in the WHERE. The access token is short and believed without a question. The refresh token is long, is stored, and is torn at each use. Guessing is counted per address and per account, in a place that all servers share. Everything is closed until somebody puts up a sign, and a test counts the signs.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>an admin gets 403 everywhere</td><td>the order of the two guards. Put both into one list</td></tr>
<tr><td>a stranger gets 403 and not 401</td><td>the same</td></tr>
<tr><td>a wrong body is accepted</td><td><code>StandardSchemaValidationPipe</code> is not registered</td></tr>
<tr><td>somebody sees the order of somebody else</td><td>a query without the owner in the WHERE</td></tr>
<tr><td>users are logged out by chance</td><td>two tabs or a lost answer, and no time of grace</td></tr>
<tr><td>a token works after the logout</td><td>that is how access tokens are. Make them shorter, or keep a list of closed sessions</td></tr>
<tr><td>twice as many guesses as allowed</td><td>two servers that count alone</td></tr>
<tr><td>the login is slow for everybody</td><td>many password checks at once. Put the limit before the check</td></tr></table></div>
<p>The restaurant has a menu in a real table and a lock on the doors. What you have tested by hand in these chapters should now be tested by a program on every change. That is the topic that comes next in the life of a service.</p>
''', kw=['recap', 'summary', 'troubleshooting authentication', 'NestJS security checklist']),
]

INFO = {'title': 'Three questions at three places', 'panels': [
    panel([['e', '🔑'], ['t', 'POST /auth/login', {'b': 1, 'size': 11}]], 'Who are you', 'Slow once, then a short token.', 'The same time for known and unknown.'),
    panel([['e', '🧑‍🍳'], ['t', '@Needs("menu:write")', {'b': 1, 'size': 11}]], 'What may you do', 'One list of roles and rights.', 'AuthGuard first, in one list.'),
    panel([['e', '📦'], ['t', 'and customer_id = $2', {'b': 1, 'size': 11}]], 'Whose is it', 'In the WHERE, not in the guard.', 'A foreign order is a 404.'),
    panel([['e', '🔁'], ['t', 'valid: 2, used: 1', {'b': 1, 'size': 11}]], 'The torn receipt', 'Each refresh token works once.', 'A used one closes the session.')],
    'remember': 'Close every door and put a sign on the open ones. Ask who, then what, then whose. Take the owner from the token and never from the body, use each refresh token once, and count guesses where all servers can see them.'}

REAL = [
    ['🧬', 'Passwords from other sites', 'The British authority ICO <a href="https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2025/06/23andme-fined-for-failing-to-protect-uk-users-genetic-data" target="_blank" rel="noopener">fined 23andMe 2.31 million pounds</a> after a credential stuffing attack in 2023. Data of 155,592 people in the United Kingdom was seen by strangers.'],
    ['📮', 'An address that nobody used', 'Court papers of the authority ACMA, <a href="https://www.itnews.com.au/news/optus-breach-allegedly-enabled-by-access-control-coding-error-608985" target="_blank" rel="noopener">reported by iTnews</a>, describe a coding mistake in the access control of a forgotten interface at Optus.'],
    ['🎟️', 'Rotation in a standard', '<a href="https://www.rfc-editor.org/rfc/rfc9700.html" target="_blank" rel="noopener">RFC 9700</a> describes why the active refresh token is taken away when an old one comes back.'],
]

SAY = [
    say('top', 'Welcome', 'The service gets a front desk, locked doors and a list of rights. And it learns to ask whose thing it is.',
        'Service को front desk, बंद दरवाज़े और अधिकारों की list मिलती है। और वह पूछना सीखती है कि चीज़ किसकी है।',
        'Service ಗೆ front desk, ಬೀಗ ಹಾಕಿದ ಬಾಗಿಲುಗಳು ಮತ್ತು ಹಕ್ಕುಗಳ ಪಟ್ಟಿ ಸಿಗುತ್ತದೆ. ವಸ್ತು ಯಾರದು ಎಂದು ಕೇಳಲು ಕಲಿಯುತ್ತದೆ.',
        'Service କୁ front desk, ବନ୍ଦ ଦ୍ୱାର ଓ ଅଧିକାରର ତାଲିକା ମିଳେ। ଜିନିଷ କାହାର ବୋଲି ପଚାରିବା ଶିଖେ।',
        'تحصل الخدمة على مكتب استقبال وأبواب مقفلة وقائمة حقوق. وتتعلم أن تسأل لمن هذا الشيء.',
        'Der Dienst bekommt einen Empfang, verschlossene Türen und eine Liste von Rechten. Und er lernt zu fragen, wem etwas gehört.'),
    say('setup', 'Setup', 'You need four packages and a secret of 32 random bytes that never goes into git.',
        'आपको चार packages और 32 random bytes का एक secret चाहिए जो कभी git में न जाए।',
        'ನಾಲ್ಕು packages ಮತ್ತು git ಗೆ ಎಂದೂ ಹೋಗದ 32 random bytes ನ secret ಬೇಕು.',
        'ଚାରୋଟି package ଓ git କୁ କେବେ ନ ଯାଉଥିବା 32 random bytes ର secret ଦରକାର।',
        'تحتاج إلى أربع حزم وسر من 32 بايت عشوائي لا يدخل git أبداً.',
        'Du brauchst vier Pakete und ein Geheimnis aus 32 zufälligen Bytes, das nie in git landet.'),
    say('login', 'Login', 'The front desk is slow and careful. It gives the same answer in the same time, whether the address is known or not.',
        'Front desk धीमा और सावधान है। Address पता हो या नहीं, जवाब और समय एक जैसा रहता है।',
        'Front desk ನಿಧಾನ ಮತ್ತು ಎಚ್ಚರಿಕೆಯದು. ವಿಳಾಸ ತಿಳಿದಿರಲಿ ಇಲ್ಲದಿರಲಿ, ಉತ್ತರ ಮತ್ತು ಸಮಯ ಒಂದೇ.',
        'Front desk ଧୀର ଓ ସାବଧାନ। ଠିକଣା ଜଣା ଥାଉ କି ନଥାଉ, ଉତ୍ତର ଓ ସମୟ ସମାନ।',
        'مكتب الاستقبال بطيء وحذر. يعطي الجواب نفسه في الوقت نفسه سواء كان العنوان معروفاً أم لا.',
        'Der Empfang ist langsam und sorgfältig. Er gibt dieselbe Antwort in derselben Zeit, ob die Adresse bekannt ist oder nicht.'),
    say('guard', 'Closed doors', 'Every door is locked from the first day. Only a sign opens one, so nothing is open by accident.',
        'पहले दिन से हर दरवाज़ा बंद है। केवल एक निशान उसे खोलता है, इसलिए कुछ भी गलती से खुला नहीं।',
        'ಮೊದಲ ದಿನದಿಂದ ಎಲ್ಲ ಬಾಗಿಲುಗಳಿಗೆ ಬೀಗ. ಒಂದು ಗುರುತು ಮಾತ್ರ ತೆರೆಯುತ್ತದೆ, ತಪ್ಪಿ ಯಾವುದೂ ತೆರೆದಿರುವುದಿಲ್ಲ.',
        'ପ୍ରଥମ ଦିନରୁ ପ୍ରତି ଦ୍ୱାର ବନ୍ଦ। କେବଳ ଗୋଟିଏ ଚିହ୍ନ ଖୋଲେ, ତେଣୁ ଭୁଲରେ କିଛି ଖୋଲା ନୁହେଁ।',
        'كل باب مقفل من اليوم الأول. لا تفتحه إلا علامة، فلا شيء مفتوح بالصدفة.',
        'Jede Tür ist vom ersten Tag an verschlossen. Nur ein Schild öffnet sie, also ist nichts aus Versehen offen.'),
    say('roles', 'Rights', 'A list on the wall says what each job may open. First ask who it is, then look at the list.',
        'दीवार की list बताती है कि हर काम वाला क्या खोल सकता है। पहले पूछें कौन है, फिर list देखें।',
        'ಪ್ರತಿ ಕೆಲಸದವರು ಏನು ತೆರೆಯಬಹುದು ಎಂದು ಗೋಡೆಯ ಪಟ್ಟಿ ಹೇಳುತ್ತದೆ. ಮೊದಲು ಯಾರು ಎಂದು ಕೇಳಿ, ನಂತರ ಪಟ್ಟಿ ನೋಡಿ.',
        'କାନ୍ଥର ତାଲିକା କହେ କିଏ କଣ ଖୋଲିପାରେ। ପ୍ରଥମେ କିଏ ପଚାରନ୍ତୁ, ପରେ ତାଲିକା ଦେଖନ୍ତୁ।',
        'قائمة على الجدار تقول ما يفتحه كل عمل. اسأل أولاً من هو، ثم انظر إلى القائمة.',
        'Eine Liste an der Wand sagt, was jeder Beruf öffnen darf. Frage zuerst, wer es ist, und schau dann auf die Liste.'),
    say('owner', 'Whose is it', 'The card was real and the parcel belonged to the neighbour. Put the owner into the question to the database.',
        'Card असली था पर parcel पड़ोसी का था। मालिक को database के सवाल में ही रखें।',
        'Card ನಿಜವಾಗಿತ್ತು, parcel ಪಕ್ಕದ ಮನೆಯವರದು. ಮಾಲೀಕರನ್ನು database ನ ಪ್ರಶ್ನೆಯಲ್ಲೇ ಸೇರಿಸಿ.',
        'Card ଅସଲି ଥିଲା, parcel ପଡ଼ୋଶୀର। ମାଲିକଙ୍କୁ database ର ପ୍ରଶ୍ନରେ ରଖନ୍ତୁ।',
        'كانت البطاقة حقيقية والطرد للجار. ضع المالك داخل السؤال الموجه إلى قاعدة البيانات.',
        'Der Ausweis war echt, und das Paket gehörte dem Nachbarn. Schreibe den Besitzer in die Frage an die Datenbank.'),
    say('refresh', 'Refresh', 'A receipt is torn at each use. If a torn one comes back, two people hold it, and the session is closed.',
        'हर इस्तेमाल पर receipt फाड़ दी जाती है। फटी हुई लौटे तो वह दो लोगों के पास है और session बंद होता है।',
        'ಪ್ರತಿ ಬಳಕೆಯಲ್ಲೂ receipt ಹರಿಯಲಾಗುತ್ತದೆ. ಹರಿದದ್ದು ಮರಳಿ ಬಂದರೆ ಇಬ್ಬರ ಬಳಿ ಇದೆ, session ಮುಚ್ಚುತ್ತದೆ.',
        'ପ୍ରତି ବ୍ୟବହାରରେ receipt ଚିରାଯାଏ। ଚିରା receipt ଫେରିଲେ ତାହା ଦୁଇ ଲୋକଙ୍କ ପାଖରେ, session ବନ୍ଦ ହୁଏ।',
        'يُمزق الإيصال عند كل استخدام. إن عاد إيصال ممزق فهو لدى شخصين، وتُغلق الجلسة.',
        'Eine Quittung wird bei jeder Nutzung zerrissen. Kommt eine zerrissene zurück, haben sie zwei Leute, und die Sitzung wird geschlossen.'),
    say('throttle', 'Limits', 'Guessing must be slow. Count per address and per account, and keep the count where all servers can see it.',
        'अंदाज़ा लगाना धीमा होना चाहिए। Address और account दोनों के लिए गिनें, और गिनती वहाँ रखें जहाँ सभी servers देखें।',
        'ಊಹಿಸುವುದು ನಿಧಾನವಾಗಿರಬೇಕು. ವಿಳಾಸ ಮತ್ತು account ಎರಡಕ್ಕೂ ಎಣಿಸಿ, ಎಲ್ಲ servers ನೋಡುವ ಜಾಗದಲ್ಲಿ ಇಡಿ.',
        'ଅନୁମାନ କରିବା ଧୀର ହେବା ଦରକାର। ଠିକଣା ଓ account ଉଭୟ ପାଇଁ ଗଣନ୍ତୁ, ସବୁ server ଦେଖୁଥିବା ସ୍ଥାନରେ ରଖନ୍ତୁ।',
        'يجب أن يكون التخمين بطيئاً. عدّ لكل عنوان ولكل حساب، واحفظ العدد حيث تراه كل الخوادم.',
        'Raten muss langsam sein. Zähle pro Adresse und pro Konto, und halte die Zahl dort, wo alle Server sie sehen.'),
    say('package', 'The package', 'You have baked the bread by hand once. Now you know what to look for when you buy it.',
        'आपने एक बार bread हाथ से बनाई है। अब खरीदते समय आपको पता है कि क्या देखना है।',
        'ಒಮ್ಮೆ ಕೈಯಿಂದ bread ಮಾಡಿದ್ದೀರಿ. ಈಗ ಕೊಳ್ಳುವಾಗ ಏನು ನೋಡಬೇಕು ಎಂದು ಗೊತ್ತು.',
        'ଥରେ ହାତରେ bread ତିଆରି କରିଛନ୍ତି। ଏବେ କିଣିବା ବେଳେ କଣ ଦେଖିବେ ଜାଣନ୍ତି।',
        'خبزت الخبز بيدك مرة. الآن تعرف ما تبحث عنه حين تشتريه.',
        'Du hast das Brot einmal von Hand gebacken. Jetzt weißt du, worauf du beim Kaufen achten musst.'),
    say('lab', 'Lab', 'Put locks on the notes, and write a test that tries every door by itself.',
        'Notes पर ताले लगाएँ, और एक test लिखें जो हर दरवाज़े को खुद आज़माए।',
        'Notes ಗೆ ಬೀಗ ಹಾಕಿ, ಎಲ್ಲ ಬಾಗಿಲುಗಳನ್ನು ತಾನೇ ಪರೀಕ್ಷಿಸುವ test ಬರೆಯಿರಿ.',
        'Notes ରେ ତାଲା ପକାନ୍ତୁ, ଓ ପ୍ରତି ଦ୍ୱାର ନିଜେ ପରଖୁଥିବା test ଲେଖନ୍ତୁ।',
        'ضع أقفالاً على الملاحظات، واكتب اختباراً يجرب كل باب بنفسه.',
        'Bring Schlösser an den Notizen an und schreibe einen Test, der jede Tür von selbst probiert.'),
    say('recap', 'Recap', 'Who, what and whose are asked at three places. Everything is closed until somebody puts up a sign.',
        'कौन, क्या और किसका, यह तीन जगह पूछा जाता है। निशान लगने तक सब बंद है।',
        'ಯಾರು, ಏನು, ಯಾರದು ಎಂದು ಮೂರು ಜಾಗಗಳಲ್ಲಿ ಕೇಳಲಾಗುತ್ತದೆ. ಗುರುತು ಹಾಕುವವರೆಗೆ ಎಲ್ಲವೂ ಮುಚ್ಚಿದೆ.',
        'କିଏ, କଣ ଓ କାହାର ତିନି ସ୍ଥାନରେ ପଚରାଯାଏ। ଚିହ୍ନ ଲାଗିବା ଯାଏ ସବୁ ବନ୍ଦ।',
        'من وماذا ولمن أسئلة تُطرح في ثلاثة أماكن. كل شيء مغلق حتى يضع أحد علامة.',
        'Wer, was und wem wird an drei Stellen gefragt. Alles ist zu, bis jemand ein Schild aufhängt.'),
    say('practice', 'Practice', 'Write the reading of a token, the list of rights, the owner check and the torn receipt yourself.',
        'Token पढ़ना, अधिकारों की list, मालिक की जाँच और फटी receipt खुद लिखें।',
        'Token ಓದುವುದು, ಹಕ್ಕುಗಳ ಪಟ್ಟಿ, ಮಾಲೀಕರ ಪರೀಕ್ಷೆ ಮತ್ತು ಹರಿದ receipt ನೀವೇ ಬರೆಯಿರಿ.',
        'Token ପଢ଼ିବା, ଅଧିକାରର ତାଲିକା, ମାଲିକ ଯାଞ୍ଚ ଓ ଚିରା receipt ନିଜେ ଲେଖନ୍ତୁ।',
        'اكتب بنفسك قراءة الرمز وقائمة الحقوق وفحص المالك والإيصال الممزق.',
        'Schreibe das Lesen eines Tokens, die Liste der Rechte, die Prüfung des Besitzers und die zerrissene Quittung selbst.'),
]

QUIZ = spread([
    quiz('e', 'A request has no token, and the route is not public. Which status fits?', ['401', '403', '404', '500'], 0, 'Would a login help?', '401 says that nobody knows who you are, so logging in may help. 403 is for a person who is known and lacks a right.'),
    quiz('e', 'What does <code>@Public()</code> change in this chapter?', ['The guard lets the request pass without a token', 'The method becomes faster', 'Other sites may read the answer', 'The route appears in the documentation'], 0, 'It is only a label. Who reads it?', 'It is a note on the method, and the global guard reads it. It has nothing to do with CORS, which decides which other sites may read answers.'),
    quiz('e', 'Where does the number of the customer for a new order come from?', ['From the checked token', 'From the body', 'From the address', 'From a hidden field in the form'], 0, 'Which of these can the caller not write?', 'Body, address and hidden fields are all written by the caller. Only the signed token cannot be changed without being noticed.'),
    quiz('m', 'Why is the password compared with a dummy hash when the e-mail is unknown?', ['So that the answer takes the same time', 'So that the user can log in later', 'To warm up the memory', 'Because scrypt needs a hash to start'], 0, 'What can a clock tell?', 'Without it, unknown addresses are refused at once and known ones after a slow check. The time would tell who has an account.'),
    quiz('m', 'An admin with a valid token gets 403 on every route that needs a right. Strangers get 403 too. What is the most likely reason?', ['The guard for rights runs before the guard that reads the token', 'The token has run out', 'The secret is too short', 'The admin has no rights in the list'], 0, 'What does a stranger normally get?', 'A stranger should get 401. If he gets 403, the check of rights came first and found an empty req.user. An expired token would give 401, and a gap in the list would not change the answer for strangers.'),
    quiz('m', 'Ravi asks for order 2, which belongs to Asha. Why does the service answer 404 and not 403?', ['403 would confirm that the order exists', '404 is faster', '403 is only for admins', 'The row was deleted'], 0, 'What does he learn from each answer?', 'With 403 he learns that order 2 exists. With the owner in the WHERE no row is found, and 404 is also the simplest answer to write.'),
    quiz('m', 'A limit of 5 guesses per account is kept in memory. Four servers run behind a load balancer. How many guesses can get through?', ['20', '5', '4', '1'], 0, 'Who counts?', 'Each server counts alone, so 4 × 5. With one count in Redis it would be 5.'),
    quiz('m', 'After a logout, <code>GET /me</code> still answers 200 with the old access token. Why?', ['The guard checks only the signature and the time, and asks nobody', 'The cookie was not deleted', 'The row in sessions still exists', 'The logout failed'], 0, 'What does the guard look at?', 'The row is gone, and no new token can be made. The access token itself stays valid until its time is over. That is the price of a check without a database.'),
    quiz('h', 'A refresh token that was used before comes back. Why is the whole session closed, even for the honest user?', ['The server cannot tell which of the two is honest', 'The table has only one row per user', 'The hash is broken', 'To save memory'], 0, 'Who comes second, the thief or the user?', 'Either of them can be the second. If only the second one were refused, a quick thief would keep the session. Closing it leaves the thief with nothing, and the user has a password.'),
    quiz('h', 'Which login attack passes a limit per address and a limit per account at the same time?', ['Many addresses, and each account is tried once', 'One address, many passwords', 'Many addresses, one account', 'One address, one account'], 0, 'Each counter must stay low.', 'In credential stuffing each account sees one guess and each address sends one. You need a second factor and a check against leaked passwords as well.'),
    quiz('h', 'A schema stands in <code>@Body({ schema: Login })</code>, and still a body with unknown fields is accepted. What is missing?', ['The StandardSchemaValidationPipe', 'The AuthGuard', 'A DTO class', 'The header content-type'], 0, 'Who reads the note?', 'The schema is only a note. Without the pipe nobody reads it, and Nest gives no warning. This happened while this chapter was written.'),
    quiz('h', 'Why is a plain SHA-256 enough for the refresh token, but not for a password?', ['The token has 256 random bits and cannot be guessed', 'The token is shorter', 'SHA-256 is slow for long texts', 'The token is only used once'], 0, 'What does a thief with the table do?', 'He guesses, hashes and compares. For passwords that people choose, this works well, so each try must be slow. Nobody can go through 2 to the power of 256 values.'),
    quiz('x', 'What does the package <code>@nestjs/authentication</code> not do for you?', ['Check whose order it is', 'Hash passwords with scrypt', 'Rotate refresh tokens', 'Close all routes by default'], 0, 'Which question depends on your tables?', 'It knows your users and not your orders. The owner in the WHERE remains your work with every package.'),
])

CALC = [
    calc('e', 'An access token lives for 10 minutes. How many seconds lie between <code>iat</code> and <code>exp</code>?', '600', 'Minutes to seconds.', ['<span class="eq">10 × 60 = 600</span>']),
    calc('e', 'A service has 6 roles and 9 rights. How many fields does the list have?', '54', 'Every role meets every right.', ['<span class="eq">6 × 9 = 54</span>']),
    calc('m', 'One password check takes 300 ms, and 4 can run side by side. 40 people log in at the same moment. After how many milliseconds is the last one done?', '3000', 'Count the rounds.', ['<span class="eq">40 / 4 = 10</span> rounds', '<span class="eq">10 × 300 = 3000</span>']),
    calc('m', 'One check uses 128 MB of memory, and 4 run at once. How many MB are needed for the checks?', '512', 'Only those that run at the same time count.', ['<span class="eq">4 × 128 = 512</span>']),
    calc('m', '18,000 people are logged in, and each app refreshes its token every 15 minutes. How many refreshes come per second on average?', '20', 'Turn 15 minutes into seconds.', ['<span class="eq">15 × 60 = 900</span>', '<span class="eq">18000 / 900 = 20</span>']),
    calc('h', 'A PIN has 4 digits. 5 guesses per minute are allowed for each account, and 3 servers count alone in their memory. How many minutes does it take to try all PINs? Round up.', '667', 'How many guesses get through per minute?', ['<span class="eq">3 × 5 = 15</span> per minute', '<span class="eq">10000 / 15 = 666.7</span>, so 667']),
    calc('x', 'Closed sessions stay in Redis for 10 minutes. 6 people log out per second. How many entries are there at the same time?', '3600', 'Each entry stays for 600 seconds.', ['<span class="eq">6 × 600 = 3600</span>', 'The list does not grow beyond that, since old entries disappear by themselves.']),
]

EX = [
    ex('bearer', 'e', 'Take the token out of the header', '<p>Write <code>bearer(header)</code>. It returns the token from a text like <code>Bearer abc.def.ghi</code>. For everything else, a missing header, another scheme, no token or more than two words, it returns <code>null</code>. The word Bearer may be written with small or capital letters.</p>',
       'function bearer(header) {\n  \n}\n',
       [('bearer("Bearer abc.def.ghi")', 'abc.def.ghi'), ('bearer("bearer x")', 'x'), ('[bearer(undefined), bearer("Basic abc"), bearer("Bearer"), bearer("Bearer "), bearer("Bearer a b")]', [None, None, None, None, None])],
       'function bearer(header) {\n  const words = (header ?? "").split(" ");\n  if (words.length !== 2 || words[0].toLowerCase() !== "bearer" || !words[1]) return null;\n  return words[1];\n}',
       hint='Split the text at the blank and look at the number of parts.', why='A guard has to say no to everything that it does not know.'),
    ex('decide', 'm', 'Three answers', '<p>Write <code>decide(route, user, may)</code>. <code>route</code> is <code>{ public, needs }</code>, both may be missing. <code>user</code> is <code>null</code> or <code>{ role }</code>. <code>may</code> is an object from role to a list of rights. Return 200, 401 or 403. A role that is not in the list has no rights, also if it is called <code>constructor</code>.</p>',
       'function decide(route, user, may) {\n  \n}\n',
       [('decide({ public: true }, null, {})', 200), ('decide({ needs: "menu:write" }, null, { admin: ["menu:write"] })', 401), ('decide({}, { role: "customer" }, {})', 200),
        ('[decide({ needs: "menu:write" }, { role: "customer" }, { customer: [] }), decide({ needs: "menu:write" }, { role: "admin" }, { admin: ["menu:write"] })]', [403, 200]), ('decide({ needs: "length" }, { role: "constructor" }, {})', 403)],
       'function decide(route, user, may) {\n  if (route.public) return 200;\n  if (!user) return 401;\n  if (!route.needs) return 200;\n  const rights = Object.hasOwn(may, user.role) ? may[user.role] : [];\n  return rights.includes(route.needs) ? 200 : 403;\n}',
       hint='Ask in the order public, who, what.', why='The order of the questions is the order of the two guards.'),
    ex('receipt', 'h', 'The torn receipt', '<p>Write <code>makeSession(first)</code>. It returns a function <code>use(token, next)</code>. If the session is open and <code>token</code> is the valid one, <code>next</code> becomes the valid one and the answer is <code>"ok"</code>. If <code>token</code> was valid at any time before, the session is closed and the answer is <code>"stolen"</code>. For an unknown token or a closed session, the answer is <code>"no"</code>.</p>',
       'function makeSession(first) {\n  \n}\n',
       [('(() => { const use = makeSession("a"); return [use("a", "b"), use("b", "c"), use("c", "d")]; })()', ['ok', 'ok', 'ok']),
        ('(() => { const use = makeSession("a"); return [use("a", "b"), use("a", "x"), use("b", "c")]; })()', ['ok', 'stolen', 'no']),
        ('(() => { const use = makeSession("a"); return [use("z", "b"), use("a", "b"), use("b", "c"), use("a", "x")]; })()', ['no', 'ok', 'ok', 'stolen'])],
       'function makeSession(first) {\n  let valid = first, open = true;\n  const used = new Set();\n  return (token, next) => {\n    if (!open) return "no";\n    if (used.has(token)) { open = false; return "stolen"; }\n    if (token !== valid) return "no";\n    used.add(token);\n    valid = next;\n    return "ok";\n  };\n}',
       hint='Remember all used tokens in a Set.', why='The table in this chapter remembers only the last used token. This version remembers all of them, and it needs more room.'),
    ex('window', 'x', 'Count and close', '<p>Write <code>makeLimiter(limit, ttl)</code>. It returns a function <code>hit(key, now)</code> that counts in fixed windows. The window of a key starts with its first hit and lasts <code>ttl</code> milliseconds. Return <code>{ ok: true }</code> while the limit is not passed, and otherwise <code>{ ok: false, wait }</code> with the milliseconds until the window ends. At exactly the end, a new window starts.</p>',
       'function makeLimiter(limit, ttl) {\n  \n}\n',
       [('(() => { const hit = makeLimiter(2, 1000); return [hit("a", 0), hit("a", 10), hit("a", 400), hit("b", 400)]; })()', [{'ok': True}, {'ok': True}, {'ok': False, 'wait': 600}, {'ok': True}]),
        ('(() => { const hit = makeLimiter(1, 1000); return [hit("a", 5), hit("a", 1004), hit("a", 1005)]; })()', [{'ok': True}, {'ok': False, 'wait': 1}, {'ok': True}])],
       'function makeLimiter(limit, ttl) {\n  const windows = new Map();\n  return (key, now) => {\n    let w = windows.get(key);\n    if (!w || now >= w.end) windows.set(key, w = { count: 0, end: now + ttl });\n    w.count++;\n    return w.count <= limit ? { ok: true } : { ok: false, wait: w.end - now };\n  };\n}',
       hint='Keep a count and an end for each key in a Map.', why='The script in Redis does the same with incr and pexpire.'),
]

T = {
    'slug': 'nest-auth', 'title': 'Login in NestJS: JWT guards, roles, owner checks, refresh tokens and rate limits', 'short': 'NestJS login and rights', 'emoji': '🔐',
    'module': MODULE, 'minutes': 80, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz2.js'], 'added': '2026-12-25',
    'lead': 'The restaurant service can be changed by everybody who knows its address. In this chapter it gets a front desk, locked doors and a list of rights. You will see an admin who may do nothing because two guards stand in the wrong order, a customer who reads the order of somebody else with a perfect token, a stolen receipt that gives itself away, and a limit of five guesses that lets ten through. At the end the same app runs once more with the official package of Nest.',
    'desc': 'Authentication and authorization with NestJS 12: a login with scrypt and @nestjs/jwt that does not tell who has an account, a global guard with @Public and @CurrentUser, permissions with Reflector and the order of global guards, object level checks in the WHERE, refresh tokens with rotation and reuse detection in Postgres, logout, rate limits with @nestjs/throttler and Redis, and the official package @nestjs/authentication.',
    'summary': 'A login that takes the same time for everybody, five forged tokens that fail, a table of four people and four routes before and after the guards are put in order, a foreign order read with a valid token, a refresh token that is used twice, two servers that count alone and together, the same app with @nestjs/authentication, and a test that finds all routes and tries every door.',
    'keywords': ['NestJS authentication', 'JWT', 'AuthGuard', 'roles', 'permissions', 'refresh token rotation', 'rate limiting', 'throttler', 'IDOR', 'BOLA', 'logout', 'APP_GUARD', '@nestjs/authentication', 'session', 'scrypt'],
    'qa_intro': 'Access is the part of a service where a missing test hurts most, because nothing looks broken. Test each route without a token, with the token of a person who lacks the right, and with the token of a person who does not own the thing.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
