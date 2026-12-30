// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Who holds the same refresh token?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-reuse.js (Node.js 22 or newer).

function replay(events) {
  const family = new Map();               // token -> the login it goes back to
  const used = new Set(), dead = new Set();
  const out = [];
  for (const event of events) {
    if (event[0] === "login") {
      family.set(event[1], event[1]);
      continue;
    }
    const [, old, fresh] = event;
    const first = family.get(old);
    if (first === undefined) {
      out.push("unknown");
    } else if (dead.has(first)) {
      out.push("dead");
    } else if (used.has(old)) {
      dead.add(first);
      out.push("reuse");
    } else {
      used.add(old);
      family.set(fresh, first);
      out.push("ok");
    }
  }
  return out;
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("replay([[\"login\", \"a\"], [\"refresh\", \"a\", \"b\"], [\"refresh\", \"b\", \"c\"]])", "[\"ok\",\"ok\"]", () => replay([["login", "a"], ["refresh", "a", "b"], ["refresh", "b", "c"]]));
  await bbCheck("replay([[\"login\", \"a\"], [\"refresh\", \"a\", \"b\"], [\"refresh\", \"a\", \"x\"], [\"refresh\", \"b\", \"c\"]])", "[\"ok\",\"reuse\",\"dead\"]", () => replay([["login", "a"], ["refresh", "a", "b"], ["refresh", "a", "x"], ["refresh", "b", "c"]]));
  await bbCheck("replay([[\"login\", \"a\"], [\"login\", \"k\"], [\"refresh\", \"a\", \"b\"], [\"refresh\", \"a\", \"x\"], [\"refresh\", \"k\", \"l\"], [\"refresh\", \"x\", \"y\"]])", "[\"ok\",\"reuse\",\"ok\",\"unknown\"]", () => replay([["login", "a"], ["login", "k"], ["refresh", "a", "b"], ["refresh", "a", "x"], ["refresh", "k", "l"], ["refresh", "x", "y"]]));
  await bbCheck("replay([[\"refresh\", \"z\", \"q\"]])", "[\"unknown\"]", () => replay([["refresh", "z", "q"]]));
  await bbCheck("replay([])", "[]", () => replay([]));
}
bbMain();
