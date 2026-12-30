// 6.9 Testing distributed systems
// Program "fake" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node fake.ts (Node.js 22.18 or newer).

// The same small test against a stand-in that we wrote ourselves, and against a real database.
import { DatabaseSync } from "node:sqlite";

interface Store {
  add(email: string): void;
  count(): number;
}

class FakeStore implements Store {                 // quick, polite, and only as clever as we were
  rows: string[] = [];

  add(email: string): void {
    this.rows.push(email);
  }

  count(): number {
    return this.rows.length;
  }
}

class SqlStore implements Store {
  db = new DatabaseSync(":memory:");

  constructor() {
    this.db.exec("create table users (email text unique)");
  }

  add(email: string): void {
    this.db.prepare("insert into users values (?)").run(email);
  }

  count(): number {
    return Number(this.db.prepare("select count(*) as n from users").get()?.n);
  }
}

function register(store: Store, email: string): string {      // the code that we want to test
  store.add(email.trim());
  return "welcome";
}

function check(store: Store): [string[], number] {
  const results: string[] = [];
  for (const email of ["rao@mail.example", " lee@mail.example ", "rao@mail.example"]) {
    try {
      results.push(register(store, email));
    } catch (error) {
      results.push(`crashed: ${(error as Error).message}`);
    }
  }
  return [results, store.count()];
}

for (const Kind of [FakeStore, SqlStore]) {
  const [results, count] = check(new Kind());
  console.log(`${Kind.name}\n   ${JSON.stringify(results)}\n   ${count}`);
}
