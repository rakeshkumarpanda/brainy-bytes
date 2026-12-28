//== starter
type Answer = "ok" | "refused" | "unknown";
type Verdict = { lost: number[]; invented: number[]; double: number[] };

function examine(history: [key: number, answer: Answer][], final: number[]): Verdict {
  // new Map(history) finds the answer of a key. Numbers are sorted with sort((a, b) => a - b).
  return { lost: [-1], invented: [-1], double: [-1] };
}
//== solution
type Answer = "ok" | "refused" | "unknown";
type Verdict = { lost: number[]; invented: number[]; double: number[] };

function examine(history: [key: number, answer: Answer][], final: number[]): Verdict {
  const answers = new Map(history);
  const sent = [...answers.keys()].sort((a, b) => a - b);
  const there = [...new Set(final)].sort((a, b) => a - b);
  return {
    lost: sent.filter((k) => answers.get(k) === "ok" && !there.includes(k)),
    invented: there.filter((k) => !["ok", "unknown"].includes(answers.get(k) ?? "never sent")),
    double: there.filter((k) => final.indexOf(k) !== final.lastIndexOf(k)),
  };
}
//== tests
examine([[1, "ok"], [2, "unknown"], [3, "ok"]], [1, 3])
examine([[1, "ok"], [2, "unknown"], [3, "ok"]], [1, 2])
examine([[1, "refused"], [2, "ok"]], [1, 2, 2, 9])
examine([], [])
