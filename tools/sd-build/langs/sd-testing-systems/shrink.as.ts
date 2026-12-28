//== starter
function shrink(numbers: number[], fails: (list: number[]) => boolean): number[] {
  // [...a, ...b] joins two lists.
  return numbers;
}
//== solution
function shrink(numbers: number[], fails: (list: number[]) => boolean): number[] {
  let now = numbers;
  let i = 0;
  while (i < now.length) {
    const shorter = [...now.slice(0, i), ...now.slice(i + 1)];
    if (fails(shorter)) now = shorter;
    else i++;
  }
  return now;
}
//== tests
shrink([17, 4, 23, 9, 4, 12], (l) => l.length !== new Set(l).size)
shrink([1, 30, 2, 40], (l) => l.some((x) => x > 20))
shrink([5, 6], (l) => l.reduce((a, b) => a + b, 0) === 11)
shrink([1, 2, 3], () => true)
