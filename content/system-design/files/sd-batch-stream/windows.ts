// 5.4 Batch and stream processing
// Program "windows" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node windows.ts (Node.js 22.18 or newer).

type Sale = { happened: string; arrived: string; rupees: number };

const SALES: Sale[] = [
  { happened: "10:01", arrived: "10:01", rupees: 5 }, { happened: "10:03", arrived: "10:04", rupees: 7 },
  { happened: "10:04", arrived: "10:12", rupees: 9 },      // came late
  { happened: "10:06", arrived: "10:07", rupees: 3 }, { happened: "10:11", arrived: "10:13", rupees: 4 },
  { happened: "10:13", arrived: "10:13", rupees: 6 },
];

function minutes(clock: string): number {
  const [h, m] = clock.split(":").map(Number);
  return h * 60 + m;
}

function clock(m: number): string {
  return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`;
}

function tumbling(t: number, size: number): number[] {
  const start = t - t % size;
  return [start];
}

function sliding(t: number, size: number, slide: number): number[] {
  const starts: number[] = [];
  for (let start = t - t % slide; start > t - size; start -= slide) starts.push(start);
  return starts;
}

function count(which: "happened" | "arrived", windows: (t: number) => number[]): string {
  const total = new Map<number, number>();
  for (const sale of SALES) {
    for (const start of windows(minutes(sale[which]))) total.set(start, (total.get(start) ?? 0) + sale.rupees);
  }
  return [...total].sort(([a], [b]) => a - b).map(([start, rupees]) => `${clock(start)} ${rupees}`).join("  ");
}

/** A session ends when nothing happens for longer than the gap. */
function sessions(gap: number): string {
  const found: { from: number; to: number; rupees: number }[] = [];
  const sales = SALES.map(sale => ({ t: minutes(sale.happened), rupees: sale.rupees })).sort((a, b) => a.t - b.t);
  for (const { t, rupees } of sales) {
    const last = found.at(-1);
    if (last && t - last.to <= gap) {
      last.to = t;
      last.rupees += rupees;
    } else {
      found.push({ from: t, to: t, rupees });
    }
  }
  return found.map(s => `${clock(s.from)} to ${clock(s.to)} ${s.rupees}`).join("  ");
}

console.log("5 minutes, by arrival:   ", count("arrived", t => tumbling(t, 5)));
console.log("5 minutes, by event time:", count("happened", t => tumbling(t, 5)));
console.log("10 minutes, every 5:     ", count("happened", t => sliding(t, 10, 5)));
console.log("sessions, gap 2 minutes: ", sessions(2));
