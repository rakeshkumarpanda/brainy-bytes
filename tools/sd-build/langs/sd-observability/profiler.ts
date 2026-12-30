//@note JavaScript runs on one thread, and no other thread can look into it. But the engine V8 has a sampling profiler built in, and node:inspector opens it to the program. It looks 200 times a second, and we count its samples ourselves. V8 joins the pieces of a text with += only when the text is needed, so that habit is not slow here. Buffer.concat copies everything in each round and takes its place. The function tax runs 10,000 rounds in place of 60, because compiled arithmetic is so quick that it would not appear at all.
//@varies The shares depend on the language and the computer, so they differ a little from run to run. The result is the same, about nine of ten looks find the program in the function that builds the text.
// A sampling profiler in a few lines. The engine looks 200 times a second at what the program is doing.
import { type Profiler, Session } from "node:inspector/promises";
import v8 from "node:v8";

v8.setFlagsFromString("--no-turbo-inlining");      // keep each function visible, V8 would build the small ones into report

function tax(price: number): number {
  let sum = 0;
  for (let i = 0; i < 10_000; i++) sum += (price * i) % 7;
  return sum;
}

function formatLine(item: number): string {
  let text = Buffer.alloc(0);
  for (let i = 0; i < 400; i++) {
    //@ Each round builds a new text. This is the slow habit.
    text = Buffer.concat([text, Buffer.from([65 + ((item + i) % 26)])]);       // builds a text letter by letter, a slow habit
  }
  return text.toString();
}

function report(items: number[]): number {
  let total = 0;
  for (const item of items) {
    total += tax(item) + formatLine(item).length;
  }
  return total;
}

const session = new Session();
session.connect();
await session.post("Profiler.enable");
//@ 200 looks per second.
await session.post("Profiler.setSamplingInterval", { interval: 5000 });      // in microseconds
await session.post("Profiler.start");

const items = Array.from({ length: 50 }, (_, i) => i);
const end = performance.now() + 2000;
let result = 0;
while (performance.now() < end) result += report(items);

const { profile } = await session.post("Profiler.stop");
const nodes = new Map(profile.nodes.map((node) => [node.id, node]));
const parents = new Map(profile.nodes.flatMap((node) => (node.children ?? []).map((child) => [child, node.id])));

function stackOf(id: number | undefined): string[] {
  const stack: string[] = [];
  //@ Walk down to the callers, to get the whole stack.
  for (; id !== undefined; id = parents.get(id)) {
    const node: Profiler.ProfileNode | undefined = nodes.get(id);
    const name = node?.callFrame.functionName ?? "";
    if (["tax", "formatLine", "report"].includes(name)) stack.unshift(name);
  }
  return stack;
}

const seen = new Map<string, number>();
for (const sample of profile.samples ?? []) {
  const stack = stackOf(sample).join(" > ");
  //@ Only counting, nothing is measured.
  if (stack) seen.set(stack, (seen.get(stack) ?? 0) + 1);
}
const total = [...seen.values()].reduce((a, b) => a + b, 0);
console.log("samples: about", Math.round(total / 100) * 100);
for (const [stack, n] of [...seen].sort((a, b) => b[1] - a[1])) {
  console.log(`${((100 * n) / total).toFixed(0).padStart(4)}%  ${stack}`);
}
