type Level = "AAL2" | "AAL3";
const LIMITS: Record<Level, [number, number]> = { AAL2: [24 * 60, 60], AAL3: [12 * 60, 15] }; // [total, idle] minutes

function status(aal: Level, started: number, lastActive: number, now: number): string {
  const [total, idle] = LIMITS[aal];
  if (now - started >= total) return "sign in again: session too old";
  if (now - lastActive >= idle) return "sign in again: idle too long";
  return "ok";
}

const cases: [Level, number, number, number][] = [["AAL2", 0, 500, 530], ["AAL2", 0, 1430, 1440], ["AAL3", 0, 100, 120], ["AAL3", 0, 700, 710]];
for (const [aal, s, a, n] of cases) {
  console.log(aal, `started ${s}, active ${a}, now ${n} ->`, status(aal, s, a, n));
}
