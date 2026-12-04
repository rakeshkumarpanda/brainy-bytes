// proj-run.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run proj-run.js
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';
import secrets from 'k6/secrets';
import { login, browseMenu, whoAmI } from '../lib/cafe.js';
import { workloads, slo } from '../lib/workloads.js';

const users = new SharedArray('users', () => JSON.parse(open('../data/users.json')));
const profile = __ENV.PROFILE || 'smoke';

export const options = {
  scenarios: { order: workloads[profile] },
  thresholds: slo,
  tags: { profile },
};

export default async function () {
  const user = users[exec.scenario.iterationInTest % users.length];
  const token = login(user.username, await secrets.get('password'));
  browseMenu();
  whoAmI(token);
}
