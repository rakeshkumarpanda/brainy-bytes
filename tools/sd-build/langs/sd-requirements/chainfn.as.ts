//== starter
type Part = [a: number, copies: number];

function chain(parts: Part[]): number {
  // your code here. Number(x.toFixed(6)) leaves 6 decimals
  return 0;
}
//== solution
type Part = [a: number, copies: number];

function chain(parts: Part[]): number {
  const total = parts.reduce((product, [a, copies]) => product * (1 - (1 - a) ** copies), 1);
  return Number(total.toFixed(6));
}
//== tests
chain([[0.999, 1], [0.999, 1], [0.999, 1]])
chain([[0.99, 2]])
chain([[0.999, 2], [0.9, 1]])
chain([])
