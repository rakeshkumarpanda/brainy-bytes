// 8.13 Object oriented design and patterns
// Program "wrap" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node wrap.js (Node.js 22 or newer).

// Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.

class ConnectionError extends Error {}

class MenuService {
  calls = 0;
  constructor(failures) { this.failures = failures; }

  get(day) {
    this.calls += 1;
    if (this.failures > 0) {
      this.failures -= 1;
      throw new ConnectionError("no answer");
    }
    return `menu of ${day}`;
  }
}

class Log {
  lines = [];
  constructor(inner) { this.inner = inner; }

  get(day) {
    this.lines.push(day);
    return this.inner.get(day);
  }
}

class Cache {
  kept = new Map();
  constructor(inner) { this.inner = inner; }

  get(day) {
    const known = this.kept.get(day);
    if (known !== undefined) return known;
    const menu = this.inner.get(day);
    this.kept.set(day, menu);
    return menu;
  }
}

class Retry {
  constructor(inner, times = 3) { this.inner = inner; this.times = times; }

  get(day) {
    for (let n = 1; ; n++) {
      try {
        return this.inner.get(day);
      } catch (e) {
        if (!(e instanceof ConnectionError) || n === this.times) throw e;
      }
    }
  }
}

let service = new MenuService(2);
let log = new Log(new Cache(new Retry(service)));
console.log(log.get("Monday"), "/", log.get("Monday"));
console.log("log outside:", log.lines.length, "lines,", service.calls, "real calls");

service = new MenuService(2);
log = new Log(service);
const menu = new Cache(new Retry(log));
console.log(menu.get("Monday"), "/", menu.get("Monday"));
console.log("log inside: ", log.lines.length, "lines,", service.calls, "real calls");
