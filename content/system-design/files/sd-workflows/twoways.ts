// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "twoways" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node twoways.ts (Node.js 22.18 or newer).

class Bus {
  readonly listeners = new Map<string, (() => void)[]>();
  readonly log: string[] = [];

  on(event: string, listener: () => void): void {
    this.listeners.set(event, [...(this.listeners.get(event) ?? []), listener]);
  }

  send(event: string): void {
    this.log.push(event);
    for (const listener of this.listeners.get(event) ?? []) listener();
  }
}

type Kitchen = () => string;

/** Choreography: each team listens for one event and says another. Nobody knows the whole. */
function dance(kitchen: Kitchen): string {
  const bus = new Bus();
  bus.on("order placed", () => bus.send("paid"));                  // payment team
  bus.on("paid", () => bus.send(kitchen()));                       // kitchen team
  bus.on("cooked", () => bus.send("delivered"));                   // courier team
  bus.on("kitchen closed", () => bus.send("money returned"));      // payment team again
  bus.send("order placed");
  return bus.log.join(" > ");
}

/** Orchestration: one program knows the way, calls the others and looks at each answer. */
function conductor(kitchen: Kitchen): string {
  const answer = kitchen();
  const state = ["order placed", "paid", answer];
  if (answer === "cooked") state.push("delivered");
  else if (answer === "kitchen closed") state.push("money returned");
  else state.push(`STOP, I do not know the answer '${answer}'`);
  return state.join(" > ");
}

const days: Record<string, Kitchen> = {
  "a good day": () => "cooked",
  "no gas": () => "kitchen closed",
  "the kitchen renames its event": () => "meal ready",
};
for (const [name, kitchen] of Object.entries(days)) {
  console.log(name);
  console.log("  dance:    ", dance(kitchen));
  console.log("  conductor:", conductor(kitchen));
}
