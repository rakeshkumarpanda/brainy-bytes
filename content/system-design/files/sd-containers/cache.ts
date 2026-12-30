// 7.6 Containers and Kubernetes from zero
// Program "cache" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node cache.ts (Node.js 22.18 or newer).

// The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
import { createHash } from "node:crypto";

type Step = [text: string, uses: string[]];

function build(steps: Step[], files: Map<string, string>, cache: Set<string>): string[][] {
  let below = "";
  const report: string[][] = [];
  for (const [text, uses] of steps) {
    const content = uses.map(f => files.get(f)).join("");
    const name = createHash("sha256").update(below + text + content).digest("hex").slice(0, 8);
    report.push([text, name, cache.has(name) ? "cache" : "built"]);
    cache.add(name);
    below = name;
  }
  return report;
}

const files = new Map([["requirements.txt", "flask"], ["shop.py", "print('tea')"]]);
const steps: Step[] = [
  ["FROM python:3.13-slim", []],
  ["COPY requirements.txt .", ["requirements.txt"]],
  ["RUN pip install -r requirements.txt", []],
  ["COPY . .", ["requirements.txt", "shop.py"]],
];
const cache = new Set<string>();
for (const change of ["first build", "new line in shop.py", "new library"]) {
  if (change === "new line in shop.py") files.set("shop.py", "print('coffee')");
  if (change === "new library") files.set("requirements.txt", "flask redis");
  console.log(change);
  for (const [text, name, how] of build(steps, files, cache)) {
    console.log(`  ${name}  ${how}  ${text}`);
  }
}
