//== starter
function buildOrder(needs: Record<string, string[]>): string[] | null {
  // your code here
  return ["?"];
}
//== solution
function buildOrder(needs: Record<string, string[]>): string[] | null {
  const left = new Set([...Object.keys(needs), ...Object.values(needs).flat()].sort());       // in alphabetical order
  const done: string[] = [];
  while (left.size > 0) {
    const next = [...left].find((part) => (needs[part] ?? []).every((need) => done.includes(need)));
    if (next === undefined) return null;
    done.push(next);
    left.delete(next);
  }
  return done;
}
//== tests
buildOrder({ service: ["repo", "clock"], repo: ["pool"], pool: ["config"] })
buildOrder({ orders: ["invoices"], invoices: ["orders"] })
buildOrder({ web: ["orders"], admin: ["orders"], orders: [] })
buildOrder({})
