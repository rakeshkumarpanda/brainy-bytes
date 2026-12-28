//== starter
// The key of a partition is a text of the channel and the bucket, for example "a 2".
function newest(partitions, channel, bucket, n) {
  // your code here
  return [[], 0];
}
//== solution
// The key of a partition is a text of the channel and the bucket, for example "a 2".
function newest(partitions, channel, bucket, n) {
  const found = [];
  let asked = 0;
  for (; bucket >= 0 && found.length < n; bucket--) {
    const rows = partitions.get(`${channel} ${bucket}`) ?? [];
    asked++;
    found.push(...rows.toReversed().slice(0, n - found.length));
  }
  return [found, asked];
}
//== tests
newest(new Map([["a 2", [21, 22]], ["a 1", [11, 12, 13]]]), "a", 2, 3)
newest(new Map([["a 2", [21, 22, 23]]]), "a", 2, 2)
newest(new Map([["a 0", [1]]]), "a", 3, 5)
newest(new Map([["b 1", [5]]]), "a", 1, 1)
