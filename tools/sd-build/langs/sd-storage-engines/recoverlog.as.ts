//== starter
type Pages = Record<string, number>;
type Entry = ["set", tx: number, page: string, value: number] | ["commit", tx: number] | null;

function recover(disk: Pages, log: Entry[]): Pages {
  // your code here
  return {};
}
//== solution
type Pages = Record<string, number>;
type Entry = ["set", tx: number, page: string, value: number] | ["commit", tx: number] | null;

function recover(disk: Pages, log: Entry[]): Pages {
  const whole = [];
  for (const entry of log) {
    if (entry === null) break;                    // nothing after a damaged entry can be trusted
    whole.push(entry);
  }
  const done = new Set(whole.filter((entry) => entry[0] === "commit").map((entry) => entry[1]));
  const pages = { ...disk };
  for (const entry of whole) {
    if (entry[0] === "set" && done.has(entry[1])) pages[entry[2]] = entry[3];
  }
  return pages;
}
//== tests
recover({ a: 5, b: 3 }, [["set", 1, "a", 4], ["set", 1, "b", 4], ["commit", 1]])
recover({ a: 4, b: 3 }, [["set", 1, "a", 4], ["set", 1, "b", 4], ["commit", 1], ["set", 2, "a", 1]])
recover({ a: 5 }, [["set", 1, "a", 4], null])
recover({ a: 0 }, [["set", 1, "a", 7], ["set", 2, "a", 9], ["commit", 2], ["commit", 1]])
recover({ a: 5 }, [["set", 1, "a", 4], null, ["commit", 1]])
