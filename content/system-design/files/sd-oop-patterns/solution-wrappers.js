// 8.13 Object oriented design and patterns
// Assignment: Put the wrappers on in the given order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-wrappers.js (Node.js 22 or newer).

// A service takes a key and returns a value or throws an error.
function wrap(service, names, log) {
  const makers = {
    log: (inner) => (key) => {
      log.push(key);
      return inner(key);
    },
    cache: (inner) => {
      const kept = new Map();
      return (key) => {
        if (!kept.has(key)) kept.set(key, inner(key));
        return kept.get(key);
      };
    },
    retry: (inner) => (key) => {
      for (let n = 1; ; n++) {
        try {
          return inner(key);
        } catch (e) {
          if (n === 3) throw e;
        }
      }
    },
  };
  for (const name of [...names].reverse()) service = makers[name](service);
  return service;
}

function trial(names, failures, keys) {
  let calls = 0;
  const log = [];
  const service = (key) => {
    calls += 1;
    if (calls <= failures) throw new Error("no answer");
    return key.toUpperCase();
  };
  const f = wrap(service, names, log);
  const answers = keys.map((key) => {
    try {
      return f(key);
    } catch {
      return "error";
    }
  });
  return [answers, log, calls];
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
  await bbCheck("trial([\"log\", \"cache\", \"retry\"], 2, [\"a\", \"a\", \"b\"])", "[[\"A\",\"A\",\"B\"],[\"a\",\"a\",\"b\"],4]", () => trial(["log", "cache", "retry"], 2, ["a", "a", "b"]));
  await bbCheck("trial([\"cache\", \"retry\", \"log\"], 2, [\"a\", \"a\", \"b\"])", "[[\"A\",\"A\",\"B\"],[\"a\",\"a\",\"a\",\"b\"],4]", () => trial(["cache", "retry", "log"], 2, ["a", "a", "b"]));
  await bbCheck("trial([\"cache\", \"log\"], 1, [\"a\", \"a\", \"a\"])", "[[\"error\",\"A\",\"A\"],[\"a\",\"a\"],2]", () => trial(["cache", "log"], 1, ["a", "a", "a"]));
  await bbCheck("trial([\"retry\"], 5, [\"a\", \"a\"])", "[[\"error\",\"A\"],[],6]", () => trial(["retry"], 5, ["a", "a"]));
}
bbMain();
