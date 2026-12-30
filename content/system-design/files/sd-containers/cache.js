// 7.6 Containers and Kubernetes from zero
// Program "cache" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node cache.js (Node.js 22 or newer).

// The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
import { createHash } from "node:crypto";

function build(steps, files, cache) {
  let below = "";
  const report = [];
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
const steps = [
  ["FROM python:3.13-slim", []],
  ["COPY requirements.txt .", ["requirements.txt"]],
  ["RUN pip install -r requirements.txt", []],
  ["COPY . .", ["requirements.txt", "shop.py"]],
];
const cache = new Set();
for (const change of ["first build", "new line in shop.py", "new library"]) {
  if (change === "new line in shop.py") files.set("shop.py", "print('coffee')");
  if (change === "new library") files.set("requirements.txt", "flask redis");
  console.log(change);
  for (const [text, name, how] of build(steps, files, cache)) {
    console.log(`  ${name}  ${how}  ${text}`);
  }
}
