//== starter
type Place = [name: string, canChange: boolean, encrypted: boolean];

function plan(places: Place[], keyBackupDays: number): [actions: [string, string][], days: number] {
  // your code here
  return [[], -1];
}
//== solution
type Place = [name: string, canChange: boolean, encrypted: boolean];

function plan(places: Place[], keyBackupDays: number): [actions: [string, string][], days: number] {
  const actions = places.map(([name, canChange, encrypted]): [string, string] =>
    [name, canChange ? "delete" : encrypted ? "shred" : "wait"]);
  const shredded = actions.some(([, action]) => action === "shred");
  return [actions, shredded ? keyBackupDays : 0];
}
//== tests
plan([["database", true, true], ["event log", false, true], ["search", true, false], ["old archive", false, false]], 7)
plan([["database", true, false]], 7)
plan([], 7)
plan([["backup", false, true]], 0)
