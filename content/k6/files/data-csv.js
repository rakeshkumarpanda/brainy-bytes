// data-csv.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run data-csv.js
import http from 'k6/http';
import { open } from 'k6/experimental/fs';
import csv from 'k6/experimental/csv';
import exec from 'k6/execution';

const file = await open('orders.csv');
const rows = await csv.parse(file, { asObjects: true });

export const options = { vus: 2, iterations: 4 };

export default function () {
  const row = rows[exec.scenario.iterationInTest % rows.length];
  const login = http.post('http://localhost:3333/api/login', JSON.stringify(row), { headers: { 'Content-Type': 'application/json' } });
  const dish = http.get(`http://localhost:3333/api/menu/${row.dish}`);
  console.log(`iteration ${exec.scenario.iterationInTest}: ${login.json('user')} looks at ${dish.json('name')}`);
}
