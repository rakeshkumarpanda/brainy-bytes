//== starter
type Counts = [requests: number, errors: number];

function judge(canary: Counts, control: Counts, enough: number): "wait" | "back" | "go on" | null {
  // your code here
  return null;
}
//== solution
type Counts = [requests: number, errors: number];

function judge(canary: Counts, control: Counts, enough: number): "wait" | "back" | "go on" {
  const [seen, errors] = canary;
  if (seen < enough) return "wait";
  const expected = seen * control[1] / control[0];
  const tooMany = errors > expected + 3 * Math.sqrt(expected) && errors > expected + 2;
  return tooMany ? "back" : "go on";
}
//== tests
judge([100, 9], [2000, 10], 500)
judge([1800, 20], [34200, 171], 500)
judge([1800, 15], [34200, 171], 500)
judge([1000, 2], [20000, 0], 500)
judge([1000, 3], [20000, 0], 500)
