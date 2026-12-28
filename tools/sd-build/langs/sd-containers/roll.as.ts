//== starter
function nextStep(wanted: number, surge: number, missing: number, old: number, newReady: number, newStarting: number): [number, number] {
  // your code here
  return [0, 0];
}
//== solution
function nextStep(wanted: number, surge: number, missing: number, old: number, newReady: number, newStarting: number): [number, number] {
  const stop = Math.max(0, Math.min(old, old + newReady - (wanted - missing)));
  const left = old - stop;
  const fresh = newReady + newStarting;
  const start = Math.min(wanted - fresh, wanted + surge - left - fresh);
  return [stop, Math.max(0, start)];
}
//== tests
nextStep(4, 1, 0, 4, 0, 0)
nextStep(4, 1, 0, 4, 0, 1)
nextStep(4, 1, 0, 4, 1, 0)
nextStep(4, 0, 1, 4, 0, 0)
nextStep(4, 1, 0, 1, 4, 0)
