//== starter

function ticks(n, marks) {
  // your code here
  return "";
}

function merge(old, fresh) {
  // your code here
  return old;
}
//== solution

function ticks(n, marks) {
  if (marks.every(([, read]) => read >= n)) return "read";
  if (marks.every(([delivered]) => delivered >= n)) return "delivered";
  return "sent";
}

function merge(old, fresh) {
  return [Math.max(old[0], fresh[0]), Math.max(old[1], fresh[1])];
}
//== tests
ticks(5, [[7, 6], [5, 5]])
ticks(5, [[7, 6], [5, 4]])
ticks(5, [[7, 6], [4, 4]])
merge([5, 3], [4, 4])
merge(merge([0, 0], [9, 9]), [2, 1])
