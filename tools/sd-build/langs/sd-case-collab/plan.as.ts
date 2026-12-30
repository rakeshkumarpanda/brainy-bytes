//== starter
type Files = Record<string, number>;                 // file name -> version

function plan(agreed: Files, laptop: Files, server: Files): Record<string, string> {
  // your code here. laptop["x"] is undefined if there is no file x
  return {};
}
//== solution
type Files = Record<string, number>;                 // file name -> version

function plan(agreed: Files, laptop: Files, server: Files): Record<string, string> {
  const out: Record<string, string> = {};
  for (const name of Object.keys({ ...laptop, ...server, ...agreed })) {
    const a = agreed[name], l = laptop[name], s = server[name];
    if (l === s) continue;
    if (l === a) out[name] = s === undefined ? "delete here" : "download";
    else if (s === a) out[name] = l === undefined ? "delete there" : "upload";
    else if (l === undefined) out[name] = "download";
    else if (s === undefined) out[name] = "upload";
    else out[name] = "keep both";
  }
  return out;
}
//== tests
plan({ a: 1 }, { a: 1 }, { a: 2 })
plan({ a: 1, b: 1 }, { a: 1 }, { b: 1 })
plan({}, { n: 1 }, { m: 1 })
plan({ p: 1 }, { p: 2 }, { p: 3 })
plan({ p: 1, q: 1 }, { p: 2 }, { q: 2 })
plan({ s: 1 }, { s: 5 }, { s: 5 })
