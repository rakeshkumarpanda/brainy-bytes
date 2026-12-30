// 8.4 Collaborative editing and offline sync
// Program "ot" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ot.ts (Node.js 22.18 or newer).

// Rewriting changes, and a test of every possible pair on a small text.
type Change = { kind: "ins" | "del" | "none"; p: number; ch: string };
const NOTHING: Change = { kind: "none", p: 0, ch: "" };

function use(text: string, { kind, p, ch }: Change): string {
  if (kind === "ins") return text.slice(0, p) + ch + text.slice(p);
  if (kind === "del") return text.slice(0, p) + text.slice(p + 1);
  return text;
}

/** mine was counted before other happened. Return a change that does the same afterwards. */
function rewrite(mine: Change, other: Change, otherFirst: boolean): Change {
  const { kind, p } = mine;
  const q = other.p;
  if (kind === "none" || other.kind === "none") return mine;
  if (other.kind === "ins") {
    const moved = q < p || (q === p && (kind === "del" || otherFirst));
    return moved ? { ...mine, p: p + 1 } : mine;
  }
  if (q < p) return { ...mine, p: p - 1 };
  if (kind === "del" && q === p) return NOTHING;            // it is gone already
  return mine;
}

const text = "abc";
const changes: Change[] = [];
for (let p = 0; p <= 3; p++) {
  for (const ch of "XY") changes.push({ kind: "ins", p, ch });
}
for (let p = 0; p < 3; p++) changes.push({ kind: "del", p, ch: "" });

let plain = 0, clever = 0;
for (const a of changes) {                                  // Asha
  for (const b of changes) {                                // Ben, at the same moment
    if (use(use(text, a), b) !== use(use(text, b), a)) plain += 1;
    const atAsha = use(use(text, a), rewrite(b, a, true));
    const atBen = use(use(text, b), rewrite(a, b, false));
    if (atAsha !== atBen) clever += 1;
  }
}
console.log(changes.length ** 2, "pairs of changes");
console.log("screens differ without rewriting:", plain);
console.log("screens differ with rewriting:   ", clever);
