// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "twoways" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node twoways.js (Node.js 22 or newer).

class Bus {
   listeners = new Map();
   log = [];

  on(event, listener) {
    this.listeners.set(event, [...(this.listeners.get(event) ?? []), listener]);
  }

  send(event) {
    this.log.push(event);
    for (const listener of this.listeners.get(event) ?? []) listener();
  }
}

/** Choreography: each team listens for one event and says another. Nobody knows the whole. */
function dance(kitchen) {
  const bus = new Bus();
  bus.on("order placed", () => bus.send("paid"));                  // payment team
  bus.on("paid", () => bus.send(kitchen()));                       // kitchen team
  bus.on("cooked", () => bus.send("delivered"));                   // courier team
  bus.on("kitchen closed", () => bus.send("money returned"));      // payment team again
  bus.send("order placed");
  return bus.log.join(" > ");
}

/** Orchestration: one program knows the way, calls the others and looks at each answer. */
function conductor(kitchen) {
  const answer = kitchen();
  const state = ["order placed", "paid", answer];
  if (answer === "cooked") state.push("delivered");
  else if (answer === "kitchen closed") state.push("money returned");
  else state.push(`STOP, I do not know the answer '${answer}'`);
  return state.join(" > ");
}

const days = {
  "a good day": () => "cooked",
  "no gas": () => "kitchen closed",
  "the kitchen renames its event": () => "meal ready",
};
for (const [name, kitchen] of Object.entries(days)) {
  console.log(name);
  console.log("  dance:    ", dance(kitchen));
  console.log("  conductor:", conductor(kitchen));
}
