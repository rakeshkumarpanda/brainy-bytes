//== starter
type Event = [kind: "ask" | "done", id: string, tokens: number];

function budget(limit: number, events: Event[]): [passed: string[], used: number, lent: number] {
  // your code here
  return [[], 0, -1];
}
//== solution
type Event = [kind: "ask" | "done", id: string, tokens: number];

function budget(limit: number, events: Event[]): [passed: string[], used: number, lent: number] {
  const loans = new Map<string, number>();
  const passed: string[] = [];
  let used = 0, lent = 0;
  for (const [kind, id, tokens] of events) {
    const loan = loans.get(id);
    if (kind === "ask") {
      if (used + lent + tokens <= limit) {
        loans.set(id, tokens);
        lent += tokens;
        passed.push(id);
      }
    } else if (loan !== undefined) {
      loans.delete(id);
      lent -= loan;
      used += tokens;
    }
  }
  return [passed, used, lent];
}
//== tests
budget(100, [["ask", "a", 60], ["ask", "b", 60], ["done", "a", 30], ["ask", "c", 60]])
budget(100, [["ask", "a", 100], ["done", "a", 10], ["done", "a", 10]])
budget(50, [["ask", "a", 51], ["done", "a", 40]])
budget(10, [])
