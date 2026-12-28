//== starter
type Event = [minute: number, kind: "hold" | "pay", who: string];

function seats(events: Event[], length: number): boolean[] {
  // your code here
  return [];
}
//== solution
type Event = [minute: number, kind: "hold" | "pay", who: string];

function seats(events: Event[], length: number): boolean[] {
  let state = "free", holder = "", until = 0;
  return events.map(([minute, kind, who]) => {
    if (kind === "hold" && (state === "free" || (state === "held" && minute >= until))) {
      [state, holder, until] = ["held", who, minute + length];
      return true;
    }
    if (kind === "pay" && state === "held" && holder === who && minute < until) {
      state = "sold";
      return true;
    }
    return false;
  });
}
//== tests
seats([[0, "hold", "A"], [5, "hold", "B"], [8, "pay", "A"], [20, "hold", "B"]], 10)
seats([[0, "hold", "A"], [10, "hold", "B"], [12, "pay", "A"], [13, "pay", "B"]], 10)
seats([[0, "hold", "A"], [12, "pay", "A"]], 10)
seats([], 10)
