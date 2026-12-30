// 8.1 URL shortener and pastebin
// Program "paste" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node paste.ts (Node.js 22.18 or newer).

// A tiny pastebin. The text lies under the hash of its content, and the small row holds the rest.
import { createHash } from "node:crypto";

type Row = { text: string; until: number | null };

const texts = new Map<string, string>();              // stands for the object store
const rows = new Map<string, Row>();                  // stands for the database

function save(code: string, text: string, now: number, days?: number): string {
  const name = createHash("sha256").update(text).digest("hex").slice(0, 12);
  const isNew = !texts.has(name);
  texts.set(name, text);                              // the same text twice is stored once
  rows.set(code, { text: name, until: days ? now + days : null });
  return isNew ? "stored" : "known already";
}

function read(code: string, now: number): string {
  const row = rows.get(code);
  if (!row) return "404 never existed";
  if (row.until !== null && now >= row.until) return "410 has expired";
  return "200 " + texts.get(row.text);
}

function clean(now: number): void {
  for (const [code, row] of rows) {
    if (row.until !== null && now >= row.until) rows.delete(code);
  }
  const used = new Set([...rows.values()].map((row) => row.text));
  for (const name of texts.keys()) {
    if (!used.has(name)) texts.delete(name);
  }
}

console.log("aB3:", save("aB3", "print('hello')", 0, 1));
console.log("kP9:", save("kP9", "print('hello')", 0));
console.log("day 0:", read("aB3", 0), "|", read("kP9", 0), "| texts:", texts.size);
console.log("day 1:", read("aB3", 1), "| rows:", rows.size);
clean(1);
console.log("after cleaning:", read("aB3", 1), "|", read("kP9", 1), "| rows:", rows.size, "texts:", texts.size);
