//== starter
type Hit = [score: number, page: number];

function nextPage(shards: Hit[][], size: number, after: Hit | null = null): Hit[] {
  // your code here
  return [[0, 0]];
}
//== solution
type Hit = [score: number, page: number];

// negative: a stands before b, positive: a stands behind b
const order = (a: Hit, b: Hit): number => b[0] - a[0] || a[1] - b[1];

function nextPage(shards: Hit[][], size: number, after: Hit | null = null): Hit[] {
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
