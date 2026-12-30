// 4.3 Consistency: what readers may expect
// Program "session" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node session.js (Node.js 22 or newer).

// Two copies that lag. A small token in the hand of the user turns "some day" into a promise.
class Copy {
  log = [];                          // the times of all writes

  constructor(name, lag) {
    this.name = name;
    this.lag = lag;
  }

  version(now) {
    return this.log.filter(written => written + this.lag <= now).length;
  }
}

const fast = new Copy("fast", 10), slow = new Copy("slow", 80);

function write(now) {
  for (const c of [fast, slow]) c.log.push(now);
  return fast.log.length;                      // the number of this write
}

function run(withToken) {
  fast.log = [];
  slow.log = [];
  let token = 0;
  const out = [];
  const steps = [[0, "write"], [20, fast], [30, slow], [50, "write"], [70, slow], [150, slow]];
  for (const [start, what] of steps) {
    if (what === "write") {
      token = Math.max(token, write(start));
      out.push(`${start}: write ${fast.log.length}`);
      continue;
    }
    let now = start;
    while (withToken && what.version(now) < token) {
      now += 1;                                // this copy is too old for me, wait
    }
    const v = what.version(now);
    token = Math.max(token, v);
    out.push(`${start}: ${what.name} says ${v}` + (now > start ? ` after ${now - start}` : ""));
  }
  return out;
}

console.log("without:", run(false).join("   "));
console.log("token:  ", run(true).join("   "));
