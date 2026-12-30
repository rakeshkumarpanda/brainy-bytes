// 4.4 Consensus, leases and coordination
// Assignment: A storage with a fence for each file. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-fences.ts (Node.js 22.18 or newer).

class Storage {
  private text = new Map<string, string>();
  private highest = new Map<string, number>();

  private seen(file: string, token: number): boolean {
    if (token < (this.highest.get(file) ?? 0)) return false;
    this.highest.set(file, token);
    return true;
  }

  write(file: string, token: number, text: string): string {
    if (!this.seen(file, token)) return "too old";
    this.text.set(file, text);
    return "ok";
  }

  read(file: string, token: number): string | null {
    return this.seen(file, token) ? this.text.get(file) ?? null : "too old";
  }
}

type Call = ["write", string, number, string] | ["read", string, number];

function play(calls: Call[]): (string | null)[] {
  const s = new Storage();
  return calls.map(call => call[0] === "write" ? s.write(call[1], call[2], call[3]) : s.read(call[1], call[2]));
}

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("play([[\"write\", \"a\", 33, \"x\"], [\"write\", \"a\", 34, \"y\"], [\"write\", \"a\", 33, \"z\"], [\"read\", \"a\", 34]])", "[\"ok\",\"ok\",\"too old\",\"y\"]", () => play([["write", "a", 33, "x"], ["write", "a", 34, "y"], ["write", "a", 33, "z"], ["read", "a", 34]]));
  await bbCheck("play([[\"write\", \"a\", 33, \"x\"], [\"read\", \"a\", 34], [\"write\", \"a\", 33, \"late\"]])", "[\"ok\",\"x\",\"too old\"]", () => play([["write", "a", 33, "x"], ["read", "a", 34], ["write", "a", 33, "late"]]));
  await bbCheck("play([[\"write\", \"a\", 34, \"x\"], [\"write\", \"b\", 33, \"y\"]])", "[\"ok\",\"ok\"]", () => play([["write", "a", 34, "x"], ["write", "b", 33, "y"]]));
  await bbCheck("play([[\"write\", \"a\", 34, \"x\"], [\"write\", \"a\", 34, \"y\"], [\"read\", \"a\", 33]])", "[\"ok\",\"ok\",\"too old\"]", () => play([["write", "a", 34, "x"], ["write", "a", 34, "y"], ["read", "a", 33]]));
  await bbCheck("play([[\"read\", \"c\", 5], [\"write\", \"c\", 4, \"x\"], [\"write\", \"c\", 5, \"y\"]])", "[null,\"too old\",\"ok\"]", () => play([["read", "c", 5], ["write", "c", 4, "x"], ["write", "c", 5, "y"]]));
}
bbMain();
