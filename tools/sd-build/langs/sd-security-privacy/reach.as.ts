//== starter
type Rights = Record<string, string[]>;

function reach(rights: Rights, start: string): string[] {
  // your code here
  return ["?"];
}
//== solution
type Rights = Record<string, string[]>;

function reach(rights: Rights, start: string): string[] {
  const seen = new Set([start]);
  for (const part of seen) {                          // a loop over a Set also visits what is added on the way
    for (const next of rights[part] ?? []) seen.add(next);
  }
  seen.delete(start);
  return [...seen].sort();
}
//== tests
reach({ web: ["orders"], orders: ["db", "queue"], queue: [], db: [], salaries: ["db"] }, "web")
reach({ web: [], orders: ["db"], db: [] }, "web")
reach({ a: ["b"], b: ["c"], c: ["a"] }, "a")
reach({ build: ["registry", "secrets"], secrets: ["db", "payments"] }, "build")
