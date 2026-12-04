// life-order.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run life-order.js
console.log(`init code (__VU=${__VU})`);

export const options = { vus: 2, iterations: 4 };

export function setup() {
  console.log('setup, once');
  return { started: Date.now() };
}

export default function (data) {
  console.log(`VU ${__VU}, iteration ${__ITER}`);
}

export function teardown(data) {
  console.log(`teardown, once, ${Date.now() - data.started} ms after setup`);
}
