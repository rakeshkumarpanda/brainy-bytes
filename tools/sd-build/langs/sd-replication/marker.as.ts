//== starter
type Server = { name: string; lsn: number; lagMs: number };
type Event = ["write", number] | ["read"];

function choose(marker: number, copies: Server[], primary: Server): string {
  // your code here
  return primary.name;
}

function session(events: Event[], copies: Server[], primary: Server): string[] {
  // your code here
  return [];
}
//== solution
type Server = { name: string; lsn: number; lagMs: number };
type Event = ["write", number] | ["read"];

function choose(marker: number, copies: Server[], primary: Server): string {
  let best: Server | null = null;
  for (const copy of copies) {
    if (copy.lsn >= marker && (best === null || copy.lagMs < best.lagMs)) best = copy;
  }
  return (best ?? primary).name;
}

function session(events: Event[], copies: Server[], primary: Server): string[] {
  const position = new Map([...copies, primary].map(s => [s.name, s.lsn]));
  let marker = 0;
  const answers: string[] = [];
  for (const event of events) {
    if (event[0] === "write") {
      marker = Math.max(marker, event[1]);
    } else {
      const name = choose(marker, copies, primary);
      marker = Math.max(marker, position.get(name)!);
      answers.push(name);
    }
  }
  return answers;
}
//== tests
choose(100, [{ name: "a", lsn: 90, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 })
choose(125, [{ name: "a", lsn: 90, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 })
choose(0, [{ name: "a", lsn: 90, lagMs: 5 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 })
session([["read"], ["write", 110], ["read"], ["write", 130], ["read"]], [{ name: "a", lsn: 90, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 5 }], { name: "p", lsn: 130, lagMs: 2 })
session([["write", 100], ["read"], ["read"]], [{ name: "a", lsn: 99, lagMs: 1 }, { name: "b", lsn: 120, lagMs: 9 }, { name: "c", lsn: 100, lagMs: 9 }], { name: "p", lsn: 130, lagMs: 2 })
