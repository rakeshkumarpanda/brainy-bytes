// 3.5 Replication
// Assignment: A reader that never goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-marker.js (Node.js 22 or newer).

function choose(marker, copies, primary) {
  let best = null;
  for (const copy of copies) {
    if (copy.lsn >= marker && (best === null || copy.lagMs < best.lagMs)) best = copy;
  }
  return (best ?? primary).name;
}

function session(events, copies, primary) {
  const position = new Map([...copies, primary].map(s => [s.name, s.lsn]));
  let marker = 0;
  const answers = [];
  for (const event of events) {
    if (event[0] === "write") {
      marker = Math.max(marker, event[1]);
    } else {
      const name = choose(marker, copies, primary);
      marker = Math.max(marker, position.get(name));
      answers.push(name);
    }
  }
  return answers;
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
  await bbCheck("choose(100, [{ name: \"a\", lsn: 90, lagMs: 1 }, { name: \"b\", lsn: 120, lagMs: 5 }], { name: \"p\", lsn: 130, lagMs: 2 })", "\"b\"", () => choose(100, [{ name: "a", lsn: 90, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 }));
  await bbCheck("choose(125, [{ name: \"a\", lsn: 90, lagMs: 1 }, { name: \"b\", lsn: 120, lagMs: 5 }], { name: \"p\", lsn: 130, lagMs: 2 })", "\"p\"", () => choose(125, [{ name: "a", lsn: 90, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 }));
  await bbCheck("choose(0, [{ name: \"a\", lsn: 90, lagMs: 5 }, { name: \"b\", lsn: 120, lagMs: 5 }], { name: \"p\", lsn: 130, lagMs: 2 })", "\"a\"", () => choose(0, [{ name: "a", lsn: 90, lagMs: 5 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 }));
  await bbCheck("session([[\"read\"], [\"write\", 110], [\"read\"], [\"write\", 130], [\"read\"]], [{ name: \"a\", lsn: 90, lagMs: 1 }, { name: \"b\", lsn: 120, lagMs: 5 }], { name: \"p\", lsn: 130, lagMs: 2 })", "[\"a\",\"b\",\"p\"]", () => session([["read"], ["write", 110], ["read"], ["write", 130], ["read"]], [{ name: "a", lsn: 90, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 }));
  await bbCheck("session([[\"write\", 100], [\"read\"], [\"read\"]], [{ name: \"a\", lsn: 99, lagMs: 1 }, { name: \"b\", lsn: 120, lagMs: 9 }, { name: \"c\", lsn: 100, lagMs: 9 }], { name: \"p\", lsn: 130, lagMs: 2 })", "[\"b\",\"b\"]", () => session([["write", 100], ["read"], ["read"]], [{ name: "a", lsn: 99, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 9 }, { name: "c", lsn: 100, lagMs: 9 }], { name: "p", lsn: 130, lagMs: 2 }));
}
bbMain();
