// 6.9 Testing distributed systems
// Program "flaky" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node flaky.ts (Node.js 22.18 or newer).

// Tests that fail now and then without a reason. How often is the whole run red although the code is right?

/** flaky: chance that a healthy test fails once. tries: a test may be repeated. */
function red(tests: number, flaky: number, tries = 1): number {
  return 1 - (1 - flaky ** tries) ** tests;
}

const percent = (share: number, width: number) => `${(100 * share).toFixed(1)}%`.padStart(width);

console.log("tests    0.15% flaky   1% flaky   1% with a second try");
for (const tests of [10, 100, 1000, 10_000]) {
  console.log(tests.toLocaleString("en-US").padStart(6), percent(red(tests, 0.0015), 12), percent(red(tests, 0.01), 10), percent(red(tests, 0.01, 2), 12));
}
