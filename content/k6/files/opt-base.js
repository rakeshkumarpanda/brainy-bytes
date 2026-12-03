// opt-base.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run opt-base.js
import http from 'k6/http';

const BASE = __ENV.BASE_URL || 'http://localhost:3333';
const VEG = __ENV.VEG_ONLY === 'true';

export const options = { iterations: 1 };

export default function () {
  const res = http.get(`${BASE}/api/menu${VEG ? '?veg=true' : ''}`);
  console.log(`testing ${BASE}, veg only ${VEG}, ${res.json('#')} dishes`);
}
