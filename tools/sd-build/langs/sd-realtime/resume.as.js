//== starter

function resume(memory, newest, last) {
  // your code here
  return ["?"];
}
//== solution

function resume(memory, newest, last) {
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
