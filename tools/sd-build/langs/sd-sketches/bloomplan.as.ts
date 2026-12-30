//== starter
function plan(keys: number, error: number): [number, number] {
  // your code here
  return [0, 0];
}

function alarms(m: number, k: number, keys: number): number {
  // your code here
  return 0;
}

function tooFull(m: number, k: number, keys: number, limit: number): number {
  // your code here
  return 0;
}
//== solution
function plan(keys: number, error: number): [number, number] {
  const m = Math.ceil(-keys * Math.log(error) / Math.LN2 ** 2);
  return [m, Math.max(1, Math.round(m / keys * Math.LN2))];
}

function alarms(m: number, k: number, keys: number): number {
  const share = (1 - Math.exp(-k * keys / m)) ** k;
  return Math.round(share * 10_000) / 10_000;
}

function tooFull(m: number, k: number, keys: number, limit: number): number {
  let n = keys;
  while (alarms(m, k, n) <= limit) n += keys;
  return n;
}
//== tests
plan(1000, 0.01)
plan(1000, 0.9)[1]
alarms(10000, 7, 1000)
alarms(16, 2, 3)
tooFull(9586, 7, 1000, 0.1)
tooFull(9586, 7, 1000, 0.5)
