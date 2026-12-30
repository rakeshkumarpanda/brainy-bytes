//== starter
type Row = [key: number, value: string];

function mergeJoin(left: Row[], right: Row[]): [key: number, left: string, right: string][] {
  // your code here
  return [];
}
//== solution
type Row = [key: number, value: string];

function mergeJoin(left: Row[], right: Row[]): [key: number, left: string, right: string][] {
  const result: [number, string, string][] = [];
  let i = 0, j = 0;
  while (i < left.length && j < right.length) {
    const key = left[i][0];
    if (key < right[j][0]) {
      i += 1;
    } else if (key > right[j][0]) {
      j += 1;
    } else {
      const group: string[] = [];
      while (j < right.length && right[j][0] === key) group.push(right[j++][1]);
      while (i < left.length && left[i][0] === key) {
        const mine = left[i++][1];
        for (const value of group) result.push([key, mine, value]);
      }
    }
  }
  return result;
}
//== tests
mergeJoin([[1, "a"], [2, "b"]], [[1, "x"], [3, "z"]])
mergeJoin([[1, "a"], [1, "b"]], [[1, "x"], [1, "y"]])
mergeJoin([[2, "a"]], [[1, "x"], [2, "y"], [2, "z"], [5, "q"]])
mergeJoin([], [[1, "x"]])
mergeJoin([[1, "a"], [3, "c"], [3, "d"]], [[2, "x"], [3, "y"]])
