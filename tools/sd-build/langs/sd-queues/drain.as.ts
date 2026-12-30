//== starter
function drain(arrivals: number[], capacity: number): [largest: number, minutes: number] {
  // your code here
  return [0, 0];
}
//== solution
function drain(arrivals: number[], capacity: number): [largest: number, minutes: number] {
  let waiting = 0, largest = 0, minutes = 0;
  for (const arrive of arrivals) {
    waiting = Math.max(0, waiting + arrive - capacity);
    largest = Math.max(largest, waiting);
    if (waiting > 0) minutes += 1;
  }
  return [largest, minutes];
}
//== tests
drain([40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)
drain([10, 10], 10)
drain([5, 5, 5], 4)
drain([], 5)
drain([2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)
