//== starter
function plan(places, keyBackupDays) {
  // your code here
  return [[], -1];
}
//== solution
function plan(places, keyBackupDays) {
  const actions = places.map(([name, canChange, encrypted]) =>
    [name, canChange ? "delete" : encrypted ? "shred" : "wait"]);
  const shredded = actions.some(([, action]) => action === "shred");
  return [actions, shredded ? keyBackupDays : 0];
}
//== tests
plan([["database", true, true], ["event log", false, true], ["search", true, false], ["old archive", false, false]], 7)
plan([["database", true, false]], 7)
plan([], 7)
plan([["backup", false, true]], 0)
