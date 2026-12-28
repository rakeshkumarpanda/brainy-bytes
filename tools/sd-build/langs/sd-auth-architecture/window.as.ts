//== starter
type Service = { exp: number; push?: number; cache?: [askedAt: number, seconds: number] };

function windows(services: Record<string, Service>, revokedAt: number): [seconds: number, name: string][] {
  // your code here
  return [[-1, "?"]];
}
//== solution
type Service = { exp: number; push?: number; cache?: [askedAt: number, seconds: number] };

function windows(services: Record<string, Service>, revokedAt: number): [seconds: number, name: string][] {
  const out = Object.entries(services).map(([name, { exp, push, cache }]): [number, string] => {
    const ends = [exp];
    if (push !== undefined) ends.push(push);
    if (cache) ends.push(cache[0] >= revokedAt ? revokedAt : cache[0] + cache[1]);
    return [Math.max(0, Math.min(...ends) - revokedAt), name];
  });
  return out.sort((a, b) => b[0] - a[0] || (a[1] < b[1] ? -1 : 1));
}
//== tests
windows({ orders: { exp: 600 }, mail: { exp: 600, push: 102 } }, 100)
windows({ a: { exp: 600, cache: [90, 30] }, b: { exp: 110, cache: [90, 30] } }, 100)
windows({ a: { exp: 600, cache: [100, 30] }, b: { exp: 50 } }, 100)
windows({ a: { exp: 600, cache: [20, 30] } }, 100)
windows({}, 5)
