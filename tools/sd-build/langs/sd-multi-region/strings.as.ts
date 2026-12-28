//== starter
function brokenSteps(steps: string[], needs: Record<string, string[]>, dead: Set<string>): string[] {
  // your code here
  return ["?"];
}
//== solution
function brokenSteps(steps: string[], needs: Record<string, string[]>, dead: Set<string>): string[] {
  function hit(name: string): boolean {
    const seen = new Set<string>(), todo = [name];
    while (todo.length > 0) {
      const x = todo.pop()!;
      if (dead.has(x)) return true;
      if (seen.has(x)) continue;
      seen.add(x);
      todo.push(...(needs[x] ?? []));
    }
    return false;
  }
  return steps.filter(hit);
}
//== tests
brokenSteps(["login", "promote", "dns"], { login: ["idp"], idp: ["db-a"], dns: ["control"] }, new Set(["db-a"]))
brokenSteps(["login", "promote", "dns"], { login: ["idp"], idp: ["db-a"], dns: ["control"] }, new Set(["db-a", "control"]))
brokenSteps(["a"], { a: ["b"], b: ["a"] }, new Set(["c"]))
brokenSteps(["a", "b"], {}, new Set(["b"]))
