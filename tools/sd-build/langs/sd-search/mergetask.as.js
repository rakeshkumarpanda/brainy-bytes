//== starter
function nextPage(shards, size, after = null) {
  // your code here
  return [[0, 0]];
}
//== solution
// negative: a stands before b, positive: a stands behind b
const order = (a, b) => b[0] - a[0] || a[1] - b[1];

function nextPage(shards, size, after = null) {
  const sent = shards.flatMap((hits) => {
    const later = hits.filter((hit) => after === null || order(hit, after) > 0);
    return later.slice(0, size);
  });
  return sent.sort(order).slice(0, size);
}
//== tests
nextPage([[[9, 1], [5, 4]], [[8, 2], [7, 3]]], 2)
nextPage([[[9, 1], [5, 4]], [[8, 2], [7, 3]]], 2, [8, 2])
nextPage([[[5, 1], [5, 3]], [[5, 2], [4, 9]]], 2, [5, 1])
nextPage([[], [[1, 7]]], 5)
nextPage([[[3, 1]]], 2, [3, 1])
