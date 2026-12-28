// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: Who has a green dot?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-online.ts (Node.js 22.18 or newer).

type Sign = [second: number, person: string, device: string];

function online(signs: Sign[], now: number, patience: number): [string, number][] {
  const last = new Map<string, Map<string, number>>();         // person -> device -> last sign
  for (const [second, person, device] of signs) {
    if (second > now) continue;
    const devices = last.get(person) ?? new Map<string, number>();
    devices.set(device, Math.max(second, devices.get(device) ?? second));
    last.set(person, devices);
  }
  const result: [string, number][] = [];
  for (const person of [...last.keys()].sort()) {
    const there = [...last.get(person)!.values()].filter((second) => now - second < patience).length;
    if (there > 0) result.push([person, there]);
  }
  return result;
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
  await bbCheck("online([[0, \"asha\", \"phone\"], [5, \"asha\", \"laptop\"], [5, \"ben\", \"phone\"]], 10, 25)", "[[\"asha\",2],[\"ben\",1]]", () => online([[0, "asha", "phone"], [5, "asha", "laptop"], [5, "ben", "phone"]], 10, 25));
  await bbCheck("online([[0, \"asha\", \"phone\"], [20, \"asha\", \"laptop\"], [5, \"ben\", \"phone\"]], 30, 25)", "[[\"asha\",1]]", () => online([[0, "asha", "phone"], [20, "asha", "laptop"], [5, "ben", "phone"]], 30, 25));
  await bbCheck("online([[20, \"ben\", \"phone\"], [0, \"ben\", \"phone\"]], 30, 25)", "[[\"ben\",1]]", () => online([[20, "ben", "phone"], [0, "ben", "phone"]], 30, 25));
  await bbCheck("online([[50, \"ben\", \"phone\"]], 30, 25)", "[]", () => online([[50, "ben", "phone"]], 30, 25));
  await bbCheck("online([], 30, 25)", "[]", () => online([], 30, 25));
}
bbMain();
