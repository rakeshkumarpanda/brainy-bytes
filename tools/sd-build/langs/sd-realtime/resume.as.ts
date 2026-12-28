//== starter
type Event = [number: number, text: string];

function resume(memory: Event[], newest: number, last: number): string[] | "load" {
  // your code here
  return ["?"];
}
//== solution
type Event = [number: number, text: string];

function resume(memory: Event[], newest: number, last: number): string[] | "load" {
  if (last > newest) return "load";
  const missed = memory.filter(([number]) => number > last).map(([, text]) => text);
  if (missed.length !== newest - last) return "load";          // there must be exactly this many
  return missed;
}
//== tests
resume([[4, "d"], [5, "e"]], 5, 3)
resume([[4, "d"], [5, "e"]], 5, 5)
resume([[4, "d"], [5, "e"]], 5, 2)
resume([[4, "d"], [5, "e"]], 5, 9)
resume([], 5, 5)
resume([], 5, 4)
resume([[4, "d"], [5, "e"]], 5, 4)
