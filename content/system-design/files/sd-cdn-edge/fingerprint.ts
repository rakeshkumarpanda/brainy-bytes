// 2.3 CDNs and the edge
// Program "fingerprint" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node fingerprint.ts (Node.js 22.18 or newer).

// A file name that contains a hash of the content. New content, new name.
import { createHash } from "node:crypto";

function publish(name: string, content: string): string {
  const digest = createHash("sha256").update(content).digest("hex").slice(0, 8);
  const dot = name.lastIndexOf(".");
  return `${name.slice(0, dot)}.${digest}${name.slice(dot)}`;
}

const monday = publish("app.js", "show('hello')");
const tuesday = publish("app.js", "show('hello again')");
const wednesday = publish("app.js", "show('hello again')");          // released again without a change

for (const [day, name] of [["Monday", monday], ["Tuesday", tuesday], ["Wednesday", wednesday]]) {
  console.log(`${day.padEnd(10)} index.html says <script src="/${name}">`);
}
console.log("Tuesday needs a new download:", tuesday !== monday);
console.log("Wednesday needs a new download:", wednesday !== tuesday);
