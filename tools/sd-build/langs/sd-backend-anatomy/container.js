//@note The types of the parameters are gone when the program runs, so the container cannot read them. Each class names its needs in a static list. Angular and NestJS let a decorator write such a list.
// Dependency injection by hand and by a container of a few lines.
class Config {
  static needs = [];
  db = "db.internal";
}

class Pool {
  static needs = [Config];
  name;

  constructor(config) {
    this.name = "pool to " + config.db;
  }
}

class Clock {
  static needs = [];

  today() {
    return "Monday";
  }
}

class Orders {
  static needs = [Pool, Clock];
  pool;
  clock;

  constructor(pool, clock) {
    this.pool = pool;
    this.clock = clock;
  }

  place() {
    return `saved with ${this.pool.name} on ${this.clock.today()}`;
  }
}

// by hand: one place that builds everything
const byHand = new Orders(new Pool(new Config()), new Clock());
console.log("by hand  :", byHand.place());

// by a container: it reads the needs of each class and builds what is needed first
function get(part, ready) {
  if (!ready.has(part)) {
    ready.set(part, new part(...part.needs.map((need) => get(need, ready))));
    console.log("built    :", part.name, "from", part.needs.map((need) => need.name));
  }
  return ready.get(part);
}

console.log("container:", get(Orders, new Map()).place());

// in a test: the same class, handed a false clock
class Sunday {
  today() {
    return "Sunday";
  }
}

console.log("in a test:", new Orders(new Pool(new Config()), new Sunday()).place());
