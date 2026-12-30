// 2.3 CDNs and the edge
// Program "regex" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node regex.ts (Node.js 22.18 or newer).

// How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.
function steps(pattern: string, text: string): number {
  let count = 0;

  function match(p: number, t: number): boolean {        // does the pattern from p on fit the text from t on
    count += 1;
    if (p === pattern.length) return true;
    if (pattern[p] === "*") {                            // a star takes as much as it can, then gives back
      for (let end = text.length; end >= t; end--) {
        if (match(p + 1, end)) return true;
      }
      return false;
    }
    return t < text.length && text[t] === pattern[p] && match(p + 1, t + 1);
  }

  for (let start = 0; start <= text.length; start++) {   // try every place in the text
    if (match(0, start)) break;
  }
  return count;
}

const wide = (n: number, width: number) => n.toLocaleString("en-US").padStart(width);

console.log("length   steps when = is there   steps when it is missing");
for (const n of [10, 20, 40, 80]) {
  console.log(`${wide(n, 6)}   ${wide(steps("**=*", "x=" + "x".repeat(n - 2)), 21)}   ${wide(steps("**=*", "x".repeat(n)), 24)}`);
}
console.log("one star, 80 letters, no = in the text:", wide(steps("*=*", "x".repeat(80)), 0), "steps");
console.log("'=' in text, 80 letters:", "x".repeat(80).includes("="), "after at most 80 looks");
