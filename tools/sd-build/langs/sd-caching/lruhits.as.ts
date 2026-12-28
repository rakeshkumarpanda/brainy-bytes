//== starter
function lruHits(reads: string[], size: number): number {
  // your code here
  return -1;
}
//== solution
function lruHits(reads: string[], size: number): number {
  if (size === 0) return 0;
  const cache = new Set<string>();                   // a Set keeps the order in which keys were added
  let hits = 0;
  for (const key of reads) {
    if (cache.delete(key)) hits++;           // it was there: a hit, and it leaves its old place
    else if (cache.size === size) cache.delete(cache.values().next().value!);
    cache.add(key);                          // now it is at the back
  }
  return hits;
}
//== tests
lruHits([..."ABCADEA"], 3)
lruHits([..."AABABCDABEFAB"], 3)
lruHits([..."ABAB"], 1)
lruHits([..."AAAA"], 0)
