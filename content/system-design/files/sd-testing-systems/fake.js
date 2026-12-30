// 6.9 Testing distributed systems
// Program "fake" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node fake.js (Node.js 22 or newer).

// The same small test against a stand-in that we wrote ourselves, and against a real database.
import { DatabaseSync } from "node:sqlite";

class FakeStore {                 // quick, polite, and only as clever as we were
  rows = [];

  add(email) {
    this.rows.push(email);
  }

  count() {
    return this.rows.length;
  }
}

class SqlStore {
  db = new DatabaseSync(":memory:");

  constructor() {
    this.db.exec("create table users (email text unique)");
  }

  add(email) {
    this.db.prepare("insert into users values (?)").run(email);
  }

  count() {
    return Number(this.db.prepare("select count(*) as n from users").get()?.n);
  }
}

function register(store, email) {      // the code that we want to test
  store.add(email.trim());
  return "welcome";
}

function check(store) {
  const results = [];
  for (const email of ["rao@mail.example", " lee@mail.example ", "rao@mail.example"]) {
    try {
      results.push(register(store, email));
    } catch (error) {
      results.push(`crashed: ${error.message}`);
    }
  }
  return [results, store.count()];
}

for (const Kind of [FakeStore, SqlStore]) {
  const [results, count] = check(new Kind());
  console.log(`${Kind.name}\n   ${JSON.stringify(results)}\n   ${count}`);
}
