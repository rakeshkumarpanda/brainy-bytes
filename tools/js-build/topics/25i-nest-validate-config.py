# Chapter: contracts and settings in NestJS 12. Standard Schema with zod for input and output, @nestjs/config, OpenAPI,
# versions. Every program is compiled with tsc and run. Widgets: assets/nodeviz2.js (ndquery, ndpatch, ndenv, ndbreak).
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
MAIN = r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule);
await app.listen(Number(process.env.PORT ?? 3000));
'''
SCHEMA = r'''
import { z } from "zod";

export const NewDish = z.strictObject({
  name: z.string().trim().min(2).max(40),
  price: z.number().int().min(1).max(10_000),                   // whole rupees
  tags: z.array(z.enum(["veg", "spicy", "sweet"])).max(3).default([]),
});
export type NewDish = z.output<typeof NewDish>;                  // the type is computed from the schema

export const DishId = z.coerce.number().int().positive();        // an address holds only text, so turn it first
'''
SVC = r'''
import { Injectable, NotFoundException } from "@nestjs/common";
import type { NewDish } from "./dish.schema.js";

export type Dish = NewDish & { id: number; cost: number };       // cost is what we pay ourselves, not for guests

@Injectable()
export class MenuService {
  private readonly dishes: Dish[] = [{ id: 1, name: "Masala dosa", price: 120, tags: ["veg", "spicy"], cost: 38 }];
  all() { return this.dishes; }
  one(id: number) {
    const dish = this.dishes.find(d => d.id === id);
    if (!dish) throw new NotFoundException(`Dish ${id} is not on the menu`);
    return dish;
  }
  add(input: NewDish) { const dish = { id: this.dishes.length + 1, ...input, cost: 25 }; this.dishes.push(dish); return dish; }
}
'''
APP = r'''
import { Module, StandardSchemaValidationPipe } from "@nestjs/common";
import { APP_PIPE } from "@nestjs/core";
import { MenuController } from "./menu.controller.js";
import { MenuService } from "./menu.service.js";

@Module({
  controllers: [MenuController],
  providers: [MenuService, { provide: APP_PIPE, useClass: StandardSchemaValidationPipe }],
})
export class AppModule {}
'''
CTL = r'''
import { Body, Controller, Get, Param, Post } from "@nestjs/common";
import { DishId, NewDish } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}

  @Get(":id") one(@Param("id", { schema: DishId }) id: number) { return this.menu.one(id); }
  @Post() add(@Body({ schema: NewDish }) dish: NewDish) { return this.menu.add(dish); }
}
'''
B = {'src/dish.schema.ts':SCHEMA,'src/menu.controller.ts':CTL,'src/app.module.ts':APP,'src/menu.service.ts':SVC,'src/main.ts':MAIN,'http.mjs':CALL}
CODES['schema'] = nest({**B,'client.mjs':r'''
import { call } from "./http.mjs";
await call("POST", "/menu", { body: { name: "  Vada ", price: 80 } });
await call("POST", "/menu");
await call("POST", "/menu", { body: { name: "V", price: "80", tags: ["hot"], admin: true } });
await call("GET", "/menu/1");
await call("GET", "/menu/abc");
await call("GET", "/menu/-3");
'''},'One schema for the body, one for the id',client='node client.mjs',show=['src/dish.schema.ts','src/menu.controller.ts','src/app.module.ts','client.mjs'])

CODES['schema']['notes'] = {'src/dish.schema.ts': [
    ('z.strictObject', 'Refuses fields that it does not know.'),
    ('.default([])', 'Good for a new dish. Remember this line for the lesson about changes.'),
    ('z.output<typeof NewDish>', 'The type after the check, so tags is always there.'),
    ('z.coerce.number()', 'Only for text from an address.')],
    'src/menu.controller.ts': [('@Body({ schema: NewDish })', 'A note for the pipe. Without it, nothing is checked.')]}

CODES['silent'] = nest({**B,'src/menu.controller.ts':r'''
import { Body, Controller, Post } from "@nestjs/common";
import { NewDish } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}
  @Post("checked") checked(@Body({ schema: NewDish }) dish: NewDish) { return this.menu.add(dish); }
  @Post("typed") typed(@Body() dish: NewDish) { return this.menu.add(dish); }      // the schema is missing
}
''','client.mjs':r'''
import { call } from "./http.mjs";
await call("POST", "/menu/checked", { body: { name: 5 } });
await call("POST", "/menu/typed", { body: { name: 5 } });
'''},'The type alone checks nothing',client='node client.mjs',show=['src/menu.controller.ts'],log=True)

CODES['patch'] = nest({'src/main.ts': r'''
import { z } from "zod";

const NewDish = z.strictObject({ name: z.string().trim().min(2), price: z.number().int().min(1), tags: z.array(z.string()).default([]) });
const lazy = NewDish.partial();                                          // every field may be missing
const right = NewDish.omit({ tags: true })
  .extend({ tags: z.array(z.string()) })                                 // the same field without a default
  .partial()
  .refine(changes => Object.keys(changes).length > 0, "send at least one field");

const stored = { id: 1, name: "Masala dosa", price: 120, tags: ["veg", "spicy"] };
for (const [name, schema] of Object.entries({ lazy, right })) {
  for (const sent of [{ price: 130 }, {}]) {
    const r = schema.safeParse(sent);
    console.log(name.padEnd(6), JSON.stringify(sent).padEnd(14), r.success ? JSON.stringify({ ...stored, ...r.data }) : r.error.issues[0].message);
  }
}
'''},'A schema for changes, and a trap with defaults')

CODES['query'] = nest({**B,'src/dish.schema.ts':SCHEMA+r'''

export const DishQuery = z.object({
  max: z.coerce.number().int().positive().optional(),
  veg: z.stringbool().default(false),                            // knows true, false, yes, no, 1, 0, on, off
  sort: z.enum(["price", "name"]).default("name"),
  page: z.coerce.number().int().min(1).max(1000).default(1),
});
export type DishQuery = z.output<typeof DishQuery>;
''','src/menu.controller.ts':r'''
import { Controller, Get, Query } from "@nestjs/common";
import { DishQuery } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}
  @Get() list(@Query({ schema: DishQuery }) query: DishQuery) { return query; }     // sends back what it understood
}
''','client.mjs':r'''
import { call } from "./http.mjs";
for (const q of ["", "?max=100&veg=yes&sort=price", "?veg=false", "?page=0&sort=id", "?max=", "?colour=red", "?sort=name&sort=price"]) await call("GET", "/menu" + q);
console.log("z.coerce.boolean() on the text false gives", (await import("zod")).z.coerce.boolean().parse("false"));
'''},'Everything behind the question mark',client='node client.mjs',show=['src/dish.schema.ts','src/menu.controller.ts','client.mjs'])

CODES['output'] = nest({**B,'src/dish.schema.ts':SCHEMA+r'''

export const DishOut = z.object({ id: z.number(), name: z.string(), price: z.number(), tags: z.array(z.string()) });
''','src/menu.controller.ts':r'''
import { Controller, Get, Param, SerializeOptions, StandardSchemaSerializerInterceptor, UseInterceptors } from "@nestjs/common";
import { DishId, DishOut } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller()
export class MenuController {
  constructor(private readonly menu: MenuService) {}

  @Get("raw/:id") raw(@Param("id", { schema: DishId }) id: number) { return this.menu.one(id); }

  @UseInterceptors(StandardSchemaSerializerInterceptor) @SerializeOptions({ schema: DishOut })
  @Get("menu/:id") one(@Param("id", { schema: DishId }) id: number) { return this.menu.one(id); }

  @UseInterceptors(StandardSchemaSerializerInterceptor) @SerializeOptions({ schema: DishOut })
  @Get("broken") broken() { return { id: 1, name: "Masala dosa", price: "120", tags: [] }; }      // price is text
}
''','client.mjs':r'''
import { call } from "./http.mjs";
await call("GET", "/raw/1");
await call("GET", "/menu/1");
await call("GET", "/broken");
'''},'A schema for what goes out',client='node client.mjs',show=['src/dish.schema.ts','src/menu.controller.ts'],log=True,log_keep='ERROR')
ENV=r'''
import { z } from "zod";

export const Env = z.object({
  PORT: z.coerce.number().int().min(1).max(65_535).default(3000),
  KITCHEN_NAME: z.string().min(1),
  OPEN_HOUR: z.coerce.number().int().min(0).max(23).default(8),
  DATABASE_URL: z.url({ protocol: /^postgres(ql)?$/ }),
  STAFF_KEY: z.string().min(16),
  DOCS: z.stringbool().default(false),
});
export type Env = z.output<typeof Env>;
'''
CAPP=r'''
import { Controller, Get, Injectable, Module } from "@nestjs/common";
import { ConfigModule, ConfigService } from "@nestjs/config";
import { Env } from "./env.schema.js";

@Injectable()
export class Settings extends ConfigService<Env, true> {}        // true: every name was checked, so nothing can be undefined

@Controller()
class HoursController {
  private readonly open: number;
  constructor(settings: Settings) { this.open = settings.get("OPEN_HOUR", { infer: true }); }
  @Get("hours") hours() { return { open: this.open, type: typeof this.open }; }
}

@Module({
  imports: [ConfigModule.forRoot({ validationSchema: Env })],     // reads .env and the environment, then checks
  controllers: [HoursController],
  providers: [Settings],
})
export class AppModule {}
'''
DOT=r'''
KITCHEN_NAME=Asha's kitchen
OPEN_HOUR=9
DATABASE_URL=postgres://shop:local@localhost:5432/shop
STAFF_KEY=only-for-my-own-laptop
'''
C={'src/env.schema.ts':ENV,'src/app.module.ts':CAPP,'src/main.ts':MAIN,'.env':DOT,'http.mjs':CALL}
CODES['config']=nest({**C,'client.mjs':'import { call } from "./http.mjs";\nawait call("GET", "/hours");\n'},'Settings that are checked before the first request',client='node client.mjs',show=['src/env.schema.ts','src/app.module.ts','.env'])
CODES['badenv']=nest({**C,'.env':r'''
KITCHEN_NAME=
OPEN_HOUR=nine
DATABASE_URL=mysql://shop:local@localhost/shop
STAFF_KEY=short-secret
''','src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";

try {
  const { AppModule } = await import("./app.module.js");
  await NestFactory.create(AppModule, { logger: false, abortOnError: false });
} catch (e) { console.log((e as Error).message); process.exitCode = 1; }
'''},'Four mistakes, and the start says all of them',expect='fail',show=['.env'])
CODES['sources']=nest({**C,'src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule, Settings } from "./app.module.js";

const app = await NestFactory.createApplicationContext(AppModule, { logger: false });
const s = app.get(Settings);
console.log("OPEN_HOUR", s.get("OPEN_HOUR"), "| DOCS", s.get("DOCS"), "| process.env.OPEN_HOUR is a", typeof process.env.OPEN_HOUR);
'''},'Which source wins',show=['src/main.ts'])
CODES['sources'].update(pre='tsc -p . && node dist/main.js && OPEN_HOUR=11 node dist/main.js && OPEN_HOUR= node dist/main.js || true',shown_cmd='$ npx tsc -p .\n$ node dist/main.js                    # 9 stands in .env\n$ OPEN_HOUR=11 node dist/main.js       # and 11 in the environment\n$ OPEN_HOUR= node dist/main.js         # an empty text in the environment')

SW=r'''
import { INestApplication } from "@nestjs/common";
import { DocumentBuilder, SwaggerModule } from "@nestjs/swagger";

export function describe(app: INestApplication) {
  const info = new DocumentBuilder().setTitle("Menu service").setVersion("1.0").addApiKey({ type: "apiKey", in: "header", name: "x-staff-key" }, "staff").build();
  return SwaggerModule.createDocument(app, info);
}
'''
CODES['openapi']=nest({**B,'src/dish.schema.ts':SCHEMA+r'''

export const DishOut = z.object({ id: z.int(), name: z.string(), price: z.int(), tags: z.array(z.string()) });
''','src/describe.ts':SW,'src/menu.controller.ts':r'''
import { Body, Controller, Get, Param, Post, SerializeOptions, StandardSchemaSerializerInterceptor, UseInterceptors } from "@nestjs/common";
import { ApiCreatedResponse, ApiNotFoundResponse, ApiOkResponse, ApiOperation, ApiSecurity } from "@nestjs/swagger";
import { DishId, DishOut, NewDish } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller("menu")
@UseInterceptors(StandardSchemaSerializerInterceptor) @SerializeOptions({ schema: DishOut })
export class MenuController {
  constructor(private readonly menu: MenuService) {}

  @Get(":id")
  @ApiOperation({ summary: "One dish" }) @ApiOkResponse({ standardSchema: DishOut }) @ApiNotFoundResponse({ description: "No such dish" })
  one(@Param("id", { schema: DishId }) id: number) { return this.menu.one(id); }

  @Post()
  @ApiOperation({ summary: "Add a dish" }) @ApiSecurity("staff") @ApiCreatedResponse({ standardSchema: DishOut })
  add(@Body({ schema: NewDish }) dish: NewDish) { return this.menu.add(dish); }
}
''','src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { SwaggerModule } from "@nestjs/swagger";
import { AppModule } from "./app.module.js";
import { describe } from "./describe.js";

const app = await NestFactory.create(AppModule, { logger: false });
if (process.env.DOCS !== "no") SwaggerModule.setup("docs", app, () => describe(app));    // /docs and /docs-json
await app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs':r'''
const doc = await (await fetch(process.env.BASE + "/docs-json")).json();
const page = await fetch(process.env.BASE + "/docs");
console.log("OpenAPI", doc.openapi, "|", Object.entries(doc.paths).map(([p, m]) => p + " " + Object.keys(m)).join(", "), "| page", page.status);
const show = (title, x) => console.log("\n" + title + "\n" + JSON.stringify(x, null, 1).replace(/\n\s+/g, " "));
show("the id:", doc.paths["/menu/{id}"].get.parameters);
show("the body of POST:", doc.paths["/menu"].post.requestBody);
show("the answers of GET:", doc.paths["/menu/{id}"].get.responses);
show("the lock of POST:", doc.paths["/menu"].post.security);
'''},'A description that nobody typed twice',client='node client.mjs',show=['src/menu.controller.ts','src/describe.ts','src/main.ts','client.mjs'])

CODES['openapi']['notes'] = {'src/menu.controller.ts': [
    ('@SerializeOptions({ schema: DishOut })', 'Filters the answers of the whole class.'),
    ('@ApiOkResponse({ standardSchema', 'Puts the same schema into the document.'),
    ('@ApiSecurity("staff")', 'A remark in the document. It locks nothing.')]}
CODES['versions']=nest({**B,'src/menu.controller.ts':r'''
import { Controller, Get, Header, Param, Version, VERSION_NEUTRAL } from "@nestjs/common";
import { DishId } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller({ path: "menu", version: "1" })
export class MenuV1Controller {
  constructor(private readonly menu: MenuService) {}
  @Get(":id") @Header("deprecation", "@1798761600")                // the first second of 2027
  one(@Param("id", { schema: DishId }) id: number) { const { name, price } = this.menu.one(id); return { id, name, price }; }
}

@Controller({ path: "menu", version: "2" })
export class MenuV2Controller {
  constructor(private readonly menu: MenuService) {}
  @Get(":id") one(@Param("id", { schema: DishId }) id: number) {
    const { name, price } = this.menu.one(id);
    return { id, name, price: { amount: price, currency: "INR" } };   // a number became an object: old clients would break
  }
}

@Controller({ path: "health", version: VERSION_NEUTRAL })
export class HealthController { @Get() ok() { return "ok"; } }
''','src/app.module.ts':r'''
import { Module, StandardSchemaValidationPipe } from "@nestjs/common";
import { APP_PIPE } from "@nestjs/core";
import { HealthController, MenuV1Controller, MenuV2Controller } from "./menu.controller.js";
import { MenuService } from "./menu.service.js";

@Module({
  controllers: [MenuV1Controller, MenuV2Controller, HealthController],
  providers: [MenuService, { provide: APP_PIPE, useClass: StandardSchemaValidationPipe }],
})
export class AppModule {}
''','src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { VersioningType } from "@nestjs/common";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create(AppModule, { logger: false });
app.enableVersioning({ type: VersioningType.URI });
await app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs':r'''
import { call } from "./http.mjs";
const old = await call("GET", "/v1/menu/1");
console.log("  deprecation:", old.headers.get("deprecation"));
await call("GET", "/v2/menu/1");
await call("GET", "/menu/1");
await call("GET", "/v3/menu/1");
await call("GET", "/health");
'''},'Two versions beside each other',client='node client.mjs',show=['src/menu.controller.ts','src/main.ts','client.mjs'])

CODES['strictpipe']=nest({**B,'src/strict.pipe.ts':r'''
import { ArgumentMetadata, Injectable, InternalServerErrorException, StandardSchemaValidationPipe } from "@nestjs/common";

@Injectable()
export class StrictPipe extends StandardSchemaValidationPipe {
  constructor() { super(); }
  override async transform<T>(value: T, where: ArgumentMetadata): Promise<T> {
    if (where.type === "body" && !where.schema) throw new InternalServerErrorException("this route has no schema for its body");
    return super.transform(value, where);
  }
}
''','src/app.module.ts':APP.replace('import { Module, StandardSchemaValidationPipe } from "@nestjs/common";','import { Module } from "@nestjs/common";').replace('useClass: StandardSchemaValidationPipe','useClass: StrictPipe').replace('import { MenuService } from "./menu.service.js";','import { MenuService } from "./menu.service.js";\nimport { StrictPipe } from "./strict.pipe.js";'),
'src/menu.controller.ts':r'''
import { Body, Controller, Post } from "@nestjs/common";
import { NewDish } from "./dish.schema.js";
import { MenuService } from "./menu.service.js";

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}
  @Post("checked") checked(@Body({ schema: NewDish }) dish: NewDish) { return this.menu.add(dish); }
  @Post("typed") typed(@Body() dish: NewDish) { return this.menu.add(dish); }
}
''','client.mjs':r'''
import { call } from "./http.mjs";
await call("POST", "/menu/checked", { body: { name: "Vada", price: 80 } });
await call("POST", "/menu/typed", { body: { name: "Vada", price: 80 } });
'''},'A pipe that insists on a schema',client='node client.mjs',show=['src/strict.pipe.ts','client.mjs'])

CODES['breaking']=nest({'src/main.ts':r'''
import { z } from "zod";

const before = { in: z.object({ name: z.string(), note: z.string().optional() }), out: z.object({ id: z.int(), price: z.int() }) };
const after = { in: z.object({ name: z.string(), note: z.string() }), out: z.object({ id: z.int(), price: z.string(), tags: z.array(z.string()) }) };

type Shape = { properties: Record<string, { type?: string }>; required?: string[] };
const shape = (s: z.ZodType, io: "input" | "output") => z.toJSONSchema(s, { io }) as unknown as Shape;

function compare(dir: "in" | "out", a: Shape, b: Shape) {
  const found: string[] = [], say = (bad: boolean, text: string) => found.push(`${bad ? "BREAKS" : "fine  "} ${dir.padEnd(3)} ${text}`);
  for (const f of new Set([...Object.keys(a.properties), ...Object.keys(b.properties)])) {
    const x = a.properties[f], y = b.properties[f], was = a.required?.includes(f), is = b.required?.includes(f);
    if (!y) say(dir === "out", `${f} is gone`);
    else if (!x) say(dir === "in" && !!is, `${f} is new${is && dir === "in" ? " and must be sent" : ""}`);
    else if (x.type !== y.type) say(true, `${f} was ${x.type} and is ${y.type}`);
    else if (dir === "in" && !was && is) say(true, `${f} must be sent now`);
    else if (dir === "out" && was && !is) say(true, `${f} may be missing now`);
  }
  return found;
}
const all = [...compare("in", shape(before.in, "input"), shape(after.in, "input")), ...compare("out", shape(before.out, "output"), shape(after.out, "output"))];
console.log(all.join("\n"));
process.exitCode = all.some(l => l.startsWith("BREAKS")) ? 1 : 0;
'''},'Compare two contracts',expect='fail')

CODES['setup'] = show(r'''
npm install zod@4.6.7 @nestjs/config@12.1.2 @nestjs/swagger@12.2.0
''', 'Three packages for this chapter', lang='bash', note='A command to type in the folder of your project',
    result='The command is the same in PowerShell on Windows and in the terminal of macOS and Linux. Everything else is already there from the chapter on the start of NestJS.')
CODES['dto'] = show(r'''
import { IsInt, IsString, Length, Max, Min } from "class-validator";

export class NewDishDto {
  @IsString() @Length(2, 40) name!: string;
  @IsInt() @Min(1) @Max(10_000) price!: number;
}
// in the controller: add(@Body() dish: NewDishDto), with a global ValidationPipe({ whitelist: true, forbidNonWhitelisted: true })
''', 'The older way, which you will meet in many projects', lang='ts',
    result='The rules stand as decorators on a class, and the ValidationPipe of Nest reads them. It needs the packages class-validator and class-transformer.')

PARTS = [
    part('setup', '💻', 'Three packages', '''
<p>In {{ch:nest-pipeline}} you wrote a pipe by hand. It checked two fields and needed twelve lines. This chapter lets a schema do that work, and then uses the same idea for two more borders of your program, the settings at the start and the description for other people.</p>
[[setup]]
<p><code>zod</code> is the library for schemas that you know from {{ch:js-express}}. <code>@nestjs/config</code> reads settings. <code>@nestjs/swagger</code> writes the description of your API. The word Swagger is the old name of a format that is called OpenAPI today, and the package has kept the old name.</p>
''', kw=['install', 'zod', '@nestjs/config', '@nestjs/swagger', 'Windows', 'macOS', 'Linux']),

    part('contract', '📜', 'A contract at the door', '''
<p>A baker orders flour. On the phone he says that he needs some bags soon. The mill sends five bags of the wrong kind on Friday, and both sides are sure that they are right. After that they write an order form. It has a box for the kind of flour, a box for the number of bags and a box for the day. The number must be a whole one. The mill does not begin to load before the form is complete. If a box is empty, the form comes back within a minute, and nobody has driven a truck for nothing.</p>
<p>This form is a <b>contract</b>. It says what one side must send and what the other side promises to understand. In a web service the baker is the client, the mill is your method, and the form is a <b>schema</b>. A schema is a description of data that a program can check. There is one difference to the paper form. A person at the mill can read a sloppy seven and guess. A schema does not guess unless you tell it to.</p>
<h3>Three descriptions of one thing</h3>
<p>Without a schema, the same knowledge lives in three places. The type says that <code>price</code> is a number. The pipe says that it is a whole number from 1. The page with the documentation says whatever was true in spring. Suppose that the kitchen decides on a highest price of 10,000. Somebody has to change three files. With 30 routes and four fields each, that makes 120 fields that are written down three times, or 360 lines which must agree with each other. Nobody notices when they do not, until a client believes the wrong one.</p>
<p>So the description should exist once, and the other two should be made from it. That is what happens here. The schema is written by hand. The type is computed from it. The documentation comes in a later lesson and is computed as well.</p>
[[schema]]
<h3>How the parts fit together</h3>
<p>Read the file with the schemas first. <code>z.strictObject</code> refuses fields that it does not know. <code>trim()</code> changes the value, so a schema can also clean. <code>default([])</code> fills in a list when none was sent. The line with <code>z.output</code> gives a type to TypeScript, the shape of the data after the check. It has the same name as the schema, and that is allowed, because types and values live in different worlds.</p>
<p>In the controller, <code>@Body({ schema: NewDish })</code> puts the schema next to the argument. It does not check anything. It is a note, like everything with an @. The work is done by <code>StandardSchemaValidationPipe</code>, which the module registers for the whole app. For each argument it asks if there is a schema. If yes, it checks and hands on the clean value. If no, it lets the value pass.</p>
<p>The name of this pipe tells you something. <b>Standard Schema</b> is an agreement between several libraries on one small function, with the name <code>~standard</code>, that every schema has. Nest calls only this function. So zod is a choice and not a must. Valibot or ArkType would work with the same pipe. The pipe is young. It is part of version 11.1.19 already, but older projects do not have it.</p>
<h3>The six answers</h3>
<p>The first dish was cleaned. The spaces around the name are gone, and an empty list of tags was added. The empty POST that began this whole story gives a 400 now. The third request has four mistakes, and all four are in the answer, each with the path to the field. The path <code>tags.0</code> means the first entry in the list. Then come the ids. <code>/menu/1</code> is good, <code>abc</code> cannot become a number, and <code>-3</code> is a number but no id. Our schema <code>DishId</code> uses <code>z.coerce</code>, which first turns the text into a number. In the last chapter <code>ParseIntPipe</code> would have accepted the -3.</p>
<h3>The gap that remains</h3>
<p>One thing can still go wrong, and it is easy to miss. Two routes here look almost the same.</p>
[[silent]]
<p>The second route has a type and no schema. A name with the value 5 went straight into the list of dishes, and the answer was 201. The compiler was content, because it believes the type. The pipe was content, because there was nothing to check. Pay attention to the word after <code>@Body(</code> in every review. In the assignments you will build a pipe that refuses such a route.</p>
<h3>The older way</h3>
<p>In most projects that are more than a year old you will find another form.</p>
[[dto]]
<p>Such a class is called a <b>DTO</b>, a data transfer object. It works well, and there is no reason to rewrite a healthy project. Its weak spot is that the rules are decorators beside a type, so the two can disagree. If you write <code>@IsInt() price!: string</code>, nobody complains. Without the option <code>whitelist</code>, unknown fields travel on. The documentation of Nest says that both pipes can be used side by side, because each one looks only at its own kind of argument. So you can write new routes with schemas and leave the old ones alone.</p>
<h3>Why strict is the better habit</h3>
<p>In March 2012 a user of GitHub sent one field more than the form for public keys had, and so he put his key into a project that was not his. GitHub wrote in its <a href="https://github.blog/news-insights/the-library/public-key-security-vulnerability-and-mitigation/" target="_blank" rel="noopener">report</a> that the parameters of the form had not been checked properly. The name for this is <b>mass assignment</b>. A field that you did not expect is copied into the database together with the others. A schema stops it in both forms. <code>z.strictObject</code> refuses the request, and <code>z.object</code> drops the unknown field in silence. For bodies, strict is kinder. A client who writes <code>pirce</code> learns it at once.</p>
<h3>What it costs, and where it ends</h3>
<p>Checking a small body takes a few thousandths of a millisecond. A list with ten thousand entries takes longer and blocks everybody else for that time, so give every list a highest length. The check also needs a limit on the size of the body before it, and that is still the job of Express.</p>
<p>A schema knows the form and not the world. It can say that an id is a positive number. It cannot say that dish 7 exists or that Asha may change it. Do not put questions to the database into a schema, although some libraries allow it. The service answers those, and it answers them with its own errors.</p>
<p>The wrong belief to drop here is that a check in the web page makes the check on the server unnecessary. The check in the page is there for comfort. Anybody can call your address without the page, as every program on this site does.</p>
''', qa=True, qa_why='From each schema you can read your test cases, one below and one above each border, one missing field, one wrong type and one unknown field.',
        kw=['contract', 'schema validation', 'zod', 'Standard Schema', 'StandardSchemaValidationPipe', 'z.strictObject', 'z.output', 'DTO', 'class-validator', 'ValidationPipe', 'whitelist', 'mass assignment', '@Body schema']),

    part('inputs', '🔤', 'Addresses, questions and changes', '''
<p>A telegram had no small letters and no commas, and each word cost money. People wrote COME MONDAY NOT TUESDAY, and the reader had to rebuild the meaning. Sometimes the word NOT got lost on the way. A letter in an envelope can say much more, with sentences and a list on a second page. If you run an office that receives both, you need two different kinds of care. For a telegram you ask what the words were supposed to mean. For a letter you may expect that the sender said it properly.</p>
<p>The part of an address after the question mark is a telegram. It is called the <b>query</b>, and it has only text. The JSON body is the letter. It has numbers, lists and yes or no as real values. So the rule from {{ch:js-express}} still holds. Turn values for addresses, and do not turn them for bodies. The picture of the telegram has a limit. A clerk could ask back. Your schema must decide alone, and that is why its decisions should be boring and easy to predict.</p>
[[query]]
<h3>Go through the seven questions</h3>
<p>The first request sent nothing, and the method still got a complete object, thanks to the defaults. In the second, <code>max</code> is a real number and <code>veg</code> is a real <code>true</code>. The third is the interesting one. The text <code>false</code> became <code>false</code>. That sounds natural, but look at the very last line of the output. The other tool, <code>z.coerce.boolean()</code>, makes <code>true</code> out of the same text. It uses the rule of JavaScript, in which every text that is not empty counts as true. A guest who says that he does not want only vegetarian dishes would get only those. Use <code>z.stringbool()</code>, which knows a list of words.</p>
<p>The fourth request has two mistakes and hears about both. In the fifth, <code>max=</code> has nothing behind it. JavaScript turns an empty text into 0, and it was only the rule <code>positive()</code> that caught it. With a rule that allows 0, the empty box of a web form would have become a real zero. The sixth has an unknown word <code>colour</code>, and it was ignored. I chose <code>z.object</code> here and not the strict form. Links are passed around, and programs add their own marks to them, for example to count visitors. A page that dies because of an extra word in the address is not friendly. The last request sent <code>sort</code> twice. Express makes a list of it, a list is not one of the two words, and so it was refused.</p>
<div class="viz" data-viz="ndquery"></div>
<p>Try the empty text and the word <code>no</code> with both rules for <code>veg</code>. The case that you should remember is the one where no error appears and the meaning is turned around.</p>
<p>Look at <code>page</code> once more. It has a highest value of 1,000. A robot that asks for page 900,000 would make the database count through all those rows. The next chapter shows why this is slow and what to use instead.</p>
<h3>Changes are a third kind of input</h3>
<p>A new dish needs all fields. A change needs only those that change. This is the difference between POST and PATCH. It looks as if zod had the perfect tool, because <code>partial()</code> makes every field optional. The next program sends a new price through two schemas and lays the result over the stored dish.</p>
[[patch]]
<p>Read the first line slowly. The caller sent a price, and the tags of the dish are gone. Nobody asked for that. <code>NewDish</code> has a default for <code>tags</code>, an empty list. <code>partial()</code> allows the field to be missing, but the default then does what defaults do and fills it in. For a new dish this was helpful. For a change it destroys data, and even the empty change in the second line does it. No error appears in any log. Some weeks later somebody asks why so many dishes have lost their tags.</p>
<p>The third line shows the repair. The schema for changes gets the field again without a default. It also has one more rule, that at least one field is sent, because an empty change is nearly always a mistake of the caller.</p>
<div class="viz" data-viz="ndpatch"></div>
<h3>By hand</h3>
<p>Do the merge once on paper. Stored is <code>{ name: "Masala dosa", price: 120, tags: ["veg", "spicy"] }</code>. The schema gives <code>{ price: 130, tags: [] }</code>. The code writes <code>{ ...stored, ...changes }</code>. JavaScript copies the three stored fields first. Then it copies the changes over them. <code>price</code> becomes 130, and <code>tags</code> becomes the empty list. With the right schema the changes are only <code>{ price: 130 }</code>, so the second copy touches one field. The code of the merge is the same in both cases. The mistake was in the schema, one file away.</p>
<h3>How coercion works inside</h3>
<p><code>z.coerce.number()</code> calls <code>Number(value)</code> and then checks the result as usual. It does nothing clever. So everything strange about <code>Number</code> comes along. An empty text gives 0, <code>null</code> gives 0, <code>true</code> gives 1, and <code>"1e3"</code> gives 1000. In an address this is mostly harmless. In a JSON body, a missing price that was sent as <code>null</code> would become a price of zero. That is the reason for the rule at the beginning of this lesson.</p>
<h3>What it costs, and a wrong belief</h3>
<p>You will write two or three schemas for one thing, one for new, one for changes and one for answers. It is tempting to build all of them from one big schema with <code>partial</code>, <code>omit</code> and <code>extend</code>. Two steps are fine. When you have to think about what a schema contains, write it out. A few repeated lines cost less than lost tags.</p>
<p>Many people believe that a null and a missing field are the same. In a change they are two different messages. A missing <code>note</code> means leave it alone. A <code>note</code> with the value <code>null</code> means delete it. Decide for each field if <code>null</code> is allowed, write <code>.nullable()</code> only there, and say so in the documentation.</p>
''', qa=True, qa_why='Send a PATCH with one field and compare all other fields before and after. This one test finds defaults that delete data.',
        kw=['query parameters', '@Query schema', 'z.coerce', 'z.stringbool', 'boolean query parameter', 'PATCH', 'partial', 'default value', 'PUT vs PATCH', 'null vs undefined', 'pagination limit']),

    part('outputs', '📤', 'What leaves the building', '''
<p>A doctor writes a letter to the employer of a patient. The file on his desk holds everything, the blood values, the family, the worries. Into the letter goes one sentence, that the patient cannot work until Thursday. He does not take the file and black out the secret lines. He takes an empty sheet and writes down what the employer needs. If a new page is added to the file tomorrow, the letter does not change.</p>
<p>In a service, the file is the row from the database, and the letter is the answer. Most programs send the row. It is the shortest code, <code>return this.menu.one(id)</code>, and on the first day the row holds nothing secret. The comparison with the doctor fails in one point that matters. A doctor sees what he writes. When a method returns an object, nobody looks at it.</p>
<h3>How a secret gets out</h3>
<p>Think of a table for dishes with four columns, and all four are for guests. In spring somebody adds a fifth, <code>cost</code>, what the kitchen pays for the ingredients. The change is in the database and in one admin page. Nobody touched the route for guests, so nobody tested it. From this day on every guest gets the cost of every dish. The web page does not show it, but it is in the answer, and one look at the network tab of the browser is enough. If the table holds users and the column holds a password hash, the story gets worse.</p>
<p>The OWASP list of API risks puts this together with the unknown fields of the last lesson, under the name broken object property level authorization. One direction is a field that gets in and should not. The other is a field that gets out.</p>
<h3>A list of what may leave</h3>
<p>The cure is the empty sheet. A second schema says what may leave, and everything else stays inside.</p>
[[output]]
<p>The route <code>/raw/1</code> sends the row, with <code>cost: 38</code>. The route <code>/menu/1</code> calls the same service and gets the same row, but the answer has only the four fields of <code>DishOut</code>. The work is done by <code>StandardSchemaSerializerInterceptor</code>. An interceptor is the right station, because it holds the result in its hands on the way out. The decorator <code>@SerializeOptions</code> tells it which schema to use. Here both stand at the method, so that you can compare. In a real service you write the interceptor once for the whole app and the schema above the controller.</p>
<p>Notice that <code>DishOut</code> uses <code>z.object</code> and not the strict form. This time the silent dropping is exactly what we want. A strict schema would answer every request with an error as soon as the row has a new column.</p>
<h3>When your own answer is wrong</h3>
<p>The last route returns a price that is a text. This happens more often than one thinks. As you know from {{ch:js-express-data}}, the driver for Postgres gives you a <code>numeric</code> column as text. The output schema notices it, and the client gets a 500. The log says what was wrong. At first this feels too hard. The dish was there, and now nobody can see it. But a client that calculates with <code>"120" + 5</code> gets 1205, and nobody would know why. A loud mistake on the first day of testing is cheap. A silent one is paid for by somebody else.</p>
<p>The status is right too. The caller did nothing wrong, so it is a 500 and not a 400. And the message of the schema goes only to the log. A list of your own field names in the answer helps nobody outside.</p>
<h3>Inside the interceptor</h3>
<p>The method returns, and the value flows into the Observable that you know from {{ch:nest-pipeline}}. The interceptor looks for the schema at the method first and then at the class. If the value is an array, it checks each entry with the same schema, so a list of dishes needs no schema of its own. Files and streams pass untouched. Then the result of the schema takes the place of the original value. The original row is not changed. If a cache holds it, it still has all its fields.</p>
<p>Since the schema creates a new object, it can also convert. A <code>Date</code> can become a text in one fixed form, and a price in paise can become rupees. Use this with care. Two or three conversions are practical. When the schema begins to calculate, the logic has moved to a place where nobody looks for it.</p>
<h3>Do it by hand first</h3>
<p>You do not need an interceptor to follow the idea. A small function is enough, <code>const toGuest = d => ({ id: d.id, name: d.name, price: d.price, tags: d.tags })</code>. It names each field that may leave, and it is a perfectly good solution for a small service. What you should not do is the opposite, <code>delete dish.cost</code> or <code>const { cost, ...rest } = dish</code>. Such a line names what must stay inside. It is correct today. When the next secret column comes, it is wrong, and it does not tell you.</p>
<h3>What it costs</h3>
<p>Each answer is walked through once more. For a list of 50 dishes this is not worth a thought. For an export of 100,000 rows it is, and there you should choose the columns in the SQL and stream the result. Choosing columns in the SQL is a good habit in any case, because a value that was never read cannot leak. The next chapter returns to this.</p>
<p>The wrong belief behind most leaks is that hiding something in the page hides it. The page is only one reader of your answer. What has left the building is public.</p>
''', qa=True, qa_why='Compare the keys of each answer with a fixed list. An extra key must turn the test red, because a new column in the table is the usual way for a leak.',
        kw=['response schema', 'StandardSchemaSerializerInterceptor', '@SerializeOptions', 'data leak', 'excessive data exposure', 'BOPLA', 'allow list', 'output validation', 'ClassSerializerInterceptor', 'password hash leak']),

    part('config', '⚙️', 'Settings: checked before the doors open', '''
<p>Before a plane leaves, the crew reads a list aloud. Fuel, doors, lights, weather. Nobody says that they will look at the fuel later, when they need it. The list takes three minutes, and if one item is wrong, the plane stays on the ground. On the ground this is annoying. In the air it would be something else.</p>
<p>A server has such a moment as well, the second before it begins to listen. It needs an address for the database, a key, a port, a few numbers. These are called <b>configuration</b>, values that differ between your laptop, the test system and the real one, while the code stays the same. They come from outside, usually from <b>environment variables</b>, a list of names and texts that the operating system gives to each program. The crew can look at the fuel with their own eyes, and that is where the comparison ends. A program can only check whether a setting is present and has the right form. Whether the password is accepted is known only after the first connection.</p>
<h3>What happens without the list</h3>
<p>The usual way is to write <code>process.env.STAFF_KEY</code> at the place where it is needed. If the name is missing, this is <code>undefined</code>, and nothing happens. The service starts, the platform sees a healthy process and sends the visitors. Three hours later the first member of staff tries to remove a dish, and something fails with a strange message. In the worst case it does not even fail. A comparison between a missing header and a missing key is <code>undefined === undefined</code>, and that is true. The door is open because a setting was forgotten.</p>
<p>So settings are input from outside, just like a body, and they deserve the same treatment. One schema, one check, at one moment.</p>
[[config]]
<p>The schema is an ordinary one. <code>z.coerce</code> is right here, since the environment holds only text, like an address. <code>forRoot</code> is the form of a dynamic module from {{ch:nest-start}}. It reads the file <code>.env</code>, mixes it with the environment, and gives everything to the schema. The answer shows that <code>OPEN_HOUR</code> has arrived as a number.</p>
<p>The class <code>Settings</code> has no body. It gives the <code>ConfigService</code> of Nest a type, so that <code>settings.get("OPEN_HOR")</code> with a typing mistake is a red line in the editor. The controller reads the setting in its constructor, once. This has a nice effect. Whoever reads the class sees which settings it needs, and a test can hand in others.</p>
<h3>Four mistakes at once</h3>
<p>Now the same service with a bad file.</p>
[[badenv]]
<p>The process did not start, and one message names all four problems. You repair them in one round and not in four deployments. Look at what the message does not say. It names <code>STAFF_KEY</code> and says that it is too short, but the key itself is not in the text. The package takes care not to print rejected values, because this message ends up in a log that many people can read.</p>
<p>A start that fails sounds bad. Think of what the platform does. During a deployment, the new version is started beside the old one. If the new one ends with an error, the visitors stay with the old one, and nobody outside notices anything. The failed start has protected them. This is the same idea as the missing provider in {{ch:nest-start}}. Make mistakes appear at the start.</p>
<h3>Who wins when two places disagree</h3>
<p>The file says 9. The next runs set the same name in the environment as well.</p>
[[sources]]
<p>The environment wins over the file. This is what you want. The file <code>.env</code> is a convenience for your laptop. In the cloud, the platform sets the environment, and a file that somebody left in the folder by accident must not overrule it.</p>
<p>The third run is worth a long look. The name was set to an empty text, and the result is 0. The kitchen now opens at midnight. An empty text is not the same as a missing name, so the default of 8 did not help. <code>Number("")</code> is 0, and 0 is between 0 and 23. No rule was broken. This happens in real life when a script writes <code>OPEN_HOUR=$HOUR</code> and <code>HOUR</code> does not exist. For numbers in the environment, refuse the empty text first, for example with <code>z.string().min(1).pipe(z.coerce.number().int().min(0).max(23))</code>.</p>
<div class="viz" data-viz="ndenv"></div>
<h3>Secrets</h3>
<p>Some settings are secrets, and they need three more rules. Do not put them into the code or into the repository. Add <code>.env</code> to <code>.gitignore</code> on the first day, and commit a file <code>.env.example</code> with the names and no values. Give each environment its own secrets, so that a key from a laptop opens nothing in the real system. And make sure that a secret can be changed without a new version of the program. If one was committed by mistake, deleting the line is not enough, because the history keeps it. Replace the secret.</p>
<h3>A lesson from a large outage</h3>
<p>On 18 November 2025 a large part of the network of Cloudflare failed. A file with settings that their own system produced had grown to double its size. The program that read it had a limit of 200 entries, normally about 60 were in use, and when the limit was passed the program stopped working. In their <a href="https://blog.cloudflare.com/18-november-2025-outage/" target="_blank" rel="noopener">report</a>, one of the planned repairs is to treat configuration files made by Cloudflare itself in the same way as input from users. That is the whole message of this lesson. A setting is input, also when it comes from your own house.</p>
<h3>What it costs, and a wrong belief</h3>
<p>You have to list every setting in one file, and a new one needs a line there. That is a small price for a file which also answers the question of what this service needs to run. It is not worth much for a script with one setting. There, a simple <code>if</code> does it.</p>
<p>Keep the list short. Every setting is a switch, and nobody tests all positions of 60 switches. If a value has been the same in all environments for a year, it is not a setting. Write it into the code as a constant.</p>
<p>It is a common belief that a good default makes a service safer. For a port or an hour, it does. For a secret, a default is a hole. If <code>STAFF_KEY</code> had a default, then a forgotten setting would mean that the whole world knows the key, since it stands in your repository. Secrets and addresses of databases never get a default.</p>
''', qa=True, qa_why='Start the service once with each required setting missing and once with an empty text. It must refuse to start and name the setting, and the value of a secret must not be in the message.',
        kw=['configuration', '@nestjs/config', 'ConfigModule', 'ConfigService', 'environment variables', '.env', 'fail fast', 'secrets', 'validationSchema', 'process.env', 'empty string', 'Cloudflare outage', 'twelve factor']),

    part('openapi', '🗺️', 'A map that draws itself', '''
<p>A new teacher comes to a large school. In the entrance hang two maps. One was painted by an artist, and it is beautiful. It shows the library where the canteen has been since last summer. The other is printed each morning from the plan of the caretaker. It is plain, and every room is where it says. After the first week, nobody looks at the painted one any more. A map that is wrong once is not believed again.</p>
<p>Clients of your service need such a map. They want to know which addresses exist, what to send and what comes back. <b>OpenAPI</b> is a format for it, one JSON document that describes a whole API so that programs can read it. The painted map is the page in a wiki that somebody wrote by hand. The printed one is a document that comes out of the running code. The school map has one advantage. A teacher who gets lost can ask somebody. A program that uses your document cannot.</p>
<h3>Where the facts come from</h3>
<p>Nest already knows nearly everything. It has the paths and methods from the decorators, and since the first lesson of this chapter it has the schemas. The package <code>@nestjs/swagger</code> walks through all controllers, reads these notes and writes them down in the format of OpenAPI.</p>
[[openapi]]
<h3>Compare the document with the schema</h3>
<p>Take the body of the POST. <code>minLength: 2</code> and <code>maxLength: 40</code> stand in the document, and nobody typed them there. They come from <code>.min(2).max(40)</code> in <code>NewDish</code>. <code>additionalProperties: false</code> is the strict object. <code>tags</code> is not in the list of required fields, because it has a default. If you change the highest price tomorrow, the document changes with the next start.</p>
<p>The answers need one line of your own, <code>@ApiOkResponse({ standardSchema: DishOut })</code>. It is the same schema that filters the answer, so what the document promises and what leaves the building cannot drift apart. The price in it has the large number 9007199254740991 as a limit. That is the largest whole number that JavaScript holds exactly, and zod adds it for <code>z.int()</code>.</p>
<p>Two more things have to be said by hand, because no schema knows them. <code>@ApiNotFoundResponse</code> names a possible error, and <code>@ApiSecurity("staff")</code> says that this route needs a key. Notice that this decorator is only a remark in the map. It locks nothing. The guard locks. If you forget the guard, the map still shows a lock on an open door.</p>
<h3>What people do with it</h3>
<p>The address <code>/docs</code> shows a page on which you can read every route and try it out. This is the smallest use. The larger one is the document at <code>/docs-json</code>. A tool can read it and write a client in TypeScript, Kotlin or Swift, with all types. The team for the mobile app does not type a single field name. Test tools can read it and produce requests at the borders of every rule. And you can compare two versions of the document, which is the topic of the next lesson.</p>
<h3>Input and output are not the same</h3>
<p>A schema has two sides, and this is a detail that senior people trip over as well. What goes into <code>NewDish</code> may lack the tags. What comes out always has them. So the document has to use the input side for bodies and the output side for answers. Nest does this for you. If you call <code>z.toJSONSchema</code> yourself, you must say which side you want, with <code>io: "input"</code> or <code>io: "output"</code>, as you will see in the second assignment.</p>
<p>Not everything in a schema can be written into the document. A rule such as <code>refine(changes => ...)</code> is a piece of JavaScript, and OpenAPI has no words for it. Put such rules into the description as a sentence, or a client will follow the document and still get a 400.</p>
<h3>How the document is made</h3>
<p>The function <code>createDocument</code> runs once, when somebody asks for the page the first time, because we gave <code>setup</code> a function and not a finished document. It costs a few milliseconds and some memory. After that, requests to other routes do not get slower, since nothing on their way has changed.</p>
<p>An API that others are meant to use should show this page in the real system too. For an inside service, the document is a helpful list for an attacker too, so switch it off with a setting, as <code>main.ts</code> does with <code>DOCS</code>. This is not a lock. If an open route is dangerous, the missing guard is the problem and not the map.</p>
<h3>What it costs, and when to leave it out</h3>
<p>Good documents need good words. The generated part says that <code>price</code> is a whole number. It does not say that it is in rupees and includes the tax. Add <code>.describe("whole rupees, tax included")</code> to the schema, and the sentence appears in the document. Without such sentences, you have a map with rooms and no names.</p>
<p>If the only client is a web page in the same repository, written in TypeScript by the same people, you can share the zod schemas directly and skip the document.</p>
<p>A widespread belief says that you must write the document first and the code afterwards, or the other way round, and that one side is wrong. Both work. What fails is to have two sources by hand. Choose one, and let a program make the other.</p>
''', qa=True, qa_why='The JSON document is a complete list of routes with all borders. Feed it to your test tool, and check in the pipeline that every documented lock has a guard.',
        kw=['OpenAPI', 'Swagger', '@nestjs/swagger', 'SwaggerModule', 'DocumentBuilder', 'API documentation', 'standardSchema', 'ApiOkResponse', 'generated client', 'JSON Schema', 'z.toJSONSchema', 'API first']),

    part('versions', '🔀', 'When the contract has to change', '''
<p>A town wants to replace its electric sockets with a better kind. It could change all of them in one night. In the morning, nobody could plug in a lamp. So for some years, each room gets a new socket beside the old one. Shops stop selling lamps for the old kind. At last an inspector goes from house to house, and where nothing is plugged in any more, the old socket is removed. This takes long, it is boring, and nobody sits in the dark.</p>
<p>Your answers and bodies are the sockets, and the clients are the lamps. A web page can be replaced within a minute. An app on the phone of a customer cannot. It was installed a year ago, and it still sends what it sent on that day. The comparison is weak in one place. A town can count its houses. You may not even know who your clients are, unless you ask them to send a name or a key.</p>
<h3>Which changes are harmless</h3>
<p>Not each change breaks a client. The answer depends on the direction, and it is easy to work out if you take the place of the old client for a moment. When it sends something, the new server must still accept it. So the server may ask for less than before and never for more. When it reads something, everything that it knows must still be there. So the server may give more than before and never less.</p>
<div class="viz" data-viz="ndbreak"></div>
<p>Play all five changes in both directions. Most of them are harmless in one direction and harmful in the other. The one that surprises people is the last. A new word in a list, for example a new state <code>delayed</code> for orders, looks like an addition. For a client who reads it, it is a word that no branch of the code knows. Tell your clients from the beginning that lists of words can grow and that they need a default case.</p>
<h3>The way without a version</h3>
<p>Often you can avoid a new version by adding and waiting. Suppose that the price as a bare number was a mistake, and you need a currency. Do not change <code>price</code>. Add <code>priceInfo: { amount, currency }</code> beside it. Old clients read the old field, new ones the new field. When nobody reads the old field any more, remove it. This pattern is called <b>expand and contract</b>, and you will meet it again in the next chapter, where the lamps are your own servers and the socket is a table.</p>
<h3>Two versions beside each other</h3>
<p>Sometimes the change is too deep. Then the old and the new form live side by side under two names. Nest has a switch for it.</p>
[[versions]]
<p><code>enableVersioning</code> with the type <code>URI</code> puts the version into the address. Each controller says for which version it is. Both use the same <code>MenuService</code>, and this is the important part of the design. The version lives at the edge. The inside of the program exists once and has the newest form. The old controller translates back into the old words. If you copied the service as well, you would repair each mistake two times.</p>
<p>In the output, the two versions answer the same question in two forms. An address without a version gives 404, because no controller is responsible for it. The same is true for version 3. <code>/health</code> is marked as neutral and has no version, because the platform that calls it should not have to know one.</p>
<p>The old version also sends a header named <code>deprecation</code>. It is described in <a href="https://www.rfc-editor.org/rfc/rfc9745.html" target="_blank" rel="noopener">RFC 9745</a> from March 2025. The number after the @ is a date in seconds since 1970, here the first second of 2027. It says that from this day on the version should no longer be used. A second header, <code>Sunset</code>, can say when it will stop to answer. No person reads headers, but a client program can write a warning into its log.</p>
<h3>Path, header or nothing</h3>
<p>Nest can also read the version from a header or from the media type. The path is the most common way for a simple reason. You can see it in every log, you can type it into a browser, and every cache treats the two addresses as different things. With a header, the address stays the same for years, which some people find more beautiful, but a request that somebody copied from a log is missing its most important part. For an API with outside clients, take the path. For a service that only your own web page uses, take none and use expand and contract.</p>
<h3>How to see what you break</h3>
<p>People do not notice breaking changes, because the change looks small in the code. A program notices. Since your contract is now data, you can keep the document of the last release and compare it with the new one on every pull request. The second assignment does this in 25 lines. If it finds a break, the build is red, and the team has to decide, add a new field or open a new version.</p>
<h3>What it costs</h3>
<p>Each living version is code that must be tested, secured and explained. Two are work. Five are a museum. So write down the end when you open a new version, for example twelve months after the next one appears, and count the requests for each version and each client. When only one client is left, a phone call is faster than another year of waiting.</p>
<p>A wrong belief is that starting with <code>/v1</code> makes you ready for the future. It costs nothing and does no harm. What makes you ready is that you never remove or change what others read, and that a program watches over it.</p>
''', kw=['API versioning', 'enableVersioning', 'VersioningType.URI', 'VERSION_NEUTRAL', 'breaking change', 'backward compatibility', 'expand and contract', 'Deprecation header', 'Sunset header', 'RFC 9745', 'tolerant reader']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Take the notes project from the last two chapters. All steps are the same on Windows, macOS and Linux, except for the line that sets an environment variable. Plan about two hours.</p>
<div class="lab"><p><b>Lab: give the notes service a contract.</b></p>
<ol><li>Write <code>NewNote</code>, <code>NoteChange</code>, <code>NoteQuery</code> and <code>NoteOut</code> as zod schemas in one file. Register the <code>StandardSchemaValidationPipe</code> with <code>APP_PIPE</code>.</li>
<li>Remove your own pipe from the last lab. All its tests must still be green, only the texts of the messages change.</li>
<li>Send a PATCH with only a title. Compare all other fields of the note before and after.</li>
<li>Add a column <code>internal_remark</code> to your notes and put a text into it. Check that no route lets it out.</li>
<li>Write a schema for the settings. Start once without <code>DATABASE_URL</code>.</li>
<li>Set a variable for a single start. In macOS and Linux write <code>PORT=4000 node dist/main.js</code>. In PowerShell write <code>$env:PORT = "4000"</code> and then <code>node dist/main.js</code>.</li>
<li>Open <code>http://localhost:3000/docs</code> in your browser, and find one fact that the page does not tell. Add it with <code>.describe()</code>.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>In the first lesson a route had a type and no schema, and nobody complained. Build a pipe that does everything the standard one does and also refuses a body without a schema.
<details class="sol"><summary>Solution</summary>[[strictpipe]]<p>The class extends the pipe of Nest and looks at the description of the place before it calls the original. <code>where.schema</code> is the schema from the brackets. The answer is a 500, because the mistake is ours and not that of the caller. Now the very first test of the route is red, and the author finds the message at once. The small constructor is there for a reason. Without it, the container would read the constructor of the parent and look for an object with options. A stricter solution walks over all routes at the start and does not wait for a request. The chapter on login with NestJS shows how to do that for guards.</p></details></div>
<div><b class="lv">Hard</b>Write a program that compares an old and a new contract and says for each field if an old client survives. It must end with an error code when something breaks, so that a build can use it.
<details class="sol"><summary>Solution</summary>[[breaking]]<p>zod can write each schema as JSON Schema, which is plain data. The function <code>compare</code> goes over all field names of both sides. The direction decides. For what the client sends, a field that must be sent now is a break. For what it reads, a field that is gone or may be missing is a break. A changed type breaks both. Three changes were made here, two of them break something, and the exit code is 1. The program looks only at the first level. Nested objects and lists of words need the same comparison again inside, and there are finished tools for whole OpenAPI documents. It is still worth writing once, because after this you see breaks in a review before any tool does.</p></details></div>
</div>
''', qa=True, qa_why='The program from the second assignment belongs into every pipeline of a service with outside clients.',
        kw=['lab', 'strict pipe', 'contract test', 'breaking change detector', 'z.toJSONSchema', 'CI', 'assignments', 'solutions']),

    part('recap', '🧭', 'The chapter in one walk', '''
<p>The service starts. Before anything else, the settings are read from the environment and from <code>.env</code>, and one schema looks at all of them. If something is missing, the start ends with a list, and the old version goes on working. Then the doors open. A request comes, and the pipe finds the schema that is written next to the argument. It turns text from an address, it refuses unknown fields in a body, and it hands on a clean object. Your method works with data that it can trust. On the way out, another schema takes an empty sheet and copies the fields that may leave.</p>
<p>The same schemas give TypeScript its types and give your clients a document. And when the contract changes, a program compares the two documents and tells you who would be left in the dark.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>a wrong body gets through although there is a type</td><td><code>{ schema }</code> is missing in the brackets of <code>@Body</code></td></tr>
<tr><td>every number from an address is refused</td><td>the schema needs <code>z.coerce</code></td></tr>
<tr><td><code>false</code> in an address counts as true</td><td><code>z.coerce.boolean()</code>. Take <code>z.stringbool()</code></td></tr>
<tr><td>fields are empty after a PATCH</td><td>a default in the schema for changes</td></tr>
<tr><td>a secret column is in an answer</td><td>the row is returned without an output schema</td></tr>
<tr><td>500 with <code>Serialization failed</code> in the log</td><td>your own answer breaks its schema, often a number that is a text</td></tr>
<tr><td>a setting is 0 and nobody wrote a zero</td><td>an empty text in the environment</td></tr></table></div>
<p>The dishes still live in an array and are gone after each start. The next chapter gives them a real table, and with it come entities, migrations and the most famous performance mistake of all.</p>
''', kw=['recap', 'summary', 'troubleshooting validation', 'NestJS validation errors']),
]

INFO = {'title': 'One form, used everywhere', 'panels': [
    panel([['e', '📜'], ['t', '@Body({ schema: NewDish })', {'b': 1, 'size': 11}]], 'At the door', 'Clean it or refuse it.', 'The type alone checks nothing.'),
    panel([['e', '📤'], ['t', '@SerializeOptions({ schema })', {'b': 1, 'size': 11}]], 'On the way out', 'Name what may leave.', 'Everything else stays inside.'),
    panel([['e', '⚙️'], ['t', 'validationSchema: Env', {'b': 1, 'size': 11}]], 'Before the start', 'Settings are input too.', 'No default for secrets.'),
    panel([['e', '🗺️'], ['t', '/docs-json', {'b': 1, 'size': 11}]], 'The map', 'Drawn from the schemas.', 'Compare it on every change.')],
    'remember': 'Write each contract once as a schema. Let the types, the check, the filter for answers and the documentation come from it. Accept no less than yesterday and promise no less than yesterday.'}

REAL = [
    ['🔑', 'One field too many, March 2012', 'A user added his key to a project that was not his, because extra form fields were accepted. GitHub describes it in its <a href="https://github.blog/news-insights/the-library/public-key-security-vulnerability-and-mitigation/" target="_blank" rel="noopener">report</a> as a mass assignment vulnerability.'],
    ['🌐', 'A settings file that grew, November 2025', 'The <a href="https://blog.cloudflare.com/18-november-2025-outage/" target="_blank" rel="noopener">report of Cloudflare</a> tells how a file with more than 200 entries stopped programs that expected at most 200. Limits on input matter for your own files as well.'],
    ['📖', 'Two pipes, side by side', 'The page on <a href="https://docs.nestjs.com/techniques/validation" target="_blank" rel="noopener">validation</a> in the documentation of Nest explains both ways, classes with decorators and schemas, and how to use them in one app.'],
]

SAY = [
    say('top', 'Welcome', 'A contract says what comes in and what goes out. In this chapter you write it once, as a schema, and use it everywhere.',
        'Contract बताता है कि क्या अंदर आता है और क्या बाहर जाता है। इस chapter में आप इसे एक बार schema के रूप में लिखते हैं और हर जगह इस्तेमाल करते हैं।',
        'Contract ಏನು ಒಳಗೆ ಬರುತ್ತದೆ, ಏನು ಹೊರಗೆ ಹೋಗುತ್ತದೆ ಎಂದು ಹೇಳುತ್ತದೆ. ಅದನ್ನು ಒಮ್ಮೆ schema ಆಗಿ ಬರೆದು ಎಲ್ಲೆಡೆ ಬಳಸುತ್ತೀರಿ.',
        'Contract କହେ କଣ ଭିତରକୁ ଆସେ ଓ କଣ ବାହାରକୁ ଯାଏ। ଏହାକୁ ଥରେ schema ଭାବେ ଲେଖି ସବୁଠି ବ୍ୟବହାର କରନ୍ତି।',
        'يحدد العقد ما يدخل وما يخرج. في هذا الفصل تكتبه مرة واحدة كمخطط وتستخدمه في كل مكان.',
        'Ein Vertrag sagt, was hereinkommt und was hinausgeht. In diesem Kapitel schreibst du ihn einmal als Schema und nutzt ihn überall.'),
    say('setup', 'Setup', 'Install zod, the config package and the swagger package. One command does it on every system.',
        'zod, config package और swagger package install करें। एक ही command हर system पर काम करता है।',
        'zod, config package ಮತ್ತು swagger package install ಮಾಡಿ. ಒಂದೇ command ಎಲ್ಲ system ಗಳಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ.',
        'zod, config package ଓ swagger package install କରନ୍ତୁ। ଗୋଟିଏ command ସବୁ system ରେ କାମ କରେ।',
        'ثبّت zod وحزمة الإعدادات وحزمة swagger. أمر واحد يكفي على كل نظام.',
        'Installiere zod, das Paket für Einstellungen und das Swagger Paket. Ein Befehl reicht auf jedem System.'),
    say('contract', 'Contract', 'Put the schema next to the argument. A type without a schema checks nothing.',
        'Schema को argument के पास रखें। Schema के बिना type कुछ भी जाँच नहीं करता।',
        'Schema ಅನ್ನು argument ಪಕ್ಕ ಇಡಿ. Schema ಇಲ್ಲದ type ಏನನ್ನೂ ಪರೀಕ್ಷಿಸುವುದಿಲ್ಲ.',
        'Schema କୁ argument ପାଖରେ ରଖନ୍ତୁ। Schema ବିନା type କିଛି ଯାଞ୍ଚ କରେ ନାହିଁ।',
        'ضع المخطط بجانب الوسيط. النوع بدون مخطط لا يفحص شيئاً.',
        'Setze das Schema neben das Argument. Ein Typ ohne Schema prüft nichts.'),
    say('inputs', 'Inputs', 'An address holds only text, so turn it with care. In a change, a default value can delete data.',
        'Address में केवल text होता है, इसलिए ध्यान से बदलें। Change में default value data मिटा सकती है।',
        'Address ನಲ್ಲಿ text ಮಾತ್ರ ಇರುತ್ತದೆ, ಎಚ್ಚರಿಕೆಯಿಂದ ಬದಲಿಸಿ. ಬದಲಾವಣೆಯಲ್ಲಿ default value data ಅಳಿಸಬಹುದು.',
        'Address ରେ କେବଳ text ଥାଏ, ସାବଧାନରେ ବଦଳାନ୍ତୁ। Change ରେ default value data ଲିଭାଇପାରେ।',
        'العنوان نص فقط، فحوّله بعناية. وفي التعديل قد تمحو القيمة الافتراضية البيانات.',
        'Eine Adresse enthält nur Text, also wandle ihn sorgfältig um. Bei einer Änderung kann ein Standardwert Daten löschen.'),
    say('outputs', 'Outputs', 'Take an empty sheet and write down what may leave. Do not black out lines in the file.',
        'खाली पन्ना लें और लिखें कि क्या बाहर जा सकता है। File की lines को काला न करें।',
        'ಖಾಲಿ ಹಾಳೆ ತೆಗೆದು ಏನು ಹೊರಗೆ ಹೋಗಬಹುದು ಎಂದು ಬರೆಯಿರಿ. File ನ ಸಾಲುಗಳನ್ನು ಮುಚ್ಚಬೇಡಿ.',
        'ଖାଲି କାଗଜ ନେଇ କଣ ବାହାରକୁ ଯାଇପାରେ ଲେଖନ୍ତୁ। File ର ଧାଡ଼ି କଳା କରନ୍ତୁ ନାହିଁ।',
        'خذ ورقة فارغة واكتب ما يجوز أن يخرج. لا تطمس الأسطر في الملف.',
        'Nimm ein leeres Blatt und schreibe auf, was hinaus darf. Schwärze nicht die Akte.'),
    say('config', 'Settings', 'Settings are input from outside. Check them all before the server listens, and never give a secret a default.',
        'Settings बाहर से आया input हैं। Server शुरू होने से पहले सब जाँचें, और secret को कभी default न दें।',
        'Settings ಹೊರಗಿನ input. Server ಆರಂಭವಾಗುವ ಮೊದಲು ಎಲ್ಲವನ್ನೂ ಪರೀಕ್ಷಿಸಿ, secret ಗೆ default ಕೊಡಬೇಡಿ.',
        'Settings ବାହାର ର input। Server ଆରମ୍ଭ ପୂର୍ବରୁ ସବୁ ଯାଞ୍ଚ କରନ୍ତୁ, secret କୁ default ଦିଅନ୍ତୁ ନାହିଁ।',
        'الإعدادات مدخلات من الخارج. افحصها كلها قبل أن يبدأ الخادم، ولا تعط السر قيمة افتراضية أبداً.',
        'Einstellungen sind Eingaben von außen. Prüfe alle, bevor der Server lauscht, und gib einem Geheimnis nie einen Standardwert.'),
    say('openapi', 'OpenAPI', 'The document comes from the same schemas as the checks, so the map and the building stay the same.',
        'Document उन्हीं schemas से बनता है जिनसे जाँच होती है, इसलिए map और इमारत एक जैसे रहते हैं।',
        'Document ಅದೇ schemas ನಿಂದ ಬರುತ್ತದೆ, ಆದ್ದರಿಂದ map ಮತ್ತು ಕಟ್ಟಡ ಒಂದೇ ಆಗಿರುತ್ತವೆ.',
        'Document ସମାନ schema ରୁ ଆସେ, ତେଣୁ map ଓ କୋଠା ସମାନ ରହେ।',
        'تأتي الوثيقة من المخططات نفسها التي تفحص، فتبقى الخريطة مطابقة للمبنى.',
        'Das Dokument kommt aus denselben Schemas wie die Prüfung, also bleiben Karte und Gebäude gleich.'),
    say('versions', 'Versions', 'Ask for less, give more, and never the other way round. Otherwise keep the old socket beside the new one.',
        'कम माँगें, ज़्यादा दें, उल्टा कभी नहीं। नहीं तो नए socket के पास पुराना भी रखें।',
        'ಕಡಿಮೆ ಕೇಳಿ, ಹೆಚ್ಚು ಕೊಡಿ, ವಿರುದ್ಧವಾಗಿ ಬೇಡ. ಇಲ್ಲದಿದ್ದರೆ ಹಳೆಯ socket ಅನ್ನು ಹೊಸದರ ಪಕ್ಕ ಇಡಿ.',
        'କମ୍ ମାଗନ୍ତୁ, ଅଧିକ ଦିଅନ୍ତୁ, ଓଲଟା କେବେ ନୁହେଁ। ନଚେତ୍ ନୂଆ socket ପାଖରେ ପୁରୁଣା ରଖନ୍ତୁ।',
        'اطلب أقل وأعط أكثر، وليس العكس أبداً. وإلا فأبق المقبس القديم بجانب الجديد.',
        'Verlange weniger, gib mehr und nie umgekehrt. Sonst lass die alte Steckdose neben der neuen.'),
    say('lab', 'Lab', 'Give your notes service a contract, then write a pipe and a small program that guard it.',
        'अपनी notes service को contract दें, फिर उसकी रक्षा के लिए एक pipe और छोटा program लिखें।',
        'ನಿಮ್ಮ notes service ಗೆ contract ಕೊಡಿ, ನಂತರ ಅದನ್ನು ಕಾಯುವ pipe ಮತ್ತು ಸಣ್ಣ program ಬರೆಯಿರಿ.',
        'ନିଜ notes service କୁ contract ଦିଅନ୍ତୁ, ପରେ ତାକୁ ରକ୍ଷା କରିବା ପାଇଁ pipe ଓ ଛୋଟ program ଲେଖନ୍ତୁ।',
        'أعط خدمة الملاحظات عقداً، ثم اكتب أنبوباً وبرنامجاً صغيراً يحرسانه.',
        'Gib deinem Notizdienst einen Vertrag und schreibe dann eine Pipe und ein kleines Programm, die ihn bewachen.'),
    say('recap', 'Recap', 'Settings first, clean input next, a filter for answers, and a map for everybody else.',
        'पहले settings, फिर साफ़ input, जवाबों के लिए filter, और बाकी सबके लिए map।',
        'ಮೊದಲು settings, ನಂತರ ಶುದ್ಧ input, ಉತ್ತರಗಳಿಗೆ filter, ಉಳಿದವರಿಗೆ map.',
        'ପ୍ରଥମେ settings, ପରେ ସଫା input, ଉତ୍ତର ପାଇଁ filter, ଅନ୍ୟମାନଙ୍କ ପାଇଁ map।',
        'الإعدادات أولاً، ثم مدخلات نظيفة، ثم مرشح للإجابات، وخريطة للجميع.',
        'Zuerst die Einstellungen, dann saubere Eingaben, ein Filter für Antworten und eine Karte für alle anderen.'),
    say('practice', 'Practice', 'Write a small check, a merge and a comparison of contracts yourself.',
        'एक छोटी जाँच, एक merge और contracts की तुलना खुद लिखें।',
        'ಸಣ್ಣ ಪರೀಕ್ಷೆ, merge ಮತ್ತು contracts ಹೋಲಿಕೆಯನ್ನು ನೀವೇ ಬರೆಯಿರಿ.',
        'ଛୋଟ ଯାଞ୍ଚ, merge ଓ contract ତୁଳନା ନିଜେ ଲେଖନ୍ତୁ।',
        'اكتب بنفسك فحصاً صغيراً ودمجاً ومقارنة بين العقود.',
        'Schreibe eine kleine Prüfung, ein Zusammenführen und einen Vergleich von Verträgen selbst.'),
]

QUIZ = spread([
    quiz('e', 'What does <code>add(@Body() dish: NewDish)</code> check when NewDish is only a type?', ['Nothing', 'That all fields are there', 'That the types are right', 'Only unknown fields'], 0, 'What is left of a type at run time?', 'Types are gone when the program runs. Only a schema in the brackets gives the pipe something to check. The other answers describe what a schema would do.'),
    quiz('e', 'Which kind of input may be turned from text into numbers?', ['Values from an address', 'Values from a JSON body', 'Both', 'None'], 0, 'The telegram.', 'An address holds only text, so there is no other way. In a JSON body the caller could have sent a number, and a text shows a mistake that you want to hear about.'),
    quiz('e', 'When should a missing setting be noticed?', ['At the start, before the server listens', 'At the first request that needs it', 'When somebody reads the log', 'Never, the default is enough'], 0, 'The list of the crew.', 'A start that fails keeps the old version in place. Waiting for the first request means that a customer finds the mistake.'),
    quiz('m', 'A client sends <code>?veg=false</code> and the rule is <code>z.coerce.boolean()</code>. What does the method get?', ['true', 'false', 'undefined', 'A 400 is sent'], 0, 'Is the text empty?', 'Boolean("false") is true, because every text that is not empty counts as true. z.stringbool() reads the word. No error appears, and that makes this mistake so stubborn.'),
    quiz('m', '<code>NewDish.partial()</code> is used for PATCH, and <code>tags</code> has a default of an empty list. A client sends only a price. What happens to the tags?', ['They are replaced by an empty list', 'They stay as they are', 'The request is refused', 'They become null'], 0, 'What does a default do with a missing field?', 'partial allows the field to be missing, and then the default fills it in. The merge overwrites the stored tags. The second answer is what everybody expects, so test it.'),
    quiz('m', 'Why does an output schema use <code>z.object</code> and not <code>z.strictObject</code>?', ['Unknown fields should be dropped, not turned into an error', 'It is faster', 'strictObject cannot check numbers', 'Nest allows only z.object'], 0, 'What should happen when the table gets a new column?', 'Dropping is the purpose. A strict schema would answer with 500 for every row as soon as a column is added.'),
    quiz('m', 'The environment has <code>PORT=4000</code> and the file .env has <code>PORT=3000</code>. Which one is used?', ['4000', '3000', 'The start fails', 'The one that was changed last'], 0, 'Who should be able to overrule whom?', 'The environment wins, so a platform can overrule a forgotten file. You could turn this around with the option override, but there is rarely a good reason.'),
    quiz('m', 'What does <code>@ApiSecurity("staff")</code> do for a route?', ['It writes a remark into the OpenAPI document', 'It checks the key', 'It hides the route', 'It encrypts the answer'], 0, 'A map is not a lock.', 'The check is done by a guard. If the guard is missing, the document shows a lock on an open door.'),
    quiz('h', 'An output schema finds that <code>price</code> is a text. Which status does the client get, and why?', ['500, because the server broke its own promise', '400, because the data is invalid', '200 with the text', '422, because of the schema'], 0, 'Whose mistake is it?', 'The caller did everything right. A 4xx would send them looking for a mistake on their side. The details go into the log.'),
    quiz('h', 'Which change is safe for old clients that are not updated?', ['The answer gets one more field', 'The body needs one more field', 'A field in the answer changes from number to text', 'A state that clients read gets one more possible word'], 0, 'Take the place of the old client.', 'A new field in an answer is ignored. A new required field makes old requests fail. A new word in a list looks harmless, but an old reader has no branch for it.'),
    quiz('h', '<code>OPEN_HOUR=</code> is set to an empty text, and the rule is <code>z.coerce.number().min(0).max(23).default(8)</code>. What is the value?', ['0', '8', 'undefined', 'The start fails'], 0, 'What is Number of an empty text?', 'The name exists, so the default is not used. Number("") is 0, and 0 passes the rules. Refuse an empty text before you turn it into a number.'),
    quiz('x', 'A schema for changes has <code>.refine(c => Object.keys(c).length > 0)</code>. What does the OpenAPI document say about this rule?', ['Nothing, it cannot be expressed there', 'minProperties: 1', 'required: true', 'The JavaScript code of the rule'], 0, 'Can a program read your function?', 'A refine is code, and JSON Schema describes only data. A person could write minProperties by hand, but the generator cannot know what the function means. Describe such rules in words.'),
    quiz('x', 'Two versions of an API live side by side. Where should the difference between them be?', ['In the controllers, while both use one service', 'In two copies of the whole service', 'In the database', 'In the clients'], 0, 'How often do you want to repair a mistake?', 'The version belongs to the edge. The inside has one form, and the old controller translates. Copies of the service drift apart within weeks.'),
])

CALC = [
    calc('e', 'A service has 30 routes with 4 fields each. Every field is described by hand in the type, in the check and in the documentation. How many lines have to agree?', '360', 'First the fields, then the places.', ['<span class="eq">30 × 4 = 120</span>', '<span class="eq">120 × 3 = 360</span>']),
    calc('e', 'A body has a name with 1 letter, a price of 0 and an unknown field. The rules are 2 to 40 letters, a price from 1, and a strict object. How many messages are in the answer?', '3', 'The schema does not stop at the first problem.', ['Name too short, price too small and one unknown key make 3.']),
    calc('m', 'An amount rule is <code>int().min(1).max(20)</code>. You test each border with the value on it and the value just outside, and you add one decimal number and one text. How many test values are these?', '6', 'Two borders with two values each.', ['<span class="eq">2 × 2 = 4</span>', '<span class="eq">4 + 2 = 6</span>']),
    calc('m', 'A service has 9 settings. 5 of them have a default. You test a start with one required setting missing, once for each. How many such tests do you need?', '4', 'Which ones may be missing?', ['<span class="eq">9 − 5 = 4</span>']),
    calc('h', 'Version 1 gets 2,000 requests a day, and 3 percent fewer each day than the day before. How many requests does it get on the day after the first one?', '1940', 'Take away 3 percent once.', ['<span class="eq">2000 × 0.97 = 1940</span>']),
    calc('h', 'The header <code>deprecation: @1798761600</code> names the first second of 2027. One day has 86,400 seconds. Which number stands for the first second of 2 January 2027?', '1798848000', 'Add one day.', ['<span class="eq">1798761600 + 86400 = 1798848000</span>']),
]

EX = [
    ex('yesno', 'e', 'Read a yes or a no', '<p>Write <code>yesNo(text)</code>. The words <code>true</code>, <code>yes</code>, <code>1</code> and <code>on</code> give <code>true</code>. The words <code>false</code>, <code>no</code>, <code>0</code> and <code>off</code> give <code>false</code>. Capital letters do not matter. Everything else gives <code>null</code>.</p>',
       'function yesNo(text) {\n  \n}\n',
       [('yesNo("false")', False), ('yesNo("YES")', True), ('yesNo("0")', False), ('yesNo("maybe")', None), ('yesNo("")', None)],
       'function yesNo(text) {\n  const word = text.toLowerCase();\n  if (["true", "yes", "1", "on"].includes(word)) return true;\n  if (["false", "no", "0", "off"].includes(word)) return false;\n  return null;\n}',
       hint='Two lists of words, and null at the end.', why='Compare it with Boolean(text), which gets four of these five wrong or right only by luck.'),
    ex('sheet', 'm', 'The empty sheet', '<p>Write <code>onlyThese(row, allowed)</code>. It returns a new object with the allowed fields that exist in the row, in the order of <code>allowed</code>. If <code>row</code> is an array, do it for each entry.</p>',
       'function onlyThese(row, allowed) {\n  \n}\n',
       [('onlyThese({ id: 1, name: "Idli", cost: 9 }, ["id", "name"])', {'id': 1, 'name': 'Idli'}), ('onlyThese([{ id: 1, cost: 9 }, { id: 2, cost: 8 }], ["id"])', [{'id': 1}, {'id': 2}]), ('onlyThese({ id: 1 }, ["id", "name"])', {'id': 1}), ('onlyThese([], ["id"])', [])],
       'function onlyThese(row, allowed) {\n  if (Array.isArray(row)) return row.map(r => onlyThese(r, allowed));\n  return Object.fromEntries(allowed.filter(k => k in row).map(k => [k, row[k]]));\n}',
       hint='<code>Object.fromEntries</code> builds an object from pairs.', why='It names what may leave. A new secret column changes nothing.'),
    ex('settings', 'h', 'Read the settings', '<p>Write <code>readSettings(rules, env, file)</code>. <code>rules</code> maps each name to <code>{ number, fallback }</code>, where both can be missing. The environment wins over the file. A missing name takes the fallback, and without one it is a problem. An empty text is always a problem. With <code>number: true</code> the text must be a number. Return <code>{ ok: values }</code> or <code>{ problems: [names] }</code>, in the order of the rules.</p>',
       'function readSettings(rules, env, file) {\n  \n}\n',
       [('readSettings({ PORT: { number: true, fallback: 3000 } }, {}, {})', {'ok': {'PORT': 3000}}),
        ('readSettings({ PORT: { number: true } }, { PORT: "4000" }, { PORT: "5000" })', {'ok': {'PORT': 4000}}),
        ('readSettings({ HOUR: { number: true, fallback: 8 }, KEY: {} }, { HOUR: "" }, {})', {'problems': ['HOUR', 'KEY']}),
        ('readSettings({ HOUR: { number: true }, NAME: {} }, { NAME: "Asha" }, { HOUR: "nine" })', {'problems': ['HOUR']})],
       'function readSettings(rules, env, file) {\n  const ok = {}, problems = [];\n  for (const [name, rule] of Object.entries(rules)) {\n    const text = env[name] ?? file[name];\n    if (text === undefined && rule.fallback !== undefined) ok[name] = rule.fallback;\n    else if (text === undefined || text === "" || (rule.number && Number.isNaN(Number(text)))) problems.push(name);\n    else ok[name] = rule.number ? Number(text) : text;\n  }\n  return problems.length ? { problems } : { ok };\n}',
       hint='<code>??</code> takes the second value only when the first is missing. An empty text is not missing.', why='You have written the heart of a config package, and it is safer with empty texts than many.'),
    ex('breaks', 'x', 'Does it break', '<p>Write <code>breaks(before, after, direction)</code>. Both contracts map a field name to <code>{ type, required }</code>. <code>direction</code> is <code>"in"</code> for what clients send and <code>"out"</code> for what they read. Return the sorted names of the fields that break an old client. A changed type breaks always. For <code>in</code>, a field that must be sent now breaks. For <code>out</code>, a field that is gone breaks, and so does one that was always there and may now be missing.</p>',
       'function breaks(before, after, direction) {\n  \n}\n',
       [('breaks({ a: { type: "number", required: true } }, { a: { type: "string", required: true } }, "out")', ['a']),
        ('breaks({}, { a: { type: "string", required: true } }, "in")', ['a']),
        ('breaks({}, { a: { type: "string", required: true } }, "out")', []),
        ('breaks({ a: { type: "string", required: true } }, {}, "in")', []),
        ('breaks({ b: { type: "string", required: true }, a: { type: "string", required: true } }, { a: { type: "string", required: false } }, "out")', ['a', 'b'])],
       'function breaks(before, after, direction) {\n  const names = new Set([...Object.keys(before), ...Object.keys(after)]), bad = [];\n  for (const name of names) {\n    const old = before[name], now = after[name];\n    if (old && now && old.type !== now.type) bad.push(name);\n    else if (direction === "in" ? now?.required && !old?.required : old && (!now || (old.required && !now.required))) bad.push(name);\n  }\n  return bad.sort();\n}',
       hint='Write one condition for each direction, and think each time about what the old client does.', why='A client that sends is hurt by more demands. A client that reads is hurt by fewer promises.'),
]

T = {
    'slug': 'nest-validate-config', 'title': 'Contracts and settings in NestJS: schemas with zod, checked configuration, OpenAPI and versions', 'short': 'NestJS contracts and config', 'emoji': '📜',
    'module': MODULE, 'minutes': 65, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz2.js'], 'added': '2026-12-25',
    'lead': 'A service has borders. Requests come in, answers go out, and settings arrive before the first request. At each border you can hope, or you can check. This chapter writes each contract once as a schema. NestJS 12 uses it to clean what comes in and to filter what goes out, to refuse a bad start, and to draw a map for your clients. On the way you will see a PATCH that deletes data in silence, a no that is understood as yes, and a kitchen that opens at midnight.',
    'desc': 'Validation and configuration in NestJS 12: StandardSchemaValidationPipe with zod, @Body and @Query with a schema, coercion and z.stringbool, PATCH schemas without defaults, response filtering with StandardSchemaSerializerInterceptor, @nestjs/config with a validation schema and fail fast start, secrets, OpenAPI documents with @nestjs/swagger from zod schemas, URI versioning, breaking changes and the Deprecation header.',
    'summary': 'One zod schema for body, type and documentation, the route with a type and no check, text from addresses, a default that deletes tags during a PATCH, a filter for answers, settings that stop a bad start with all mistakes at once, an OpenAPI document from the running code, two API versions side by side and a detector for breaking changes.',
    'keywords': ['NestJS', 'zod', 'Standard Schema', 'validation', 'StandardSchemaValidationPipe', '@nestjs/config', 'environment variables', 'OpenAPI', 'Swagger', 'API versioning', 'DTO', 'breaking change', 'serialization', 'PATCH'],
    'qa_intro': 'Schemas are a gift for testers. Each one tells you the borders, and the OpenAPI document lists all of them for the whole service. The parts on inputs, outputs and settings name the mistakes that no error message will show you.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
