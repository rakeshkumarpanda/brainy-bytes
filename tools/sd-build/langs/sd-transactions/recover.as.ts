//== starter
type State = "working" | "yes" | "committed" | "aborted";

function decide(states: State[], log: "commit" | "abort" | "" | null): string {
  // your code here
  return "wait";
}
//== solution
type State = "working" | "yes" | "committed" | "aborted";

function decide(states: State[], log: "commit" | "abort" | "" | null): string {
  const yes = log === "commit" || states.includes("committed");
  const no = log === "abort" || log === "" || states.includes("aborted") || states.includes("working");
  if (yes && no) return "broken";
  return yes ? "commit" : no ? "abort" : "wait";
}
//== tests
decide(["yes", "yes"], "commit")
decide(["yes", "yes"], "")
decide(["yes", "yes"], null)
decide(["yes", "committed"], null)
decide(["yes", "working"], null)
decide(["yes", "aborted"], null)
decide(["committed", "aborted"], null)
decide(["committed", "yes"], "")
decide(["working", "yes"], "commit")
