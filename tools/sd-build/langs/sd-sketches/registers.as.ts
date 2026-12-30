//== starter
function add(regs: number[], bits: string, b: number): number[] {
  // your code here
  return regs;
}

function merge(x: number[], y: number[]): number[] {
  // your code here
  return x;
}

function estimate(regs: number[], alpha: number): number {
  // your code here
  return 0;
}
//== solution
function add(regs: number[], bits: string, b: number): number[] {
  const i = parseInt(bits.slice(0, b), 2), rest = bits.slice(b);
  const rank = (rest + "1").indexOf("1") + 1;   // the 1 at the end stands for the case that there is none
  return regs.map((old, r) => (r === i ? Math.max(old, rank) : old));
}

function merge(x: number[], y: number[]): number[] {
  return x.map((rank, i) => Math.max(rank, y[i]));
}

function estimate(regs: number[], alpha: number): number {
  const m = regs.length, empty = regs.filter(r => r === 0).length;
  let e = alpha * m * m / regs.reduce((sum, r) => sum + 2 ** -r, 0);
  if (e <= 2.5 * m && empty > 0) e = m * Math.log(m / empty);
  return Math.round(e * 10) / 10;
}
//== tests
add([0, 0, 0, 0], "10001", 2)
add([0, 0, 5, 0], "10001", 2)
add([0, 0], "0000", 1)
merge([1, 4, 0], [2, 3, 0])
estimate([1, 0, 0, 2], 0.7)
estimate([3, 2, 4, 2], 0.5)
estimate([4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)
