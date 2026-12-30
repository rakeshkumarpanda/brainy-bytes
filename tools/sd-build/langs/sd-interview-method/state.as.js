//== starter
function state(scans) {
  // your code here
  return [-1, null];
}
//== solution
function state(scans) {
  const rows = new Map(scans.map((scan) => [scan[0], scan]));     // one entry for each event id
  let latest = null;
  for (const scan of rows.values()) {
    if (latest === null || scan[1] > latest[1]) latest = scan;
  }
  return [rows.size, latest ? latest[2] : null];
}
//== tests
state([["a", 1, "in"], ["b", 5, "done"], ["c", 3, "moving"]])
state([["a", 1, "in"], ["a", 1, "in"]])
state([])
state([["z", 9, "done"], ["y", 2, "in"], ["z", 9, "done"]])
