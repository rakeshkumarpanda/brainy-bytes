// data-random.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run data-random.js
import http from 'k6/http';
import exec from 'k6/execution';

const words = ['dosa', 'wrap', 'thali', 'coffee', 'lassi'];

function randomInt(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

export const options = { vus: 2, iterations: 4 };

export default function () {
  const word = words[randomInt(0, words.length - 1)];
  const found = http.get(`http://localhost:3333/api/search?q=${word}`).json();
  const note = `vu${exec.vu.idInTest}-it${exec.vu.iterationInInstance}`;
  console.log(`searched "${word}", found ${found.length}, qty ${randomInt(1, 3)}, note ${note}`);
}
