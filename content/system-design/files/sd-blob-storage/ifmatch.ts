// 2.4 Object and blob storage
// Program "ifmatch" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ifmatch.ts (Node.js 22.18 or newer).

// Two people edit the same object. Without a condition the later one silently wins.
import { createHash } from "node:crypto";

type Condition = { ifMatch?: string; ifNoneMatch?: "*" };

class Store {
  readonly data = new Map<string, string>();

  get(key: string): { body: string; tag: string } {
    const body = this.data.get(key)!;
    return { body, tag: createHash("md5").update(body).digest("hex").slice(0, 6) };
  }

  put(key: string, body: string, { ifMatch, ifNoneMatch }: Condition = {}): number {
    if (ifNoneMatch === "*" && this.data.has(key)) return 412;
    if (ifMatch && this.get(key).tag !== ifMatch) return 412;    // precondition failed: somebody was faster
    this.data.set(key, body);
    return 200;
  }
}

function bothEdit(careful: boolean): void {
  const store = new Store();
  store.put("list", "milk");
  const asha = store.get("list");
  let ben = store.get("list");
  const first = store.put("list", asha.body + ", eggs", careful ? { ifMatch: asha.tag } : {});
  let second = store.put("list", ben.body + ", rice", careful ? { ifMatch: ben.tag } : {});
  console.log("  Asha", first, " Ben", second);
  while (second === 412) {                               // read again, change again, try again
    ben = store.get("list");
    second = store.put("list", ben.body + ", rice", { ifMatch: ben.tag });
    console.log("  Ben tries again:", second);
  }
  console.log("  the list:", store.get("list").body);
}

console.log("no condition");
bothEdit(false);
console.log("only if nobody changed it");
bothEdit(true);
const s = new Store();
console.log("create if new:", s.put("job-7.lock", "worker 1", { ifNoneMatch: "*" }), s.put("job-7.lock", "worker 2", { ifNoneMatch: "*" }));
