# Chapter: a database in NestJS 12. TypeORM 1.1.4 and Drizzle 0.45.4 against a real Postgres 16, migrations, N+1,
# transactions, versions and locks, paging. Widgets: assets/nodeviz2.js (ndsave, ndnplus, ndtxrepo, ndseek).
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
app.enableShutdownHooks();
await app.listen(Number(process.env.PORT ?? 3000));
'''
DISH=r'''
import { Column, Entity, PrimaryGeneratedColumn } from "typeorm";

@Entity("dishes")
export class Dish {
  @PrimaryGeneratedColumn("identity", { generatedIdentity: "ALWAYS" }) id!: number;
  @Column({ type: "text", unique: true }) name!: string;
  @Column({ type: "integer" }) price!: number;                          // whole rupees
  @Column({ type: "text", array: true, default: () => "'{}'" }) tags!: string[];
}
'''
MSVC=r'''
import { ConflictException, Injectable, NotFoundException } from "@nestjs/common";
import { InjectRepository } from "@nestjs/typeorm";
import { LessThanOrEqual, QueryFailedError, Repository } from "typeorm";
import { Dish } from "./dish.entity.js";

@Injectable()
export class MenuService {
  constructor(@InjectRepository(Dish) private readonly dishes: Repository<Dish>) {}

  cheap(max: number) { return this.dishes.find({ where: { price: LessThanOrEqual(max) }, order: { price: "ASC" }, take: 20 }); }

  async one(id: number) {
    const dish = await this.dishes.findOneBy({ id });
    if (!dish) throw new NotFoundException(`Dish ${id} is not on the menu`);
    return dish;
  }
  async add(input: Pick<Dish, "name" | "price">) {
    try { return await this.dishes.save(this.dishes.create(input)); }
    catch (e) {
      if (e instanceof QueryFailedError && e.driverError.code === "23505") throw new ConflictException(`${input.name} is on the menu already`);
      throw e;
    }
  }
  async raise(id: number, price: number) {
    const dish = await this.one(id);
    dish.price = price;
    return this.dishes.save(dish);
  }
}
'''
MCTL=r'''
import { Body, Controller, Get, Param, Patch, Post, Query } from "@nestjs/common";
import { z } from "zod";
import { MenuService } from "./menu.service.js";

const NewDish = z.strictObject({ name: z.string().trim().min(2).max(40), price: z.int().min(1).max(10_000) });
const Price = NewDish.pick({ price: true });
const Id = z.coerce.number().int().positive().max(2_147_483_647);     // the largest id that an integer column can hold

@Controller("menu")
export class MenuController {
  constructor(private readonly menu: MenuService) {}
  @Get() cheap(@Query("max", { schema: z.coerce.number().int().default(10_000) }) max: number) { return this.menu.cheap(max); }
  @Get(":id") one(@Param("id", { schema: Id }) id: number) { return this.menu.one(id); }
  @Post() add(@Body({ schema: NewDish }) dish: z.output<typeof NewDish>) { return this.menu.add(dish); }
  @Patch(":id") raise(@Param("id", { schema: Id }) id: number, @Body({ schema: Price }) { price }: { price: number }) { return this.menu.raise(id, price); }
}
'''
APPM=r'''
import { Module, StandardSchemaValidationPipe } from "@nestjs/common";
import { APP_PIPE } from "@nestjs/core";
import { TypeOrmModule } from "@nestjs/typeorm";
import { Dish } from "./dish.entity.js";
import { MenuController } from "./menu.controller.js";
import { MenuService } from "./menu.service.js";

@Module({
  imports: [
    TypeOrmModule.forRootAsync({ useFactory: () => ({
      type: "postgres", url: process.env.DATABASE_URL, entities: [Dish],
      synchronize: true,                                                 // only for this first look, see the next lesson
      logging: ["query"], poolSize: 5,
    }) }),
    TypeOrmModule.forFeature([Dish]),                                    // makes the Repository<Dish> for this module
  ],
  controllers: [MenuController],
  providers: [MenuService, { provide: APP_PIPE, useClass: StandardSchemaValidationPipe }],
})
export class AppModule {}
'''
CODES['first']=nest({'src/dish.entity.ts':DISH,'src/menu.service.ts':MSVC,'src/menu.controller.ts':MCTL,'src/app.module.ts':APPM,'src/main.ts':MAIN,'http.mjs':CALL,'client.mjs':r'''
import { call } from "./http.mjs";
await call("POST", "/menu", { body: { name: "Masala dosa", price: 120 } });
await call("POST", "/menu", { body: { name: "Idli", price: 60 } });
await call("POST", "/menu", { body: { name: "Idli", price: 70 } });
await call("GET", "/menu?max=100");
await call("PATCH", "/menu/2", { body: { price: 65 } });
await call("PATCH", "/menu/2", { body: { price: 65 } });
await call("GET", "/menu/9");
'''},'The menu in a real table',db=True,client='node client.mjs',log=True,log_drop=r'^LOG|version\(\)|current_|table_schema|typeorm_metadata',log_replace=[(r'CREATE TABLE "dishes"','CREATE TABLE "dishes"')])
CODES['sync']=nest({'src/main.ts':r'''
import "reflect-metadata";
import { Column, DataSource, Entity, PrimaryGeneratedColumn } from "typeorm";

@Entity("dishes") class Before {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Column("text") name!: string;
  @Column("text", { nullable: true }) price!: string | null;        // a text, that was a mistake
  @Column("text", { nullable: true }) note!: string | null;
}
@Entity("dishes") class After {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Column("text") name!: string;
  @Column("integer", { nullable: true }) price!: number | null;     // now a number
  @Column("text", { nullable: true }) remark!: string | null;       // a better word for note
  @Column("integer", { nullable: true }) spice!: number | null;     // and something new
}
const open = (entity: Function, logging: ("schema")[] = []) =>
  new DataSource({ type: "postgres", url: process.env.DATABASE_URL, entities: [entity], synchronize: true, logging }).initialize();

const v1 = await open(Before);
await v1.manager.save(Before, [{ name: "Masala dosa", price: "120", note: "contains mustard" }, { name: "Idli", price: "60", note: "no nuts" }]);
console.log("before:"); console.table(await v1.query("select * from dishes order by id"));
await v1.destroy();

const v2 = await open(After, ["schema"]);                         // the new version of the app starts
console.log("after:"); console.table(await v2.query("select * from dishes order by id"));
await v2.destroy();
'''},'Three small changes, with synchronize: true',db=True)

DS=r'''
import "reflect-metadata";
import { DataSource } from "typeorm";
import { Dish } from "./dish.entity.js";

export default new DataSource({                                   // for the command line and for the app
  type: "postgres", url: process.env.DATABASE_URL,
  entities: [Dish], migrations: ["dist/migrations/*.js"],
  synchronize: false, migrationsTransactionMode: "each",
});
'''
MIG1=r'''
import type { MigrationInterface, QueryRunner } from "typeorm";

export class CreateDishes1766620800000 implements MigrationInterface {
  async up(db: QueryRunner) {
    await db.query(`create table dishes (
      id integer generated always as identity primary key,
      name text not null unique,
      price integer not null check (price > 0),
      tags text[] not null default '{}'
    )`);
  }
  async down(db: QueryRunner) { await db.query("drop table dishes"); }
}
'''
DISHN=DISH.replace("  @Column({ type: \"text\", array","  @Column({ type: \"text\", nullable: true }) note!: string | null;         // new, not yet in the table\n  @Column({ type: \"text\", array")
KEEPM=dict(db=True,replace=[(r'\d{13}-AddNote','1766700000000-AddNote'),(r'AddNote\d{13}','AddNote1766700000000')],
  drop=r'^(query: |\d+ migrations|\w+ is the last executed|Now reverting|      (id|name|price|tags) |    \)$)')
CODES['mig']=nest({'src/data-source.ts':DS,'src/dish.entity.ts':DISHN,'src/migrations/1766620800000-CreateDishes.ts':MIG1},'From the entity to a migration file',**KEEPM)
CODES['mig'].update(pre='tsc -p . && typeorm migration:run -d dist/data-source.js && typeorm migration:generate -d dist/data-source.js src/migrations/AddNote --esm && echo && sed -n "3,50p" src/migrations/*-AddNote.*',
  shown_cmd='$ npx tsc -p .\n$ npx typeorm migration:run -d dist/data-source.js\n$ npx typeorm migration:generate -d dist/data-source.js src/migrations/AddNote --esm\n$ cat src/migrations/*-AddNote.ts')
DISHC=DISHN.replace('import { Column,','import { Check, Column,').replace('@Entity("dishes")','@Entity("dishes")\n@Check("dishes_price_check", "price > 0")')
CODES['mig2']=nest({'src/data-source.ts':DS,'src/dish.entity.ts':DISHC,'src/migrations/1766620800000-CreateDishes.ts':MIG1},'The same, after the entity has learned the rule',show=['src/dish.entity.ts'],**KEEPM)
CODES['mig2'].update(pre=CODES['mig']['pre']+' && tsc -p . && echo && typeorm migration:run -d dist/data-source.js && typeorm migration:show -d dist/data-source.js && typeorm migration:revert -d dist/data-source.js',
  shown_cmd=CODES['mig']['shown_cmd']+'\n$ npx tsc -p . && npx typeorm migration:run -d dist/data-source.js\n$ npx typeorm migration:show -d dist/data-source.js\n$ npx typeorm migration:revert -d dist/data-source.js')
OENT=r'''
import { Column, Entity, Index, JoinColumn, ManyToOne, OneToMany, PrimaryGeneratedColumn, type Relation } from "typeorm";

@Entity("dishes") export class Dish {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Column({ type: "text" }) name!: string;
  @Column({ type: "integer" }) price!: number;
}
@Entity("orders") export class Order {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Column({ type: "text" }) guest!: string;
  @OneToMany(() => Item, item => item.order, { cascade: ["insert"] }) items!: Relation<Item[]>;
}
@Entity("items") export class Item {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Index() @ManyToOne(() => Order, order => order.items, { nullable: false }) @JoinColumn({ name: "order_id" }) order!: Relation<Order>;
  @ManyToOne(() => Dish, { nullable: false }) @JoinColumn({ name: "dish_id" }) dish!: Relation<Dish>;
  @Column({ type: "integer" }) count!: number;
}
'''
CODES['nplus']=nest({'src/orders.entity.ts':OENT,'src/main.ts':r'''
import "reflect-metadata";
import { DataSource, SimpleConsoleLogger } from "typeorm";
import { Dish, Item, Order } from "./orders.entity.js";

let queries = 0;
class Counter extends SimpleConsoleLogger { override logQuery() { queries++; } }
const db = await new DataSource({ type: "postgres", url: process.env.DATABASE_URL, entities: [Dish, Item, Order], synchronize: true, logging: ["query"], logger: new Counter() }).initialize();
const orders = db.getRepository(Order), items = db.getRepository(Item);

const dishes = await db.getRepository(Dish).save([{ name: "Masala dosa", price: 120 }, { name: "Idli", price: 60 }, { name: "Vada", price: 80 }]);
await orders.save(Array.from({ length: 50 }, (_, i) => ({ guest: `guest ${i + 1}`, items: dishes.map((dish, k) => ({ dish, count: k + 1 })) })));

async function measure(name: string, load: () => Promise<Order[]>) {
  queries = 0;
  const list = await load();
  const total = list.flatMap(o => o.items).reduce((sum, i) => sum + i.count * i.dish.price, 0);
  console.log(name.padEnd(28), String(queries).padStart(3), "queries,", list.length, "orders,", total, "rupees");
}
const relations = { items: { dish: true } };

await measure("a loop with await", async () => {
  const list = await orders.find();
  for (const order of list) order.items = await items.find({ where: { order: { id: order.id } }, relations: { dish: true } });
  return list;
});
await measure("relations, one large join", () => orders.find({ relations }));
await measure("relations, separate queries", () => orders.find({ relations, relationLoadStrategy: "query" }));

queries = 0;
const sums = await db.query(`select o.id, sum(i.count * d.price)::int as total
  from orders o join items i on i.order_id = o.id join dishes d on d.id = i.dish_id group by o.id order by o.id`);
console.log("SQL that adds up itself".padEnd(28), String(queries).padStart(3), "query, ", sums.length, "rows,  ", sums.reduce((s: number, r: { total: number }) => s + r.total, 0), "rupees");
await db.destroy();
'''},'Fifty orders, loaded in four ways',db=True)

CODES['tx']=nest({'src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Injectable, Module } from "@nestjs/common";
import { InjectRepository, TypeOrmModule } from "@nestjs/typeorm";
import { Check, Column, DataSource, Entity, PrimaryColumn, PrimaryGeneratedColumn, Repository } from "typeorm";

@Entity("stock") @Check("portions >= 0") class Stock { @PrimaryColumn("text") dish!: string; @Column("integer") portions!: number; }
@Entity("orders") class Order { @PrimaryGeneratedColumn("identity") id!: number; @Column("text") dish!: string; @Column("integer") count!: number; }

@Injectable()
class OrdersService {
  constructor(private readonly db: DataSource, @InjectRepository(Order) private readonly orders: Repository<Order>) {}

  loose(dish: string, count: number) {
    return this.db.transaction(async tx => {
      await this.orders.save({ dish, count });                      // looks right, but this repository has its own connection
      await tx.getRepository(Stock).decrement({ dish }, "portions", count);
    });
  }
  tight(dish: string, count: number) {
    return this.db.transaction(async tx => {
      await tx.getRepository(Order).save({ dish, count });          // everything goes through tx
      await tx.getRepository(Stock).decrement({ dish }, "portions", count);
    });
  }
}
@Module({
  imports: [TypeOrmModule.forRootAsync({ useFactory: () => ({ type: "postgres", url: process.env.DATABASE_URL, entities: [Stock, Order], synchronize: true }) }), TypeOrmModule.forFeature([Order])],
  providers: [OrdersService],
}) class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: false }), db = app.get(DataSource), service = app.get(OrdersService);
await db.getRepository(Stock).insert({ dish: "Vada", portions: 5 });
const look = async (what: string) => console.log(what.padEnd(26), "portions", (await db.getRepository(Stock).findOneByOrFail({ dish: "Vada" })).portions, "| orders", await db.getRepository(Order).count());

await look("before");
await service.loose("Vada", 9).catch(e => console.log("  refused:", e.message));
await look("loose, 9 of 5 ordered");
await service.tight("Vada", 9).catch(e => console.log("  refused:", e.message));
await look("tight, 9 of 5 ordered");
await service.tight("Vada", 2);
await look("tight, 2 ordered");
await app.close();
'''},'One service, two ways to use a transaction',db=True,replace=[(r'CHK_\w+','CHK_…')])

CODES['version']=nest({'src/main.ts':r'''
import "reflect-metadata";
import { Column, DataSource, Entity, OptimisticLockVersionMismatchError, PrimaryGeneratedColumn, VersionColumn } from "typeorm";

@Entity("dishes") class Dish {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Column("text") name!: string;
  @Column("integer") price!: number;
  @VersionColumn() version!: number;                               // goes up by one with every save
}
const db = await new DataSource({ type: "postgres", url: process.env.DATABASE_URL, entities: [Dish], synchronize: true }).initialize();
const dishes = db.getRepository(Dish);
await dishes.save({ name: "Masala dosa", price: 100 });

const raiseBy = async (id: number, plus: number, seen: number) => {
  const r = await dishes.createQueryBuilder().update().set({ price: () => "price + :plus" }).setParameter("plus", plus)
    .where("id = :id and version = :seen", { id, seen }).execute();
  return r.affected === 1 ? "saved" : "409, somebody was faster";
};

// Asha and Ravi open the same page at the same time
let [asha, ravi] = await Promise.all([dishes.findOneByOrFail({ id: 1 }), dishes.findOneByOrFail({ id: 1 })]);
asha.price += 10; await dishes.save(asha);
ravi.price += 5;  await dishes.save(ravi);
console.log("two times save():        ", await dishes.findOneBy({ id: 1 }));                 // 115 was expected, and version 3

[asha, ravi] = await Promise.all([dishes.findOneByOrFail({ id: 1 }), dishes.findOneByOrFail({ id: 1 })]);
console.log("Asha, version", asha.version + ":        ", await raiseBy(1, 10, asha.version));
console.log("Ravi, version", ravi.version + ":        ", await raiseBy(1, 5, ravi.version));
console.log("with a check in the SQL: ", await dishes.findOneBy({ id: 1 }));

await db.transaction(async tx => {
  const r = tx.getRepository(Dish);
  await r.findOne({ where: { id: 1 }, lock: { mode: "optimistic", version: 1 } }).catch(e => console.log("optimistic lock on read: ", e instanceof OptimisticLockVersionMismatchError, "|", e.message));
});

await Promise.all([10, 5, 1].map(plus => db.transaction(async tx => {
  const dish = await tx.getRepository(Dish).findOneOrFail({ where: { id: 1 }, lock: { mode: "pessimistic_write" } });    // for update
  dish.price += plus;
  await tx.getRepository(Dish).save(dish);
})));
console.log("three with a row lock:   ", await dishes.findOneBy({ id: 1 }));
await db.destroy();
'''},'Who has the last word',db=True)

CODES['pages']=nest({'src/main.ts':r'''
import "reflect-metadata";
import { Column, DataSource, Entity, Index, PrimaryGeneratedColumn } from "typeorm";

@Entity("orders") @Index(["createdAt", "id"]) class Order {
  @PrimaryGeneratedColumn("identity") id!: number;
  @Column("text") guest!: string;
  @Column("timestamptz", { name: "created_at" }) createdAt!: Date;
  @Column("text") note!: string;
}
const db = await new DataSource({ type: "postgres", url: process.env.DATABASE_URL, entities: [Order], synchronize: true }).initialize();
await db.query(`insert into orders (guest, created_at, note)
  select 'guest ' || n, timestamptz '2026-01-01' + n / 3 * interval '1 minute', repeat('x', 200) from generate_series(1, 200000) n`);
await db.query("analyze orders");
await db.query("set enable_bitmapscan = off");

const orders = db.getRepository(Order), size = 20;
const byPage = (page: number) => orders.createQueryBuilder("o").select(["o.id", "o.guest", "o.createdAt"]).orderBy("o.createdAt", "DESC").addOrderBy("o.id", "DESC").offset((page - 1) * size).limit(size);
const after = (last: Order) => byPage(1).where("(o.created_at, o.id) < (:at, :id)", { at: last.createdAt, id: last.id });

async function cost(name: string, q: ReturnType<typeof byPage>) {
  const [sql, params] = q.getQueryAndParameters();
  const [{ "QUERY PLAN": [{ Plan }] }] = await db.query("explain (analyze, buffers, format json) " + sql, params);
  const scan = Plan.Plans[0];
  console.log(name.padEnd(22), scan["Node Type"].padEnd(11), "read", String(scan["Actual Rows"]).padStart(6), "rows for", Plan["Actual Rows"], "| pages touched", Plan["Shared Hit Blocks"] + Plan["Shared Read Blocks"]);
}
await cost("page 1", byPage(1));
await cost("page 100", byPage(100));
await cost("page 5000", byPage(5000));
const last = (await byPage(4999).getMany()).at(-1)!;
await cost("after the last order", after(last));
console.log("same rows:", JSON.stringify(await byPage(5000).getMany()) === JSON.stringify(await after(last).getMany()));
await db.destroy();
'''},'Page 5,000 by number, and by the last row',db=True)

CODES['drizzle']=nest({'src/db.module.ts':r'''
import { Global, Inject, Injectable, Module, OnApplicationShutdown } from "@nestjs/common";
import { drizzle, type NodePgDatabase } from "drizzle-orm/node-postgres";
import { Pool } from "pg";

export const DB = Symbol("DB");
export type DB = NodePgDatabase;

@Injectable()
class PoolCloser implements OnApplicationShutdown {
  constructor(@Inject(Pool) private readonly pool: Pool) {}
  onApplicationShutdown() { return this.pool.end(); }
}

@Global()
@Module({
  providers: [
    PoolCloser,
    { provide: Pool, useFactory: () => new Pool({ connectionString: process.env.DATABASE_URL, max: 5, connectionTimeoutMillis: 3000 }) },
    { provide: DB, inject: [Pool], useFactory: (pool: Pool) => drizzle({ client: pool, logger: { logQuery: (sql, params) => console.log("SQL", sql, params) } }) },
  ],
  exports: [DB],
})
export class DbModule {}
''','src/menu.repository.ts':r'''
import { Inject, Injectable } from "@nestjs/common";
import { asc, eq, lte } from "drizzle-orm";
import { integer, pgTable, text } from "drizzle-orm/pg-core";
import { DB } from "./db.module.js";

const dishes = pgTable("dishes", { id: integer().generatedAlwaysAsIdentity().primaryKey(), name: text().notNull().unique(), price: integer().notNull() });

@Injectable()
export class MenuRepository {                                       // the only file that knows Drizzle
  constructor(@Inject(DB) private readonly db: DB) {}
  cheap(max: number) { return this.db.select({ id: dishes.id, name: dishes.name }).from(dishes).where(lte(dishes.price, max)).orderBy(asc(dishes.price)).limit(20); }
  async add(name: string, price: number) { return (await this.db.insert(dishes).values({ name, price }).returning())[0]!; }
  async setPrice(id: number, price: number) { return (await this.db.update(dishes).set({ price }).where(eq(dishes.id, id)).returning())[0]; }
}
''','src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Module } from "@nestjs/common";
import { Pool } from "pg";
import { DbModule } from "./db.module.js";
import { MenuRepository } from "./menu.repository.js";

@Module({ imports: [DbModule], providers: [MenuRepository] }) class AppModule {}
const app = await NestFactory.createApplicationContext(AppModule, { logger: false }), menu = app.get(MenuRepository);
await app.get(Pool, { strict: false }).query("create table dishes (id integer generated always as identity primary key, name text not null unique, price integer not null)");

console.log(await menu.add("Idli", 60));
console.log(await menu.setPrice(1, 65));
console.log(await menu.setPrice(9, 65));
console.log(await menu.cheap(100));
await app.close();
'''},'The same menu with Drizzle as a provider',db=True)

CODES['drift']=nest({'src/data-source.ts':DS,'src/dish.entity.ts':DISHC,'src/migrations/1766620800000-CreateDishes.ts':MIG1,'src/drift.test.ts':r'''
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import db from "./data-source.js";

before(async () => { await db.initialize(); await db.runMigrations(); });       // an empty database, all migrations
after(() => db.destroy());

test("the entities and the migrations describe the same tables", async () => {
  const { upQueries } = await db.driver.createSchemaBuilder().log();             // what would synchronize do now
  assert.deepEqual(upQueries.map(q => q.query), []);
});
'''},'A test that finds a forgotten migration',db=True,expect='fail',show=['src/drift.test.ts'],
  keep=r'^(✖|✔|ℹ (tests|pass|fail)|  AssertionError|  \+|  -|  \[|  \])',replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)')])
CODES['drift'].update(pre='tsc -p . && node --test --test-reporter=spec dist/drift.test.js',shown_cmd='$ npx tsc -p .\n$ node --test --test-reporter=spec dist/drift.test.js      # the entity has a note, and no migration adds it')

CODES['als']=nest({'src/tx.ts':r'''
import { Injectable } from "@nestjs/common";
import { AsyncLocalStorage } from "node:async_hooks";
import { DataSource, type EntityManager, type EntityTarget, type ObjectLiteral } from "typeorm";

@Injectable()
export class Tx {
  private readonly current = new AsyncLocalStorage<EntityManager>();
  constructor(private readonly db: DataSource) {}

  run<T>(work: () => Promise<T>): Promise<T> {
    if (this.current.getStore()) return work();                    // inside another one already, so join it
    return this.db.transaction(manager => this.current.run(manager, work));
  }
  repo<E extends ObjectLiteral>(entity: EntityTarget<E>) {         // the right connection, inside and outside
    return (this.current.getStore() ?? this.db.manager).getRepository(entity);
  }
}
''','src/main.ts':r'''
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Injectable, Module } from "@nestjs/common";
import { TypeOrmModule } from "@nestjs/typeorm";
import { Check, Column, DataSource, Entity, PrimaryColumn, PrimaryGeneratedColumn } from "typeorm";
import { Tx } from "./tx.js";

@Entity("stock") @Check("enough", "portions >= 0") class Stock { @PrimaryColumn("text") dish!: string; @Column("integer") portions!: number; }
@Entity("orders") class Order { @PrimaryGeneratedColumn("identity") id!: number; @Column("text") dish!: string; @Column("integer") count!: number; }

@Injectable() class StockService {
  constructor(private readonly tx: Tx) {}
  take(dish: string, count: number) { return this.tx.repo(Stock).decrement({ dish }, "portions", count); }
}
@Injectable() class OrdersService {
  constructor(private readonly tx: Tx, private readonly stock: StockService) {}
  order(dish: string, count: number) {
    return this.tx.run(async () => {
      await this.tx.repo(Order).save({ dish, count });
      await this.stock.take(dish, count);                          // another service, and nobody passed anything on
    });
  }
}
@Module({
  imports: [TypeOrmModule.forRootAsync({ useFactory: () => ({ type: "postgres", url: process.env.DATABASE_URL, entities: [Stock, Order], synchronize: true }) })],
  providers: [Tx, StockService, OrdersService],
}) class AppModule {}

const app = await NestFactory.createApplicationContext(AppModule, { logger: false }), db = app.get(DataSource), orders = app.get(OrdersService);
await db.getRepository(Stock).insert({ dish: "Vada", portions: 5 });
const results = await Promise.allSettled([orders.order("Vada", 3), orders.order("Vada", 9), orders.order("Vada", 2)]);
console.log(results.map(r => r.status === "fulfilled" ? "ok" : r.reason.message).join("\n"));
console.log("orders:", (await db.getRepository(Order).find({ order: { count: "ASC" } })).map(o => `${o.count} x ${o.dish}`).join(", "), "| left:", (await db.getRepository(Stock).findOneByOrFail({ dish: "Vada" })).portions);
await app.close();
'''},'One transaction over two services',db=True)

CODES['setup'] = show(r'''
npm install @nestjs/typeorm@12.0.4 typeorm@1.1.4 pg@8.23.1
npm install drizzle-orm@0.45.4                       # only for the last lesson
npm install --save-dev @types/pg@8.23.1

# where is the database: macOS and Linux
export DATABASE_URL="postgres://notes:secret@localhost:5432/notes"
# the same in PowerShell on Windows
$env:DATABASE_URL = "postgres://notes:secret@localhost:5432/notes"
''', 'The packages, and the address of your Postgres', lang='bash', note='Commands to type on your own computer',
    result='PostgreSQL itself was installed in the chapter on Express with Postgres, with steps for Windows, macOS and Linux. The programs on this page ran against version 16.')

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>You need the PostgreSQL that you installed in {{ch:js-express-data}}, and that chapter also explains the words connection, pool, transaction and migration. Here they are used and not explained again from zero. New are two packages that connect a mapper to Nest.</p>
[[setup]]
<p>Every program on this page got an empty database, ran against it, and the database was thrown away afterwards. All SQL that you see in the outputs was really sent.</p>
''', kw=['install TypeORM', '@nestjs/typeorm', 'pg', 'DATABASE_URL', 'PostgreSQL 16', 'Windows', 'macOS', 'Linux']),

    part('orm', '🗂️', 'Objects on one side, rows on the other', '''
<p>In a museum, visitors ask for a painting by its name. In the cellar, the paintings stand on numbered shelves. Between the two works a man with a card index. You say that you would like to see the boats at sunset, and he looks up that this is shelf 14, place 3. When you bring the picture back with a new frame, he writes the change on the card. Visitors never learn the numbers. The people in the cellar never learn the names.</p>
<p>A program has objects with fields, such as <code>dish.price</code>. A database has rows in tables and speaks SQL. The man with the card index is an <b>ORM</b>, an object relational mapper. It turns method calls into SQL and rows into objects. In {{ch:js-express-data}} you met Drizzle, which stays very near to SQL. This chapter uses <b>TypeORM</b>, the one with its own section and package in the documentation of Nest, and you will find it in many Nest projects. The museum differs from it in one important way. The man asks when something is unclear. An ORM always finds an answer, and sometimes this answer is a very expensive walk through the cellar.</p>
<h3>What it takes off your hands</h3>
<p>Write the five usual methods for a table by hand, find, list, add, change and remove. That is about 40 lines of SQL and mapping. For 25 tables, it is 1,000 lines, and most of them say the same. If a column gets a new name, you search in all of them. With an ORM, the table is described once in a class, and the five methods are already there.</p>
<p>The class is called an <b>entity</b>. Here is the menu with one entity. Everything around it you know from the last two chapters, the schema at the door, the service, and the exceptions.</p>
[[first]]
<h3>How the pieces come together</h3>
<p>The decorators on <code>Dish</code> are notes again. <code>@PrimaryGeneratedColumn</code> says that Postgres gives out the ids. <code>@Column</code> names the type of the column. In the module, <code>forRootAsync</code> opens the pool, once for the whole app. <code>forFeature([Dish])</code> makes a <b>repository</b> for this entity and puts it into the container. A repository is an object with methods for one table. The service asks for it in the constructor, and because <code>Repository&lt;Dish&gt;</code> is not a class of its own, it needs a token. That is what <code>@InjectRepository(Dish)</code> is for.</p>
<p>Now compare each request with the SQL in the log. For the first dish, <code>create</code> only made an object, and <code>save</code> sent the INSERT. Postgres returned the new id, and TypeORM wrote it into the object. The second <code>Idli</code> broke the rule that names are unique. Postgres refused with the code <code>23505</code>, and the service turned it into a 409. It did not ask first whether the name exists. Between such a question and the insert, another request could take the name. The rule in the table has no such gap.</p>
<h3>One call, five messages</h3>
<p>Look at the first PATCH in the log. The service loaded the dish, changed the price and called <code>save</code>. In the log there are two SELECTs for the same dish. The first one is ours. The second belongs to <code>save</code>. It does not trust your object to know what is in the table now. It reads the row, compares each field, and writes only what is different. Then come <code>START TRANSACTION</code>, the <code>UPDATE</code> and <code>COMMIT</code>. One small change was five trips to the database.</p>
<p>The second PATCH sent the same price again. The comparison found no difference, so no UPDATE was sent. This is clever, and it costs the reading.</p>
<div class="viz" data-viz="ndsave"></div>
<p>Choose the object that was typed by hand with the id 9. The method is called save, and it decides by itself whether that means insert or update. If an id from an address goes straight into <code>save</code>, then a change to a dish that does not exist becomes an attempt to create one. For a change that needs no old values, use <code>update(id, { price })</code>. It sends one UPDATE and tells you how many rows it has hit.</p>
<p>There is one more difference between the two methods. <code>save</code> runs the hooks of an entity, small functions that you can hang on the moments before and after writing. <code>update</code> goes straight to the table and does not call them. If somebody in your team has put a rule into such a hook, a change with <code>update</code> walks past it. That is a good reason to keep rules in the service or in the table and not in hooks.</p>
<h3>Where the entity ends</h3>
<p>It is tempting to return the entity as the answer and to use it as the type of the body. Then the table, the body and the answer are one thing. The last chapter showed what follows. A new column leaks out, and a change of the table breaks your clients. Keep three descriptions with three jobs. The entity describes the table. The input schema describes what may come in. The output schema says what may leave. In small examples they look almost equal, and that is why people merge them.</p>
<h3>What it costs, and when to leave it out</h3>
<p>The mapper needs time for each row that it turns into an object. For 50 rows you will not feel it. For a report over 200,000 rows you will, and there you should write SQL that returns the sum. The larger cost is that you do not see the SQL. During development, switch on <code>logging: ["query"]</code> as here, and read along. An hour of this teaches more about an ORM than its handbook.</p>
<p>The wrong belief is that an ORM saves you from learning SQL. It saves you from typing it. On the day when a page is slow, you have to read the SQL that somebody else wrote for you, and that is harder than writing your own.</p>
''', qa=True, qa_why='Switch on the query log in the test system. A page that sends more queries when there is more data has a problem that no functional test will show.',
        kw=['ORM', 'TypeORM', 'entity', '@Entity', '@Column', 'Repository', '@InjectRepository', 'forRootAsync', 'forFeature', 'save', 'update', 'QueryFailedError', '23505', 'unique violation']),

    part('schema', '🏗️', 'The tables change too: migrations', '''
<p>A family lives in a house and wants the kitchen on the other side. They could give the builder a drawing of the finished house and leave for the weekend. He compares the drawing with the house and does whatever is needed. If the old kitchen is not in the drawing, he tears it down, with the plates in it. Or they give him a list with steps. Carry the plates into the living room. Build the new kitchen. Carry the plates back. Then remove the old one. The drawing describes only the end. The list also knows what happens to the plates.</p>
<p>TypeORM can work in both ways. The option <code>synchronize: true</code> is the builder with the drawing. At each start it compares the entities with the tables and changes the tables until they fit. A <b>migration</b> is the list of steps, a file that is run once on each database. The comparison is fair to the builder in one respect. He might ring you up when he finds the plates. The program does not.</p>
<h3>Watch the plates break</h3>
<p>For the first program I switched on <code>synchronize</code>, and it was comfortable. Here is what happens some weeks later. A new version of the app changes three small things. The price becomes a number, <code>note</code> gets a better name, and there is a new column for the spice level.</p>
[[sync]]
<p>All prices are gone, and so are all notes. There was no error and no question. TypeORM saw a column <code>note</code> that has no place in the drawing, and two new ones, <code>remark</code> and <code>spice</code>. It could not know that one of them is the old one with a new name, so it dropped the old and added both. For the price it saw another type, dropped the column and created it again. If only the name had changed and nothing else, this version of TypeORM would have guessed that it was a new name. That makes the thing more dangerous and not less, because it works in the small test. The documentation says that this option should not be used in production, because you can lose data. Take that seriously, and switch it off on the day when the first row matters.</p>
<p>Follow the single steps with a pencil, because the order explains the loss. First TypeORM read the present columns, <code>id</code>, <code>name</code>, <code>price</code> and <code>note</code>. Then it read the notes that the decorators left, and found <code>remark</code> and <code>spice</code>. It drew a line through everything that is only on the left side, and added everything that is only on the right. At no point did it look into a row. A tool that compares two shapes cannot know that a value matters to somebody.</p>
<h3>The list of steps</h3>
<p>From now on the tables are made by migrations. A file <code>data-source.ts</code> holds the connection, since the command line tool needs it as well as the app. The first migration was written by hand and creates the table. It also has a rule, <code>check (price > 0)</code>. Then somebody adds a field <code>note</code> to the entity, and we ask TypeORM to write the second migration for us.</p>
[[mig]]
<p>The tool compared the entity with the table and wrote a file. The line that adds <code>note</code> is right. Now read the line above it. It drops the rule for the price. The entity does not know about this rule, because we wrote it only in the SQL. So for the tool, it is something that should not be there. If you run this file without reading it, your prices can be zero or negative from tonight on, and you will learn it from the accountant.</p>
<p>A generated migration is a proposal. Read every line, as you would read the work of a new colleague. The cure here is to tell the entity about the rule.</p>
[[mig2]]
<p>With <code>@Check</code> above the class, the two sides agree, and the generated file has only the line that we want. Then it was run, listed and taken back. TypeORM remembers in a table named <code>migrations</code> which files have been run. <code>revert</code> calls the method <code>down</code> of the last one. On your laptop this is handy. In the real system, <code>down</code> would drop the column with everything that people have written into it since. There, you repair forwards, with one more migration.</p>
<h3>Old and new code at the same time</h3>
<p>There is one more thing that the drawing cannot express. During a deployment, the old version of your app still runs while the new one starts. If the migration renames <code>note</code> to <code>remark</code>, the old version asks for a column that is gone, and its users see errors until the last old process has ended. Use the way of the sockets from {{ch:nest-validate-config}}. First add the new column, and let the code write both. Then copy the old values. Then let the code read only the new one. In a later deployment, drop the old column. Four small steps instead of one, and nobody notices.</p>
<p>Some commands also need a lock on the whole table. GoCardless wrote about a <a href="https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts/" target="_blank" rel="noopener">migration on empty tables</a> that stopped their API for about 15 seconds. The new foreign key pointed to a busy table and needed a lock there. A long query was in the way, the migration waited for it, and all other queries had to queue behind the migration. Their advice is to set <code>lock_timeout</code>, so that the migration gives up and not your customers. One line at the start of the method <code>up</code> does it, <code>set local lock_timeout = '2s'</code>.</p>
<h3>Who runs them, and when</h3>
<p>There is an option <code>migrationsRun: true</code>, which runs everything at the start of the app. With one process this is fine. With four processes that start together, all four try, and a slow migration delays the moment when the app is ready. Make it a step of its own in the deployment, before the new version starts. If it fails, the old version goes on.</p>
<p>What it costs is discipline. Each change of a table is now two files, and the second must be read. For a prototype that lives a week, <code>synchronize</code> is fine. A common belief is that migrations are for large teams. The size of the team does not matter. What matters is whether there is a row that you would miss.</p>
''', qa=True, qa_why='Before each release, run the new migrations on a copy of the real data and compare the number of rows and of empty values in every changed table.',
        kw=['migrations', 'synchronize', 'data loss', 'migration:generate', 'migration:run', 'migration:revert', 'DataSource', '@Check', 'expand and contract', 'lock_timeout', 'zero downtime', 'migrationsRun']),

    part('relations', '🧺', 'Lists of lists, and the N+1 problem', '''
<p>You cook for a feast and need 50 things from the shop. You can drive there, buy the salt, drive home, look at the list, drive back, buy the rice, and so on. Each trip is short, and at no moment do you do anything silly. In the evening you have driven 50 times. Or you take the whole list with you once. Nobody would do it the first way in real life, because driving hurts. In a program, one trip to the database takes a millisecond and hurts nobody, so the mistake stays hidden for a year.</p>
<p>This mistake has a name, the <b>N+1 problem</b>. One question gets a list of N things. Then one more question for each thing gets its details. You met it in {{ch:js-express-data}} with plain SQL. In an ORM it is easier to make, since a question looks like an ordinary line of code. The picture with the shop has a limit. A trunk can be too small for the whole list, and we will come to that too.</p>
<h3>Entities that know each other</h3>
<p>An order has a guest and several items. Each item points to a dish. In the tables this is a foreign key, <code>order_id</code> and <code>dish_id</code>. In the entities you write it as a relation from both sides, <code>@ManyToOne</code> at the item and <code>@OneToMany</code> at the order. The column lives at the item, on the side of the many. The list <code>order.items</code> exists only in the object, and it stays empty until you ask for it.</p>
<p>The program creates 50 orders with three items each and then computes the sum of all orders in four ways. A logger counts the queries.</p>
[[nplus]]
<p>All four ways give 24,000 rupees. No test that looks at the result can tell them apart. The loop with <code>await</code> needed 51 queries, one for the list and one for each of the 50 orders. The option <code>relations</code> with a join needed one. With <code>relationLoadStrategy: "query"</code> it was five. I ran the program again with 10 orders, and then the loop needed 11, while the third way still needed 5. A number that grows with the data is the sign of the disease. A number that stays is healthy, even if it is not one.</p>
<div class="viz" data-viz="ndnplus"></div>
<h3>By hand, with numbers from daily life</h3>
<p>On your laptop, a trip to the database next to it may take 0.2 milliseconds. 51 trips are 10 milliseconds, and nobody notices. In the cloud, the database stands in another building, and a trip takes perhaps 1 millisecond. That makes 51. The page with 50 orders is opened by 20 people at once, and each of them occupies a connection for the whole time. With 200 orders on the page it is 201 trips. The query itself is fast each time, so a list of slow queries does not show anything. You have to count and not only measure.</p>
<h3>Why the join is not always the answer</h3>
<p>A join sends one row for each item. With three items, the name of the guest travels three times. That is harmless. Now imagine an order with 20 items and 10 payments, and you load both lists in one join. Postgres combines every item with every payment, so it sends 20 × 10 = 200 rows for 30 facts. For 50 orders that is 10,000 rows. The queries are few, and the load is large. This is called a <b>cartesian product</b>.</p>
<p>The rule is simple. A relation to one thing, like the dish of an item, goes into the join. One list may go into the join as well if it is short. For a second list, or a long one, take separate queries. The strategy <code>query</code> does this. It asks for all items of all 50 orders in one go, with <code>where order_id in (...)</code>, and puts them together in memory.</p>
<p>By hand you would need three queries for this, one for the orders, one for the items and one for the dishes. TypeORM sent five. The two extra ones ask once more which item belongs to which order and which dish to which item, so that it can put everything in the right place. This is a small waste, and it does not grow with the number of orders. It is a good example of the bargain. The tool does a little more than needed, and you write one line and not thirty.</p>
<h3>The best way is often to ask for less</h3>
<p>The last line of the output is one query that returns 50 rows with a sum. The database read the items, multiplied and added, and no item left it. If a page shows only the sum, loading 150 items is waste, even with a perfect join. You wrote no mapping for it, and the query is four lines of SQL. A good ORM lets you step aside with <code>db.query</code> or a query builder. Use this door without shame for sums, reports and everything that reads much and returns little.</p>
<h3>Lazy and eager</h3>
<p>TypeORM can also load a relation at the moment when you touch it. The field is then a promise, <code>await order.items</code>. This looks elegant and is the perfect machine for making N+1, because the query hides behind a dot. The opposite is <code>eager: true</code>, which always loads the relation, even when nobody needs it. Leave both off. Say at each place what you need. Then the reader of the code sees the price.</p>
<h3>Do not forget the index</h3>
<p>Look at the entity again. Above <code>order</code> stands <code>@Index()</code>. Postgres creates an index for a primary key and for a unique rule. It does not create one for a foreign key. Without it, each question for the items of an order reads the whole table of items. With 51 of them per page, two mistakes multiply each other.</p>
<p>What it costs to do this right is mostly attention. A counter in a test is a good investment. You can write that this page may send at most five queries, and the test turns red on the day when somebody adds a loop. The false belief is that the ORM makes N+1. It makes the mistake short to write. The loop was ours.</p>
''', qa=True, qa_why='Count the queries of a page once with 5 and once with 50 rows. The two numbers must be equal.',
        kw=['relations', '@ManyToOne', '@OneToMany', 'N+1 problem', 'join', 'relationLoadStrategy', 'cartesian product', 'eager', 'lazy loading', 'foreign key index', 'query count', 'DataLoader']),

    part('tx', '🤝', 'Transactions, and the repository on the wrong line', '''
<p>Two clerks help you to sell a house. One holds the contract, the other the money. You tell the first one on the phone that either both things happen or none. Then you put down the receiver, pick up another telephone and tell the second clerk to hand over the money at once. The first clerk will do exactly what you said. If the contract fails, he tears it up. But the money is gone, because the second clerk was on another line and never heard about a condition.</p>
<p>A <b>transaction</b> is such a promise of all or nothing, and it belongs to one line, one connection to the database. You know this from {{ch:js-express-data}}, where you passed the client of the pool from function to function. In Nest, the repositories are injected, and nobody sees which connection they use. This makes it very easy to pick up the wrong telephone. One thing in the picture is different. You would remember that you used two phones. In the code, both lines look the same.</p>
<h3>Two methods that look alike</h3>
<p>The service writes an order and takes the portions out of the stock. There are five portions of vada, and the table has a rule that the number may not fall below zero. Somebody orders nine.</p>
[[tx]]
<p>Both methods use <code>db.transaction</code>, and both were refused by the rule. Now look at the orders. After <code>loose</code> there is one order in the table, for food that does not exist. After <code>tight</code> no order was added. The difference is in one place. <code>loose</code> writes with <code>this.orders</code>, the repository from the constructor. It takes any free connection from the pool, and there its insert is final at once. <code>tight</code> gets the repository from <code>tx</code>, the manager that the transaction hands to the function. Only this one speaks on the right line.</p>
<div class="viz" data-viz="ndtxrepo"></div>
<p>Order one portion in the animation and use the wrong repository. Everything ends well. This is why the mistake is found in so many projects. The success path is correct, and the tests check the success path. Then set the pool to one connection. The transaction holds it, the repository waits for a free one, and both wait for ever. In a real service with ten connections, the same thing happens when ten orders arrive in the same second. It looks like a database that hangs, and nothing in the database is wrong.</p>
<h3>By hand</h3>
<p>Write two columns on paper, connection A and connection B. For <code>loose</code>, A gets BEGIN. B gets INSERT and, since it has no BEGIN, the insert is stored for good. A gets UPDATE, which fails, and then ROLLBACK. Everything in column A is undone. Column B has no ROLLBACK, and nobody will ever send one. For <code>tight</code>, column B stays empty. If you do this for a method in your own project, you will find the wrong telephone in a minute.</p>
<p>There is a simple habit that helps while reading code. In a function that gets <code>tx</code>, the word <code>this</code> in front of a repository is a warning. You can even search the whole project for it. Some teams go one step further and give the services no repositories at all. They inject only the <code>DataSource</code>, and each method asks for its repository. Then the question which connection is used has to be answered at every place, and nobody can forget it.</p>
<h3>What belongs inside</h3>
<p>Put only work for the database into the function. Each second inside holds a connection and the locks on the rows. If you call a payment service in the middle and it takes four seconds, then all other orders for vada wait for four seconds. There is also a second reason. A call to another service cannot be rolled back. If the mail with the confirmation is sent and the commit fails after it, the guest has a confirmation for nothing. The solution is to write a note into a table within the transaction and send the mail afterwards. It is called the outbox, and it has its place in the chapter on queues.</p>
<h3>Two services, one transaction</h3>
<p>In a real project, the order is written by <code>OrdersService</code> and the stock by <code>StockService</code>. You can give each method an extra argument for the manager. This is honest and clear, and for a small project it is the best way. When the argument has to travel through five levels, people start to forget it. The second assignment solves this with <code>AsyncLocalStorage</code>, the pocket of a request that you know from the pipeline.</p>
<p>Before you build it, ask whether the two services should be two at all. If an order without a change in the stock never makes sense, then both belong to one thought, and one class with one method is simpler than any helper. A transaction that crosses many services is often a sign that the borders were drawn in the wrong place.</p>
<h3>Inside, and the price</h3>
<p><code>db.transaction</code> takes a connection, sends <code>START TRANSACTION</code>, calls your function and awaits it. If the promise is fulfilled, it sends <code>COMMIT</code>, and if it is rejected, <code>ROLLBACK</code>. After that it gives the connection back in every case. From this follows a trap. If you catch the error inside the function and return a normal value, there is no rejection, and TypeORM tries to commit. And if you forget an <code>await</code> inside, the commit is sent before your query. Return or await everything.</p>
<p>A transaction for one single statement is not needed, since Postgres treats each statement as one already. Around a page that only reads, it is usually not needed either. A wrong belief is that a transaction protects against two people who do the same thing at the same time. It protects against half finished work. Two complete transactions can still overwrite each other, and that is the next lesson.</p>
''', qa=True, qa_why='Make the second step of each important action fail on purpose, and then look into all tables. Whatever is left from the first step shows a broken transaction.',
        kw=['transaction', 'DataSource.transaction', 'EntityManager', 'rollback', 'getRepository', 'connection pool deadlock', 'outbox', 'AsyncLocalStorage', 'QueryRunner', 'atomicity']),

    part('versions', '✍️', 'Two people, one row', '''
<p>A shared paper calendar hangs in the office. Asha takes a photo of it and Ravi takes a photo of it. At home, Asha adds a meeting on her photo, prints it, and hangs it up in place of the old one. Then Ravi comes with his print and hangs it over hers. Both did careful work. Her meeting is gone, and nobody did anything wrong that you could point at.</p>
<p>The same happens when two people open the same dish in the admin page. Each browser holds a copy. Whoever saves last wins, and the change of the other disappears. This is called a <b>lost update</b>, and you saw it in {{ch:js-express-data}} with two withdrawals. There the two requests were milliseconds apart. Here they are minutes apart, because a person sits in between, and no lock can be held for so long. The paper calendar has one advantage. Under Ravi's print, hers is still there. In a table, it is not.</p>
<h3>A number on every print</h3>
<p>So write a number on the calendar. Whoever takes a photo also takes the number, say 7. When you hang up your print, you look first. If the calendar still says 7, you replace it and write 8. If it says 8, somebody was faster, and you have to look at the new one before you change anything. This is <b>optimistic locking</b>. It is optimistic because it assumes that collisions are rare, and it lets everybody work and checks at the end.</p>
<p>TypeORM has a decorator for the number, <code>@VersionColumn()</code>. It is natural to think that this solves the problem. Here is what really happens.</p>
[[version]]
<h3>The decorator counts and does not check</h3>
<p>Read the first line of the output carefully. The dish cost 100. Asha added 10 and Ravi added 5, each with <code>save</code>. The result is 105, so her change is lost. Nobody got an error. There is something even stranger. The version is 1. Asha's save made it 2. Then Ravi's save wrote his whole old state back, and his old state said that the version is 1. The number that should warn us went backwards. I did not expect this when I wrote the program, and it is the reason why you should test such things and not trust a name.</p>
<p>The next three lines show the version that works. The check is part of the SQL, <code>where id = :id and version = :seen</code>. Postgres finds the row and compares the number in one step, so nothing can slip in between. For Asha one row was changed. For Ravi no row fits any more, because the version has moved on, and <code>affected</code> is 0. The method turns this into a message, and in a web service it becomes the status 409. The price is 115, her ten on top of the 105, and Ravi knows that he has to look again.</p>
<p>For this to work over the web, the version must travel. The answer of the GET contains it, the page keeps it in the form, and the PATCH sends it back. Many APIs use the headers <code>ETag</code> and <code>If-Match</code> for the same thing.</p>
<p>A status of 409 is not the end for the person. Show both states next to each other, what is stored now and what was typed, and let the person decide. For a price that is one click. For two people who changed different fields, the page can even join both changes by itself, since <code>name</code> and <code>price</code> do not disturb each other. What it should never do is to load the new version quietly and send the same change again. That is the first program once more, with an extra step.</p>
<h3>The lock when you read</h3>
<p>TypeORM also offers <code>lock: { mode: "optimistic", version }</code> for reading. The output shows that it compares the number and throws an error when it differs. This is useful as an early warning. But between this read and your later save there is a gap again, so it is not enough alone.</p>
<h3>The other way: first take, then think</h3>
<p>The last part of the program lets three changes run at the same moment. Each one reads the row with <code>pessimistic_write</code>, and in SQL this is <code>for update</code>. The first one gets the row. The other two wait at the door until the first has committed, and then they read the fresh value. No change is lost, 115 + 10 + 5 + 1 = 131. This is <b>pessimistic locking</b>. It assumes that collisions are common, and it lets people wait.</p>
<h3>How to choose</h3>
<p>If a person thinks between reading and writing, take the version. You cannot let a row be locked while somebody goes for lunch. If your code reads, computes and writes within milliseconds, a row lock is simple and safe. And if the new value can be computed by the database, you need neither. <code>set price = price + 5</code> reads and writes in one statement. The method <code>decrement</code> from the last lesson works like this. Always look for this form first.</p>
<p>The costs are different too. With the version, someone has to do the work a second time, so the page must keep what the person typed. If you only show a red message and throw the text away, people will hate it. With locks, the waiting requests hold connections, and two rows that are locked in a different order can block each other for ever until Postgres ends one of them.</p>
<p>With numbers, the choice becomes clear. A dish is edited perhaps twice a day, and the chance that two people have it open in the same minute is tiny. Here the version is right, because almost nobody ever pays for it. The stock of vada changes forty times in a busy minute. With a version, most of these requests would fail and try again, and fail again. Here a row lock or a single UPDATE is right, as each request waits a few milliseconds and then succeeds.</p>
<p>The wrong belief is in the title of many articles, that an ORM with a version column gives you optimistic locking. A column cannot check anything. The check is a condition in the statement that writes. Look for it in the SQL log, and if you do not see <code>version =</code> behind the WHERE, you do not have it.</p>
''', qa=True, qa_why='Open the same record in two browsers, save in the first and then in the second. The second one must get a clear message and must not lose the typed text.',
        kw=['lost update', 'optimistic locking', 'pessimistic locking', '@VersionColumn', 'for update', 'pessimistic_write', 'affected rows', 'ETag', 'If-Match', '409 Conflict', 'race condition', 'atomic update']),

    part('pages', '📑', 'Long lists: a page number or a bookmark', '''
<p>You read a thick novel and stop on a train. The next evening you can find your place in two ways. You know that you have read 312 pages, so you start at the cover and count 312 pages. Or you have put a bookmark in, and the book opens there. Counting works. With a thin book you would not even notice the difference. And there is a second trouble with counting. If somebody glued a new chapter in at the front, page 312 is not where you stopped.</p>
<p>Lists in a service are cut into <b>pages</b>, since nobody wants 200,000 orders at once. The common way is the page number, and in SQL it is <code>OFFSET</code>. The bookmark is called <b>keyset pagination</b>, or paging with a cursor. The comparison is almost perfect. The only thing a book can do and a database cannot is to open near the middle by the thickness of the paper.</p>
<h3>Let Postgres count its own work</h3>
<p>The program fills a table with 200,000 orders. Three orders share each minute, on purpose. There is an index on the time and the id. Then it asks Postgres with <code>explain analyze</code> how many rows it read for one page, and how many blocks of 8 kilobytes it had to touch.</p>
[[pages]]
<p>For the first page, Postgres read 20 rows and returned 20. For page 100 it read 2,000 rows and threw 1,980 away. For page 5,000 it read 100,000 rows and touched more than 4,000 blocks, for the same 20 orders. The index is used every time, and it does not help. An index knows where a value is. It does not know which row is number 99,981, so it has to count.</p>
<p>The last line asks a different question. It does not say page 5,000. It says give me 20 orders that come after this one. The index jumps to that place at once and reads 20 rows. The two results are the same rows, as the program checks at the end.</p>
<div class="viz" data-viz="ndseek"></div>
<h3>Why two columns are needed</h3>
<p>A bookmark must point to exactly one place. The time alone does not do that, because three orders have the same minute. If a page ends after the first of them, and you ask for everything before that minute, the two others are lost. If you ask for that minute and everything before, you see the first one again. So the id joins in as a second column that makes each place unique. The condition <code>(created_at, id) &lt; (:at, :id)</code> compares the pair like words in a dictionary, first by the first part and only for equal ones by the second. The order of the list, the index and the condition must name the same two columns.</p>
<h3>By hand</h3>
<p>Take pages of two and the orders A 12:01, B 12:01, C 12:01 and D 12:00, newest first, with the ids 4, 3, 2 and 1. The first page is A and B. The bookmark is the last one that was seen, (12:01, 3). The next question asks for pairs that are smaller. C is (12:01, 2). The time is equal and 2 is smaller than 3, so it fits. D is (12:00, 1), and the time alone is smaller. The page is C and D, and nothing was lost or shown twice. With the time alone, C would have disappeared.</p>
<h3>How it looks for the client</h3>
<p>The answer has a field such as <code>next</code> with the bookmark in it, and the client sends it back unchanged. Pack the two values into one text with Base64, so that nobody builds on the inside. It is not secret, and somebody can change it. So check it with a schema when it comes back, like any other text from an address. When fewer rows came back than the page can hold, there is no <code>next</code>, and the client knows that it has reached the end.</p>
<p>A side effect is worth more than the speed in many apps. While somebody scrolls, new orders arrive at the front. With page numbers, everything moves back, and the last row of page 1 appears again at the top of page 2. With a bookmark it does not matter what happens at the front.</p>
<p>Your own export jobs profit too. If a program copies all orders in steps of 1,000 with <code>OFFSET</code>, each step is slower than the one before, and the last ones read almost the whole table. With a bookmark every step costs the same. If the job is interrupted in the night, it can go on at the bookmark in the morning and does not begin again.</p>
<h3>Take only the columns that you show</h3>
<p>The query selects three columns and leaves the long <code>note</code> in the table. In TypeORM this is <code>.select([...])</code> or <code>select: { id: true }</code>. Here each note has 200 letters. For 20 rows that is nothing. For columns with long texts or JSON, it can be most of the traffic. A column that you do not read also cannot leak out in an answer, as you saw in the last chapter.</p>
<h3>What it costs, and when page numbers are fine</h3>
<p>A bookmark cannot jump. There is no page 17, only forward, and with some extra work backward. The order must be one that has an index, so a table in which the user can sort by any of nine columns is a poor fit. For an admin page with 300 rows, a page number is simple and good. Set a highest page, as the query schema in {{ch:nest-validate-config}} did, and the worst case is known.</p>
<p>The total number of pages is a separate question, and it is not free. <code>count(*)</code> has to look at all rows that fit. The method <code>findAndCount</code> does it on every call without telling you. Ask yourself whether anybody reads the line that says page 3 of 9,417. Often the words more than 1,000 results are enough.</p>
<p>The wrong belief is that <code>LIMIT 20</code> makes a query cheap. It limits what comes back. What is read on the way there depends on everything else.</p>
''', kw=['pagination', 'OFFSET', 'LIMIT', 'keyset pagination', 'cursor', 'explain analyze', 'composite index', 'tie breaker', 'findAndCount', 'count(*)', 'select columns', 'infinite scroll']),

    part('choice', '🧭', 'Which tool, and where it may live', '''
<p>A workshop has three ways to put a screw into wood. There is a screwdriver, which is slow and shows you everything. There is an electric one, where you choose the speed and hold it yourself. And there is a machine with a program for whole cupboards. Nobody asks which of them is the best. You ask what you are building. For one shelf, setting up the machine takes longer than the work. For 200 cupboards, nobody takes the screwdriver.</p>
<p>For a database it is similar. Plain SQL with <code>pg</code> is the screwdriver. A <b>query builder</b> such as Drizzle is the electric one. You still say what should happen in SQL, and the compiler checks the names. A full ORM such as TypeORM is the machine. It knows relations, compares objects and writes migrations. The picture has a weak point. Tools for wood can be exchanged at any time. A database tool that has grown into 200 files cannot.</p>
<h3>The same menu with Drizzle</h3>
<p>Nest does not need a special package for Drizzle. You have everything already, a pool, a token and a factory.</p>
[[drizzle]]
<p>Compare the SQL with that of the first lesson. Adding a dish is one INSERT without a transaction around it. Changing a price is one UPDATE with <code>returning</code>, and nothing was read before. For dish 9 the result is <code>undefined</code>, because no row was hit, and the service can make a 404 of it. Each method is one statement, and you can guess the SQL from the code. What you do not get is a comparison of objects or a list of items that loads itself. For many people this is an advantage.</p>
<p>The module also shows how to close the pool. <code>PoolCloser</code> has the hook from {{ch:nest-start}} and ends the pool when the app stops. With <code>@nestjs/typeorm</code> this is done for you.</p>
<p>In the output, the first line of each pair is the SQL and the second is what came back. You can also see the values beside the text and not inside it. They travel separately as <code>$1</code> and <code>$2</code>, so a name with a quotation mark in it can never become a part of the command. All three ways give you this, as long as you do not glue the text together yourself. In a query builder, the dangerous places are the ones where you may write raw SQL. In TypeORM it is a string with <code>${...}</code> in <code>where</code>. In Drizzle, the tag <code>sql`...`</code> turns the values into parameters, and only <code>sql.raw</code> does not.</p>
<p>The type of a row comes from the table in both tools, but by different roads. TypeORM trusts what you wrote next to <code>@Column</code>. If the column is <code>numeric</code> and you wrote <code>number</code>, the compiler is happy, and at run time you get the text "120.00", because the driver does not want to lose digits. Drizzle derives the type from the description of the table, so the two cannot differ. If the description itself does not match the real table, both are wrong in the same way.</p>
<h3>How to decide</h3>
<p>Take TypeORM when your data has many relations, when people edit whole objects in forms, or when the project uses it already. The integration with Nest is ready, and new colleagues often know it. Take Drizzle when you think in SQL, when you have many reports, or when each millisecond at the start matters. Take plain <code>pg</code> for a small service with ten queries. There are other good tools, Prisma, MikroORM and Kysely among them. They were not run for this page, so I say nothing about them.</p>
<p>It is also fine to use two. A service can have entities for its forms and hand written SQL for its three reports. Both can share the same database, and even the same pool. What does not work is two tools that both believe they own the migrations. Choose one for the tables.</p>
<h3>A wall around the tool</h3>
<p>More important than the choice is a wall. In the last program only <code>menu.repository.ts</code> imports anything from Drizzle. The services call <code>menu.cheap(100)</code> and have no idea what is behind it. In the first program of this chapter, the service used <code>Repository&lt;Dish&gt;</code> directly. That is the usual style in Nest projects, and for simple methods it is fine. As soon as a service holds a query builder with six lines, move it into a class of its own with a name that says what the question means, such as <code>findOpenOrdersOf(guest)</code>.</p>
<p>The wall pays in three ways. The slow query has one place where you can repair it. A test of the service can replace the repository with a small object, as you did with the bank. And when the tool changes, and in ten years it will, you rewrite a folder and not the whole program.</p>
<h3>What a replaced repository cannot tell you</h3>
<p>A test with a pretended repository is fast, and it says nothing about SQL. It will not notice that a unique rule is missing, that the transaction uses the wrong connection, or that the version goes backwards. All mistakes in this chapter were found by running against a real Postgres. So test the repositories against a real one. It starts in a few seconds on your laptop. A later chapter builds such tests step by step.</p>
<h3>What it costs, and a wrong belief</h3>
<p>A wall means more files and one more name for each question. If a repository has only methods that pass everything on to <code>find</code>, it is a wall around an empty field. Add it when there is something to hide.</p>
<p>People like to say that an ORM makes it easy to change the database, from Postgres to MySQL for example. In practice almost nobody does it, and those who do find that types, locks and error codes are different. Do not pay for this freedom every day. Use the good parts of Postgres, its arrays, its checks and its <code>returning</code>, and enjoy them.</p>
''', kw=['Drizzle', 'Drizzle with NestJS', 'query builder', 'TypeORM vs Drizzle', 'repository pattern', 'custom provider', 'pool', 'raw SQL', 'testing with Postgres', 'architecture']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Give the notes service a memory. You need a running PostgreSQL and the packages from the beginning of this chapter. Plan two to three hours.</p>
<div class="lab"><p><b>Lab: notes in Postgres.</b></p>
<ol><li>Write the entities <code>Note</code> and <code>Tag</code>. A note has many tags. Set <code>synchronize: false</code> from the first minute.</li>
<li>Write <code>data-source.ts</code>, generate the first migration, read it, and run it.</li>
<li>Add a check to the table by hand in a migration, for example that a title is not empty. Then generate again and see what the tool wants to do with your rule.</li>
<li>Switch on the query log. Load 20 notes with their tags in a loop, and count. Then repair it, and count again.</li>
<li>Write a method that creates a note and raises a counter in another table. Let the second step fail, and look at both tables.</li>
<li>Add a version to the note. Open it in two terminals and change it in both. The second one has to get a 409.</li>
<li>Fill the table with 100,000 notes using <code>generate_series</code>, and compare page 1 with page 4,000 in <code>explain analyze</code>.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was compiled and run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>A colleague added a field to an entity and forgot the migration. On his laptop everything works, because his table was made long ago with synchronize. Write a test that finds this before the release.
<details class="sol"><summary>Solution</summary>[[drift]]<p>The test begins with an empty database and runs all migrations. Then it asks TypeORM what <code>synchronize</code> would do now, without doing it. If entities and migrations agree, the list is empty. Here it holds the missing line, and the test is red, as it should be. The method <code>log()</code> only makes the list. Put this one test into the pipeline of every project with TypeORM. It costs a second, and it also finds the rule that somebody wrote only in SQL.</p></details></div>
<div><b class="lv">Hard</b><code>OrdersService</code> writes the order and <code>StockService</code> takes the portions. Both must share one transaction, and nobody wants to pass a manager through all methods. Build a helper and prove it with three orders at the same time.
<details class="sol"><summary>Solution</summary>[[als]]<p>The helper keeps the manager in an <code>AsyncLocalStorage</code>. <code>run</code> begins a transaction and puts its manager into the pocket. <code>repo</code> looks into the pocket and takes the ordinary manager when it is empty. So <code>StockService</code> does not know whether it is part of something larger. If <code>run</code> is called inside another <code>run</code>, it joins, and only the outer one commits. The three orders ran at the same time, and each had its own pocket. The order of nine was refused and left no trace. The others took 3 and 2, and nothing is left. There is a danger. A method that forgets <code>repo</code> and uses an injected repository is on the wrong telephone again, so use the helper everywhere or not at all.</p></details></div>
</div>
''', qa=True, qa_why='Steps five and six of the lab are the two tests that find most of the data mistakes in real services.',
        kw=['lab', 'schema drift', 'migration test', 'AsyncLocalStorage transaction', 'unit of work', 'transaction propagation', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>An entity describes a table, and a repository turns method calls into SQL. The convenience has a price that you can see in the log, since changing one price took five messages. The tables are changed by migrations. A tool may write the first draft, and a person reads each line. When a list needs details, you ask for all of them at once, and you count the queries. Work that belongs together goes through one manager, on one connection. When two people change the same row, a condition in the UPDATE decides, and not a decorator. A long list is read with a bookmark. And all this knowledge about the database lives behind a wall, in a few classes with good names.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>a column is empty after a deployment</td><td><code>synchronize</code>, or a generated migration that nobody read</td></tr>
<tr><td>a page gets slower every month</td><td>the number of queries, then <code>OFFSET</code></td></tr>
<tr><td>half of an action is stored after an error</td><td>an injected repository inside <code>db.transaction</code></td></tr>
<tr><td>everything hangs under load and the database is idle</td><td>a transaction that waits for a second connection</td></tr>
<tr><td>changes of a colleague disappear</td><td>no <code>version =</code> in the WHERE of the UPDATE</td></tr>
<tr><td>a rule of the table has vanished</td><td>the entity does not know it. Add <code>@Check</code></td></tr>
<tr><td>an unknown id creates a row</td><td><code>save</code> with an id from outside. Take <code>update</code></td></tr></table></div>
<p>The service has a memory now, and anybody can change it. The next chapter asks who is there, what this person may do, and whether the thing belongs to them.</p>
''', kw=['recap', 'summary', 'troubleshooting TypeORM', 'TypeORM errors']),
]

INFO = {'title': 'The man with the card index', 'panels': [
    panel([['e', '🗂️'], ['t', 'Repository<Dish>', {'b': 1, 'size': 11}]], 'The index', 'Objects in, SQL out.', 'Read the log now and then.'),
    panel([['e', '🏗️'], ['t', 'migration:generate', {'b': 1, 'size': 11}]], 'The builder', 'A draft, not an order.', 'Read each line.'),
    panel([['e', '🧺'], ['t', '1 + 50 queries', {'b': 1, 'size': 11}]], 'The shopping', 'Take the whole list once.', 'Count, do not only measure.'),
    panel([['e', '🤝'], ['t', 'tx.getRepository(Order)', {'b': 1, 'size': 11}]], 'The telephone', 'One line for one promise.', 'The version belongs in the WHERE.')],
    'remember': 'Read the SQL that your tool writes. Change tables with migrations, load lists in one go, keep a transaction on one manager, and let a condition in the UPDATE decide who was first.'}

REAL = [
    ['⏱️', 'Fifteen seconds for empty tables', 'GoCardless describes how a <a href="https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts/" target="_blank" rel="noopener">migration on unused tables</a> stopped their API for about 15 seconds, because a new foreign key needed a lock on a busy table.'],
    ['🧨', 'The warning in the handbook', 'The page on <a href="https://typeorm.io/docs/data-source/data-source-options" target="_blank" rel="noopener">data source options</a> of TypeORM says that synchronize is for development and should not be used in production, since data can be lost. The run on this page shows how.'],
    ['📖', 'Databases in the Nest documentation', 'The <a href="https://docs.nestjs.com/techniques/database" target="_blank" rel="noopener">page on databases</a> shows the same package that is used here, with repositories, transactions and several connections.'],
]

SAY = [
    say('top', 'Welcome', 'The menu gets a real table. You will read the SQL behind every method and find mistakes that no error message shows.',
        'Menu को असली table मिलता है। आप हर method के पीछे का SQL पढ़ेंगे और वे गलतियाँ पाएँगे जो कोई error message नहीं दिखाता।',
        'Menu ಗೆ ನಿಜವಾದ table ಸಿಗುತ್ತದೆ. ಪ್ರತಿ method ಹಿಂದಿನ SQL ಓದಿ, error message ತೋರಿಸದ ತಪ್ಪುಗಳನ್ನು ಕಂಡುಹಿಡಿಯುತ್ತೀರಿ.',
        'Menu କୁ ପ୍ରକୃତ table ମିଳେ। ପ୍ରତି method ପଛର SQL ପଢ଼ି error message ନ ଦେଖାଉଥିବା ଭୁଲ ଖୋଜିବେ।',
        'تحصل القائمة على جدول حقيقي. ستقرأ SQL خلف كل دالة وتجد أخطاء لا تظهرها أي رسالة.',
        'Die Speisekarte bekommt eine echte Tabelle. Du liest das SQL hinter jeder Methode und findest Fehler, die keine Meldung zeigt.'),
    say('setup', 'Setup', 'You need the Postgres from the earlier chapter, two packages and one address.',
        'आपको पिछले chapter वाला Postgres, दो packages और एक address चाहिए।',
        'ಹಿಂದಿನ chapter ನ Postgres, ಎರಡು packages ಮತ್ತು ಒಂದು address ಬೇಕು.',
        'ଆଗ chapter ର Postgres, ଦୁଇଟି package ଓ ଗୋଟିଏ address ଦରକାର।',
        'تحتاج إلى Postgres من الفصل السابق وحزمتين وعنوان واحد.',
        'Du brauchst das Postgres aus dem früheren Kapitel, zwei Pakete und eine Adresse.'),
    say('orm', 'Mapper', 'An entity describes a table, and a repository turns method calls into SQL. One save can be four messages.',
        'Entity एक table का वर्णन करती है और repository method calls को SQL में बदलती है। एक save चार संदेश हो सकता है।',
        'Entity ಒಂದು table ವಿವರಿಸುತ್ತದೆ, repository method calls ಅನ್ನು SQL ಆಗಿ ಮಾಡುತ್ತದೆ. ಒಂದು save ನಾಲ್ಕು ಸಂದೇಶಗಳಾಗಬಹುದು.',
        'Entity ଗୋଟିଏ table ବର୍ଣ୍ଣନା କରେ, repository method call କୁ SQL କରେ। ଗୋଟିଏ save ଚାରି ବାର୍ତ୍ତା ହୋଇପାରେ।',
        'يصف الكيان جدولاً، ويحوّل المستودع استدعاءات الدوال إلى SQL. قد يكون الحفظ الواحد أربع رسائل.',
        'Eine Entity beschreibt eine Tabelle, und ein Repository macht aus Methodenaufrufen SQL. Ein save kann vier Nachrichten sein.'),
    say('schema', 'Migrations', 'A drawing of the finished house does not say what happens to the plates. A list of steps does.',
        'तैयार घर का नक्शा यह नहीं बताता कि plates का क्या होगा। Steps की list बताती है।',
        'ಮುಗಿದ ಮನೆಯ ಚಿತ್ರ plates ಗೆ ಏನಾಗುತ್ತದೆ ಎಂದು ಹೇಳುವುದಿಲ್ಲ. ಹಂತಗಳ ಪಟ್ಟಿ ಹೇಳುತ್ತದೆ.',
        'ତିଆରି ଘରର ନକ୍ସା plate ର କଣ ହେବ କହେ ନାହିଁ। ପଦକ୍ଷେପର ତାଲିକା କହେ।',
        'رسم المنزل النهائي لا يقول ماذا يحدث للصحون. قائمة الخطوات تقول ذلك.',
        'Eine Zeichnung des fertigen Hauses sagt nicht, was mit den Tellern passiert. Eine Liste von Schritten schon.'),
    say('relations', 'Relations', 'Do not drive to the shop for every item. Load the whole list at once and count the queries.',
        'हर चीज़ के लिए दुकान मत जाइए। पूरी list एक साथ load करें और queries गिनें।',
        'ಪ್ರತಿ ವಸ್ತುವಿಗೂ ಅಂಗಡಿಗೆ ಹೋಗಬೇಡಿ. ಪೂರ್ತಿ ಪಟ್ಟಿಯನ್ನು ಒಮ್ಮೆ load ಮಾಡಿ, queries ಎಣಿಸಿ.',
        'ପ୍ରତି ଜିନିଷ ପାଇଁ ଦୋକାନ ଯାଆନ୍ତୁ ନାହିଁ। ପୂରା ତାଲିକା ଥରେ load କରି query ଗଣନ୍ତୁ।',
        'لا تقد السيارة إلى المتجر لكل غرض. حمّل القائمة كلها مرة واحدة وعدّ الاستعلامات.',
        'Fahre nicht für jedes Teil in den Laden. Lade die ganze Liste auf einmal und zähle die Abfragen.'),
    say('tx', 'Transactions', 'A promise of all or nothing belongs to one telephone line. Use the manager that the transaction gives you.',
        'सब या कुछ नहीं का वादा एक ही telephone line का होता है। Transaction जो manager दे, वही इस्तेमाल करें।',
        'ಎಲ್ಲ ಅಥವಾ ಏನೂ ಇಲ್ಲ ಎಂಬ ಮಾತು ಒಂದೇ line ಗೆ ಸೇರಿದ್ದು. Transaction ಕೊಡುವ manager ಬಳಸಿ.',
        'ସବୁ କିମ୍ବା କିଛି ନୁହେଁ ଏହି ପ୍ରତିଶ୍ରୁତି ଗୋଟିଏ line ର। Transaction ଦେଉଥିବା manager ବ୍ୟବହାର କରନ୍ତୁ।',
        'وعد الكل أو لا شيء يخص خطاً هاتفياً واحداً. استخدم المدير الذي تعطيك إياه المعاملة.',
        'Ein Versprechen von allem oder nichts gehört zu einer Telefonleitung. Nutze den Manager, den die Transaktion dir gibt.'),
    say('versions', 'Two people', 'A version column only counts. The check must stand in the statement that writes.',
        'Version column केवल गिनता है। जाँच उसी statement में होनी चाहिए जो लिखता है।',
        'Version column ಎಣಿಸುತ್ತದೆ ಅಷ್ಟೇ. ಪರೀಕ್ಷೆ ಬರೆಯುವ statement ನಲ್ಲೇ ಇರಬೇಕು.',
        'Version column କେବଳ ଗଣେ। ଯାଞ୍ଚ ଲେଖୁଥିବା statement ରେ ହେବା ଦରକାର।',
        'عمود الإصدار يعدّ فقط. يجب أن يكون الفحص في الجملة التي تكتب.',
        'Eine Versionsspalte zählt nur. Die Prüfung muss in der Anweisung stehen, die schreibt.'),
    say('pages', 'Pages', 'A page number counts from the cover. A bookmark opens the book at the right place.',
        'Page number शुरू से गिनता है। Bookmark किताब को सही जगह खोलता है।',
        'Page number ಮೊದಲಿನಿಂದ ಎಣಿಸುತ್ತದೆ. Bookmark ಪುಸ್ತಕವನ್ನು ಸರಿಯಾದ ಜಾಗದಲ್ಲಿ ತೆರೆಯುತ್ತದೆ.',
        'Page number ଆରମ୍ଭରୁ ଗଣେ। Bookmark ବହିକୁ ଠିକ୍ ସ୍ଥାନରେ ଖୋଲେ।',
        'رقم الصفحة يعدّ من الغلاف. العلامة تفتح الكتاب في المكان الصحيح.',
        'Eine Seitenzahl zählt vom Umschlag an. Ein Lesezeichen öffnet das Buch an der richtigen Stelle.'),
    say('choice', 'The tool', 'Choose the tool for what you build, and keep it behind a wall in a few classes with good names.',
        'जो बनाना है उसके लिए tool चुनें, और उसे अच्छे नामों वाली कुछ classes के पीछे रखें।',
        'ಕಟ್ಟುವುದಕ್ಕೆ ತಕ್ಕ tool ಆರಿಸಿ, ಅದನ್ನು ಒಳ್ಳೆಯ ಹೆಸರಿನ ಕೆಲವು classes ಹಿಂದೆ ಇಡಿ.',
        'ଯାହା ତିଆରି କରୁଛନ୍ତି ସେଥିପାଇଁ tool ବାଛନ୍ତୁ, ଓ ଭଲ ନାମର କିଛି class ପଛରେ ରଖନ୍ତୁ।',
        'اختر الأداة لما تبنيه، وأبقها خلف جدار من أصناف قليلة بأسماء جيدة.',
        'Wähle das Werkzeug für das, was du baust, und halte es hinter einer Mauer aus wenigen Klassen mit guten Namen.'),
    say('lab', 'Lab', 'Give the notes service a memory, break it on purpose, and write the test that would have warned you.',
        'Notes service को याददाश्त दें, जानबूझकर तोड़ें, और वह test लिखें जो आपको चेतावनी देता।',
        'Notes service ಗೆ ನೆನಪು ಕೊಡಿ, ಬೇಕೆಂದೇ ಮುರಿಯಿರಿ, ಎಚ್ಚರಿಸುತ್ತಿದ್ದ test ಬರೆಯಿರಿ.',
        'Notes service କୁ ସ୍ମୃତି ଦିଅନ୍ତୁ, ଜାଣିଶୁଣି ଭାଙ୍ଗନ୍ତୁ, ଓ ସତର୍କ କରିଥାନ୍ତା ସେହି test ଲେଖନ୍ତୁ।',
        'أعط خدمة الملاحظات ذاكرة، واكسرها عمداً، ثم اكتب الاختبار الذي كان سيحذرك.',
        'Gib dem Notizdienst ein Gedächtnis, mach ihn absichtlich kaputt und schreibe den Test, der dich gewarnt hätte.'),
    say('recap', 'Recap', 'Read the SQL, read the migrations, count the queries, and keep one promise on one line.',
        'SQL पढ़ें, migrations पढ़ें, queries गिनें, और एक वादा एक ही line पर रखें।',
        'SQL ಓದಿ, migrations ಓದಿ, queries ಎಣಿಸಿ, ಒಂದು ಮಾತನ್ನು ಒಂದೇ line ನಲ್ಲಿ ಇಡಿ.',
        'SQL ପଢ଼ନ୍ତୁ, migration ପଢ଼ନ୍ତୁ, query ଗଣନ୍ତୁ, ଗୋଟିଏ ପ୍ରତିଶ୍ରୁତି ଗୋଟିଏ line ରେ ରଖନ୍ତୁ।',
        'اقرأ SQL، واقرأ الترحيلات، وعدّ الاستعلامات، وأبق كل وعد على خط واحد.',
        'Lies das SQL, lies die Migrationen, zähle die Abfragen und halte ein Versprechen auf einer Leitung.'),
    say('practice', 'Practice', 'Write the comparison of save, the joining of lists and a bookmark yourself.',
        'Save की तुलना, lists को जोड़ना और एक bookmark खुद लिखें।',
        'Save ನ ಹೋಲಿಕೆ, lists ಜೋಡಣೆ ಮತ್ತು bookmark ಅನ್ನು ನೀವೇ ಬರೆಯಿರಿ.',
        'Save ର ତୁଳନା, list ଯୋଡ଼ିବା ଓ bookmark ନିଜେ ଲେଖନ୍ତୁ।',
        'اكتب بنفسك مقارنة الحفظ وضم القوائم والعلامة.',
        'Schreibe den Vergleich von save, das Zusammenfügen von Listen und ein Lesezeichen selbst.'),
]

QUIZ = spread([
    quiz('e', 'What does an entity class describe?', ['A table and its columns', 'The body of a request', 'The answer for the client', 'A connection to the database'], 0, 'One of three descriptions.', 'The body and the answer have schemas of their own. If you use one class for all three, a new column leaks out or a stranger can set it.'),
    quiz('e', 'A page loads 30 orders and then the items of each order in a loop. How many queries are sent?', ['31', '30', '2', '1'], 0, 'One for the list, and then.', 'One query for the list and one for each order. That is the N+1 problem. With a join it would be 1, and with an IN query 2.'),
    quiz('e', 'What should you do with a generated migration before you run it?', ['Read every line', 'Run it at once, it is generated', 'Delete the down method', 'Rename it'], 0, 'A draft from a new colleague.', 'The tool only compares. In this chapter it wanted to drop a rule for the price that the entity did not know.'),
    quiz('m', 'You load a dish, change nothing and call <code>save(dish)</code>. What is sent to Postgres?', ['One SELECT', 'Nothing', 'An UPDATE with all columns', 'A DELETE and an INSERT'], 0, 'How can it know that nothing has changed?', 'TypeORM reads the row to compare. It finds no difference and sends no UPDATE. The question itself is still a trip.'),
    quiz('m', 'Inside <code>db.transaction(async tx => ...)</code> you call <code>this.orders.save(order)</code>. Then the next step fails. What happens to the order?', ['It stays in the table', 'It is rolled back', 'It is locked', 'TypeORM throws an error at the save'], 0, 'On which telephone was it?', 'The injected repository uses another connection, and there the insert is final at once. No error points to it. Use tx.getRepository(Order).'),
    quiz('m', 'Why does the condition for keyset paging use the id as well as the time?', ['Several rows can have the same time', 'The id makes the query faster', 'Postgres needs two columns in an index', 'The time cannot be compared'], 0, 'A bookmark must point to one place.', 'With the time alone, rows that share the last time are lost or shown twice. The id decides between them.'),
    quiz('m', 'Page 5,000 with 20 rows each is read with OFFSET and a fitting index. How many rows does Postgres read?', ['100,000', '20', '5,000', 'All rows of the table'], 0, 'Everything before it, too.', 'It reads and throws away 99,980 rows and then takes 20. The index gives the order, but it cannot jump to a number.'),
    quiz('m', 'A class has <code>@VersionColumn()</code>. Two people load a row and both call <code>save</code>. What happens?', ['The second save overwrites the first without an error', 'The second save fails', 'Both changes are merged', 'The row is locked'], 0, 'What did the output show?', 'The decorator counts and does not compare. In the run the number even went back. A condition version = :seen in the UPDATE is needed.'),
    quiz('h', 'An order has 20 items and 10 payments. Both lists are loaded in one join. How many rows come back for one order?', ['200', '30', '20', '2'], 0, 'Every item meets every payment.', 'A join of two independent lists multiplies them. Take a separate query for the second list. 30 would be the number of facts.'),
    quiz('h', 'Under load everything hangs, and Postgres reports many connections that are idle in a transaction. The code uses injected repositories inside transactions. Why does it hang?', ['Each transaction holds one connection and waits for a second one', 'Postgres is too slow', 'The index is missing', 'The version column blocks'], 0, 'Count the connections in the pool.', 'When all connections are held by transactions that each want one more, nobody can go on. A larger pool only moves the limit. One manager needs one connection.'),
    quiz('h', 'You want to rename a column without errors during a deployment. What comes first?', ['Add the new column beside the old one', 'Rename it in one migration', 'Drop the old column', 'Stop the old version'], 0, 'The old code is still running.', 'The old version asks for the old name until its last process ends. Add, write both, copy, read the new one, and drop later. A rename in one step breaks the old code.'),
    quiz('x', 'Inside a transaction function you catch an error from the database, log it and return <code>null</code>. What does TypeORM do?', ['It tries to commit, because the promise was fulfilled', 'It rolls back, because there was an error', 'It repeats the function', 'It keeps the connection for ever'], 0, 'What does it look at?', 'It only sees whether your promise is fulfilled. In Postgres the failed transaction then cannot be committed and is rolled back, but your caller gets null and believes that all is well. Throw the error again.'),
    quiz('x', 'Which statement about N+1 is right?', ['A list of slow queries does not show it, because each query is fast', 'It only happens with TypeORM', 'An index removes it', 'It disappears with a larger pool'], 0, 'What is slow, one query or all of them together?', 'Each query takes a millisecond, and the sum is the problem. You find it by counting. An index makes each trip shorter, and the number of trips stays.'),
])

CALC = [
    calc('e', 'A page shows 40 orders. The items of each order are loaded in a loop. How many queries are sent?', '41', 'The list is one query too.', ['<span class="eq">1 + 40 = 41</span>']),
    calc('e', 'One trip to the database takes 2 ms. How many milliseconds do these 41 queries spend on trips when they run one after another?', '82', 'Multiply.', ['<span class="eq">41 × 2 = 82</span>']),
    calc('m', 'Pages have 25 rows. How many rows does Postgres read for page 200 with OFFSET?', '5000', 'All rows before it and the page itself.', ['<span class="eq">199 × 25 = 4975</span> rows are thrown away.', '<span class="eq">4975 + 25 = 5000</span>']),
    calc('m', 'An order has 8 items and 5 payments. A page loads 50 orders with both lists in one join. How many rows travel?', '2000', 'Multiply the lists for one order first.', ['<span class="eq">8 × 5 = 40</span>', '<span class="eq">50 × 40 = 2000</span>']),
    calc('h', 'The same page loads orders, items and payments with three separate queries. How many rows travel now?', '700', 'Add instead of multiplying.', ['<span class="eq">50 + 50 × 8 + 50 × 5</span>', '<span class="eq">50 + 400 + 250 = 700</span>']),
    calc('h', 'A dish costs 100. Asha adds 10 and Ravi adds 5. Both loaded the price before the other one saved, and both write the whole new price. Ravi is last. How many rupees are missing compared with the right result?', '10', 'What did Ravi write?', ['Ravi writes <span class="eq">100 + 5 = 105</span>', 'Right would be <span class="eq">100 + 10 + 5 = 115</span>', '<span class="eq">115 − 105 = 10</span>']),
    calc('x', 'A pool has 10 connections. Each request holds one in a transaction and needs a second one for a moment. What is the largest number of requests that can be inside at the same time so that at least one can still finish?', '9', 'One connection has to stay free.', ['With 10 requests all 10 connections are held, and nobody gets a second one.', 'With 9 requests one connection is free, and they can use it one after another.']),
]

EX = [
    ex('changes', 'e', 'What has changed', '<p>Write <code>changes(row, object)</code>. It returns an object with the fields of <code>object</code> whose value differs from the row. Fields that are missing in <code>object</code> count as unchanged. If nothing differs, return <code>null</code>, so that no UPDATE is sent.</p>',
       'function changes(row, object) {\n  \n}\n',
       [('changes({ id: 1, name: "Idli", price: 60 }, { id: 1, name: "Idli", price: 65 })', {'price': 65}), ('changes({ id: 1, price: 60 }, { id: 1, price: 60 })', None), ('changes({ id: 1, name: "Idli", price: 60 }, { price: 70 })', {'price': 70})],
       'function changes(row, object) {\n  const diff = Object.entries(object).filter(([key, value]) => row[key] !== value);\n  return diff.length ? Object.fromEntries(diff) : null;\n}',
       hint='Go over the fields of the object and keep those that differ.', why='This is the reason for the hidden SELECT in save.'),
    ex('stitch', 'm', 'Put the lists together', '<p>You have loaded orders with one query and all their items with a second one. Write <code>stitch(orders, items)</code>. It returns the orders in the same order, each with a list <code>items</code>. An order without items gets an empty list. Go over each list only once.</p>',
       'function stitch(orders, items) {\n  \n}\n',
       [('stitch([{ id: 1 }, { id: 2 }], [{ orderId: 2, dish: "Idli" }, { orderId: 2, dish: "Vada" }])', [{'id': 1, 'items': []}, {'id': 2, 'items': [{'orderId': 2, 'dish': 'Idli'}, {'orderId': 2, 'dish': 'Vada'}]}]), ('stitch([], [])', [])],
       'function stitch(orders, items) {\n  const byOrder = Map.groupBy(items, item => item.orderId);\n  return orders.map(order => ({ ...order, items: byOrder.get(order.id) ?? [] }));\n}',
       hint='First sort the items into a Map with the order id as the key.', why='Two queries and one Map replace fifty trips.'),
    ex('book', 'h', 'The page after the bookmark', '<p>Write <code>pageAfter(rows, last, size)</code>. The rows are sorted by <code>at</code> and then by <code>id</code>, both from high to low. <code>last</code> is <code>{ at, id }</code> or <code>null</code> for the first page. Return <code>{ rows, next }</code>. <code>next</code> is <code>{ at, id }</code> of the last row if there are more rows, and <code>null</code> if this was the end.</p>',
       'function pageAfter(rows, last, size) {\n  \n}\n',
       [('pageAfter([{ at: 5, id: 4 }, { at: 5, id: 3 }, { at: 5, id: 2 }, { at: 4, id: 1 }], null, 2)', {'rows': [{'at': 5, 'id': 4}, {'at': 5, 'id': 3}], 'next': {'at': 5, 'id': 3}}),
        ('pageAfter([{ at: 5, id: 4 }, { at: 5, id: 3 }, { at: 5, id: 2 }, { at: 4, id: 1 }], { at: 5, id: 3 }, 2)', {'rows': [{'at': 5, 'id': 2}, {'at': 4, 'id': 1}], 'next': None}),
        ('pageAfter([], null, 2)', {'rows': [], 'next': None})],
       'function pageAfter(rows, last, size) {\n  const rest = last ? rows.filter(r => r.at < last.at || (r.at === last.at && r.id < last.id)) : rows;\n  const page = rest.slice(0, size), end = page.at(-1);\n  return { rows: page, next: rest.length > size ? { at: end.at, id: end.id } : null };\n}',
       hint='A row comes after the bookmark if its time is smaller, or if the time is equal and the id is smaller.', why='In a real query you would ask for one row more than the page needs, to know if there is a next page.'),
    ex('claim', 'x', 'Save only if nobody was faster', '<p>Write <code>saveIfFresh(table, id, seen, changes)</code>. <code>table</code> is a Map from id to row. If the row is missing, return 404. If its <code>version</code> is not <code>seen</code>, change nothing and return 409. Else store a new row with the changes and a version that is one higher, and return 200. The changes may hold a wrong <code>version</code> or another <code>id</code>, and these must be ignored.</p>',
       'function saveIfFresh(table, id, seen, changes) {\n  \n}\n',
       [('(() => { const t = new Map([[1, { id: 1, price: 100, version: 1 }]]); return [saveIfFresh(t, 1, 1, { price: 110 }), saveIfFresh(t, 1, 1, { price: 105 }), t.get(1)]; })()', [200, 409, {'id': 1, 'price': 110, 'version': 2}]),
        ('saveIfFresh(new Map(), 9, 1, {})', 404),
        ('(() => { const t = new Map([[1, { id: 1, price: 100, version: 3 }]]); saveIfFresh(t, 1, 3, { id: 8, version: 1, price: 90 }); return t.get(1); })()', {'id': 1, 'price': 90, 'version': 4})],
       'function saveIfFresh(table, id, seen, changes) {\n  const row = table.get(id);\n  if (!row) return 404;\n  if (row.version !== seen) return 409;\n  table.set(id, { ...row, ...changes, id, version: seen + 1 });\n  return 200;\n}',
       hint='Lay the changes over the row first and set the id and the version last.', why='The last test is the strange result from the lesson, where an old object set the version back.'),
]

T = {
    'slug': 'nest-data', 'title': 'NestJS with Postgres: TypeORM and Drizzle, migrations, N+1, transactions and locking', 'short': 'NestJS with Postgres', 'emoji': '🗄️',
    'module': MODULE, 'minutes': 75, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz2.js'], 'added': '2026-12-25',
    'lead': 'So far the menu lived in an array and was forgotten at every restart. This chapter gives it real tables in Postgres, first with TypeORM and at the end with Drizzle. A mapper is comfortable, and it does a lot that you do not see. So every lesson reads the SQL that was really sent. You will see a start that empties two columns, a generated migration that removes a rule, a transaction that forgets half of its work, and a version number that goes backwards.',
    'desc': 'NestJS 12 with PostgreSQL: @nestjs/typeorm with entities and repositories, what save sends, why synchronize loses data, writing, generating and checking migrations, relations and the N+1 problem with measured query counts, transactions with the right EntityManager, optimistic and pessimistic locking and the truth about @VersionColumn, OFFSET against keyset pagination with explain analyze, and Drizzle as a provider.',
    'summary': 'A menu in a real table with the SQL log, a start with synchronize that loses prices and notes, a generated migration that drops a check, fifty orders in 51, 5 and 1 queries, a transaction on the wrong connection, two people and one row, page 5,000 by number and by bookmark, the same menu with Drizzle, a test for forgotten migrations and one transaction over two services.',
    'keywords': ['NestJS', 'TypeORM', 'Drizzle', 'PostgreSQL', 'migrations', 'N+1 problem', 'transaction', 'optimistic locking', 'pessimistic locking', 'keyset pagination', 'repository', 'entity', 'synchronize', 'VersionColumn'],
    'qa_intro': 'Data mistakes are quiet. The parts on relations, transactions and two people with one row show how to make them visible, by counting queries, by letting the second step fail and by saving from two browsers.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
