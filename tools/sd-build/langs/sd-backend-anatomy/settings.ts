//@note The function Number turns strange texts into numbers, for example an empty text into 0. So the loader first checks that the text consists of digits. In a project the package zod does such checks.
// Read the settings once, at the start, and refuse to start when they are wrong.
type Env = Record<string, string | undefined>;

function load(env: Env) {
  const problems: string[] = [];
  const settings: Record<string, string | number> = {};

  function take(name: string): void {
    const raw = env[name];
    if (raw === undefined) problems.push(`${name} is missing`);
    else settings[name] = raw;
  }

  function takeInt(name: string, standard: string, ok: (value: number) => boolean): void {
    const raw = env[name] ?? standard;
    if (!/^-?\d+$/.test(raw)) {
      problems.push(`${name} should be int, got '${raw}'`);
      return;
    }
    const value = Number(raw);
    if (!ok(value)) problems.push(`${name} has the impossible value ${value}`);
    settings[name] = value;
  }

  take("DATABASE_URL");
  takeInt("POOL_SIZE", "10", (v) => 1 <= v && v <= 100);
  takeInt("PAYMENT_TIMEOUT_MS", "800", (v) => v > 0);
  return { settings, problems };
}

const places: Env[] = [
  { DATABASE_URL: "postgres://app:secret@db/shop", POOL_SIZE: "20" },
  { POOL_SIZE: "2O", PAYMENT_TIMEOUT_MS: "0" },
];
for (const env of places) {
  const { settings, problems } = load(env);
  if (problems.length > 0) {
    console.log("refuse to start:");
    for (const problem of problems) console.log("  -", problem);
  } else {
    const shown = Object.entries(settings).map(([name, value]) => [name, name.includes("URL") ? "***" : value]);
    console.log("start with", Object.fromEntries(shown));
  }
}
