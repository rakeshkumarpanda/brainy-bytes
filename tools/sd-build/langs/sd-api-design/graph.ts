//@note The library is graphql, the reference version of GraphQL. A resolver is a function in the object that a field returns. queueMicrotask runs flush after the code that is running now, so after every author of this round has asked.
// One GraphQL query on a real Postgres, first with the naive way to load authors, then with a DataLoader.
import { buildSchema, graphql, type ExecutionResult } from "graphql";
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE author (id int PRIMARY KEY, name text)");
await db.query("CREATE TABLE book (id int PRIMARY KEY, title text, author_id int REFERENCES author)");
await db.query("INSERT INTO author SELECT g, 'Author ' || g FROM generate_series(1, 20) g");
await db.query("INSERT INTO book SELECT g, 'Book ' || g, g % 20 + 1 FROM generate_series(1, 100) g");
const log: string[] = [];

async function ask<Row extends pg.QueryResultRow>(sql: string, ...args: unknown[]): Promise<Row[]> {
  log.push(sql);                                             // every query of this program goes through here
  return (await db.query<Row>(sql, args)).rows;
}

//@ The catalogue. An exclamation mark means that the value can never be missing.
const schema = buildSchema(`
  type Author { id: Int!  name: String! }
  type Book   { id: Int!  title: String!  author: Author  price: Int }
  type Query  { books(first: Int = 10): [Book!]! }
`);

type Author = { id: number; name: string };
type Context = { author?: (id: number) => Promise<Author | null> };

/** Collects the keys of one moment and loads them all with one call. */
class DataLoader<Value> {
  readonly loadMany: (keys: number[]) => Promise<Value[]>;
  waiting = new Map<number, (value: Promise<Value>) => void>();
  known = new Map<number, Promise<Value>>();

  constructor(loadMany: (keys: number[]) => Promise<Value[]>) {
    this.loadMany = loadMany;
  }

  load(key: number): Promise<Value> {
    let answer = this.known.get(key);
    if (!answer) {
      //@ Do not load now. Run flush as soon as everybody in this round has asked.
      if (this.waiting.size === 0) queueMicrotask(() => this.flush());
      //@ A place for the answer, handed out before the answer exists.
      const place = Promise.withResolvers<Value>();
      this.waiting.set(key, place.resolve);
      answer = place.promise;
      this.known.set(key, answer);
    }
    return answer;
  }

  flush(): void {
    const batch = [...this.waiting.entries()];
    this.waiting.clear();
    const values = this.loadMany(batch.map(([key]) => key));
    //@ Each waiting field gets its own value. If the query fails, every one of them gets the error.
    batch.forEach(([, resolve], i) => resolve(values.then((all) => all[i])));
  }
}

async function authorsById(ids: number[]): Promise<(Author | null)[]> {      // as many answers as keys, in the same order
  //@ One query for many keys.
  const rows = await ask<Author>("SELECT id, name FROM author WHERE id = ANY($1)", ids);
  const byId = new Map(rows.map((row) => [row.id, row]));
  //@ The answers must stand in the order of the keys, and a missing author is null.
  return ids.map((id) => byId.get(id) ?? null);
}

const root = {
  async books({ first }: { first: number }) {
    const rows = await ask<{ id: number; title: string; author_id: number }>("SELECT id, title, author_id FROM book ORDER BY id LIMIT $1", first);
    return rows.map((book) => ({
      id: book.id,
      title: book.title,
      //@ A resolver: it runs only when the query names this field.
      author: (args: object, context: Context) => context.author?.(book.author_id),
      price() {
        //@ The price of book 2 cannot be found.
        if (book.id === 2) throw new Error("the price service is down");
        return 100 + book.id;
      },
    }));
  },
};

async function show(name: string, source: string, contextValue: Context): Promise<ExecutionResult> {
  log.length = 0;
  const result = await graphql({ schema, source, rootValue: root, contextValue });
  console.log(`${name}: ${log.length} queries at the database`);
  return result;
}

const oneByOne = async (id: number) => (await authorsById([id]))[0];
function batched() {
  const loader = new DataLoader(authorsById);
  return (id: number) => loader.load(id);
}

const LIST = "{ books(first: 50) { title author { name } } }";
await show("one by one", LIST, { author: oneByOne });
await show("DataLoader", LIST, { author: batched() });
await show("titles only", "{ books(first: 50) { title } }", {});
console.log(log.at(-1));
console.log();
const half = await show("small query", "{ books(first: 2) { title price author { name } } }", { author: batched() });
console.log(JSON.stringify(half.data));
console.log("errors:", half.errors?.map((error) => [error.message, error.path]));
const wrong = await show("wrong field", "{ books { colour } }", {});
console.log("errors:", wrong.errors?.[0].message, "| data:", wrong.data ?? null);
await db.end();
