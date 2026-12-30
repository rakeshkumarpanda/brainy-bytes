//== starter
function trip(messages: string[]): [state: string, refused: number] {
  let state = "asked", refused = 0;
  // your code here
  return [state, refused];
}
//== solution
const steps: Record<string, Record<string, string>> = {
  asked: { offer: "offered", cancel: "cancelled" },
  offered: { accept: "accepted", decline: "asked", timeout: "asked", cancel: "cancelled" },
  accepted: { arrive: "waiting", cancel: "cancelled" },
  waiting: { start: "driving", cancel: "cancelled" },
  driving: { finish: "finished" },
};

function trip(messages: string[]): [state: string, refused: number] {
  let state = "asked", refused = 0;
  for (const message of messages) {
    const next = steps[state]?.[message];
    if (next === undefined) refused += 1;
    else state = next;
  }
  return [state, refused];
}
//== tests
trip(["offer", "accept", "arrive", "start", "finish"])
trip(["offer", "cancel", "accept"])
trip(["offer", "timeout", "accept", "offer", "accept", "accept"])
trip(["offer", "accept", "arrive", "start", "cancel"])
