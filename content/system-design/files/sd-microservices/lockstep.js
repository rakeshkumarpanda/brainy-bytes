// 6.8 Monolith to microservices and back
// Program "lockstep" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node lockstep.js (Node.js 22 or newer).

// Who has to be released together? The history of releases knows it better than any drawing.
const releases = [                       // the services that went out on the same day for the same wish
  ["orders", "customers", "mail"], ["orders", "customers"], ["catalogue"], ["orders", "customers", "stock"],
  ["catalogue"], ["stock"], ["orders", "customers"], ["catalogue"], ["mail"], ["orders", "customers"],
];
const alone = new Map();
const times = new Map();
const pairs = new Map();

function add(counter, key, n = 1) {
  counter.set(key, (counter.get(key) ?? 0) + n);
}

for (const release of releases) {
  for (const s of release) {
    add(times, s);
    add(alone, s, release.length === 1 ? 1 : 0);
  }
  const names = release.toSorted();
  names.forEach((a, i) => names.slice(i + 1).forEach((b) => add(pairs, `${a} + ${b}`)));
}

for (const [s, n] of [...times].sort()) {
  console.log(`${s.padEnd(10)} released ${n} times, alone ${alone.get(s)} times`);
}
for (const [pair, n] of [...pairs].sort((x, y) => y[1] - x[1]).slice(0, 3)) {
  const [a, b] = pair.split(" + ").map((s) => times.get(s) ?? 0);
  const share = n / (a + b - n);
  console.log(`${pair}: together ${n} times, ${(100 * share).toFixed(0)}% of all releases of either`);
}
