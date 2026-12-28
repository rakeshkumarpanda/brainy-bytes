// 8.13 Object oriented design and patterns
// Program "wrap" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node wrap.ts (Node.js 22.18 or newer).

// Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.
interface Menus {
  get(day: string): string;
}

class ConnectionError extends Error {}

class MenuService implements Menus {
  failures: number;
  calls = 0;
  constructor(failures: number) { this.failures = failures; }

  get(day: string): string {
    this.calls += 1;
    if (this.failures > 0) {
      this.failures -= 1;
      throw new ConnectionError("no answer");
    }
    return `menu of ${day}`;
  }
}

class Log implements Menus {
  inner: Menus;
  lines: string[] = [];
  constructor(inner: Menus) { this.inner = inner; }

  get(day: string): string {
    this.lines.push(day);
    return this.inner.get(day);
  }
}

class Cache implements Menus {
  inner: Menus;
  kept = new Map<string, string>();
  constructor(inner: Menus) { this.inner = inner; }

  get(day: string): string {
    const known = this.kept.get(day);
    if (known !== undefined) return known;
    const menu = this.inner.get(day);
    this.kept.set(day, menu);
    return menu;
  }
}

class Retry implements Menus {
  inner: Menus;
  times: number;
  constructor(inner: Menus, times = 3) { this.inner = inner; this.times = times; }

  get(day: string): string {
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
