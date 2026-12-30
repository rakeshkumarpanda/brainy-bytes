//== starter
type Event = [minute: number, id: string, rupees: number];

function total(events: Event[], window: number): number {
  // your code here
  return 0;
}
//== solution
type Event = [minute: number, id: string, rupees: number];

function total(events: Event[], window: number): number {
  const counted = new Map<string, number>();       // id -> minute in which it was counted
  let result = 0;
  for (const [minute, id, rupees] of events) {
    if (minute - (counted.get(id) ?? -Infinity) < window) continue;
    counted.set(id, minute);
    result += rupees;
  }
  return result;
}
//== tests
total([[0, "a", 10], [1, "a", 10]], 5)
total([[0, "a", 10], [5, "a", 10]], 5)
total([[0, "a", 10], [4, "a", 10], [6, "a", 10]], 5)
total([[0, "a", 10], [1, "b", 20], [3, "a", 10], [9, "b", 20], [12, "a", 10], [12, "c", 5]], 10)
total([[0, "a", 10], [1, "b", 20], [3, "a", 10], [9, "b", 20], [12, "a", 10], [12, "c", 5]], 20)
total([], 5)
