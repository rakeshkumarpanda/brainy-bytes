// life-open.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run life-open.js
const dishes = JSON.parse(open('./dishes.json'));

export const options = { iterations: 1 };

export default function () {
  console.log(`${dishes.length} dishes to test, first is ${dishes[0]}`);
}
