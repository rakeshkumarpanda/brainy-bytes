//== starter
type Entry = [key: number, value: string | null];

function mergeFiles(files: Entry[][], last: boolean): Entry[] {
  // your code here
  return [[0, "?"]];
}
//== solution
type Entry = [key: number, value: string | null];

function mergeFiles(files: Entry[][], last: boolean): Entry[] {
  const newest = new Map<number, string | null>();
  for (const file of files.toReversed()) {
    for (const [key, value] of file) newest.set(key, value);
  }
  return [...newest].filter(([, value]) => !last || value !== null).sort(([a], [b]) => a - b);
}
//== tests
mergeFiles([[[1, "new"], [3, "c"]], [[1, "old"], [2, "b"]]], true)
mergeFiles([[[2, null]], [[1, "a"], [2, "b"]]], true)
mergeFiles([[[2, null]], [[1, "a"], [2, "b"]]], false)
mergeFiles([[[5, "z"]], [[5, null]], [[5, "y"]]], true)
mergeFiles([], true)
