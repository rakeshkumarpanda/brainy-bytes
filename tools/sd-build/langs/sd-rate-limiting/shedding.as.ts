//== starter
type Request = [level: number, cost: number];      // level is the class of the task

function shed(requests: Request[], capacity: number): number[] {
  // your code here. The method sort keeps the order of equal elements, and it needs a function to compare numbers
  return [-1];
}
//== solution
type Request = [level: number, cost: number];      // level is the class of the task

function shed(requests: Request[], capacity: number): number[] {
  const order = [...requests.keys()].sort((a, b) => requests[a][0] - requests[b][0]);
  const taken: number[] = [];
  for (const i of order) {
    const cost = requests[i][1];
    if (cost <= capacity) {
      capacity -= cost;
      taken.push(i);
    }
  }
  return taken.sort((a, b) => a - b);
}
//== tests
shed([[1, 1], [0, 1], [2, 1], [0, 1]], 3)
shed([[2, 5], [1, 5], [0, 5]], 10)
shed([[0, 8], [0, 5], [1, 2]], 10)
shed([[0, 1]], 0)
shed([], 5)
