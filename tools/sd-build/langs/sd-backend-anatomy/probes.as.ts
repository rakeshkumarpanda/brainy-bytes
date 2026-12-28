//== starter
type State = { started: boolean; stuck: boolean; database: boolean; leaving: boolean };

function probe(kind: "live" | "ready", state: State): number {
  // your code here
  return 0;
}
//== solution
type State = { started: boolean; stuck: boolean; database: boolean; leaving: boolean };

function probe(kind: "live" | "ready", state: State): number {
  const ok = kind === "live" ? !state.stuck : state.started && !state.stuck && !state.leaving;
  return ok ? 200 : 503;
}
//== tests
probe("live", { started: true, stuck: false, database: false, leaving: false })
probe("live", { started: true, stuck: true, database: true, leaving: false })
probe("ready", { started: false, stuck: false, database: true, leaving: false })
probe("ready", { started: true, stuck: false, database: false, leaving: false })
probe("ready", { started: true, stuck: false, database: true, leaving: true })
