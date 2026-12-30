// How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.
function steps(pattern: string, text: string): number {
  let count = 0;

  function match(p: number, t: number): boolean {        // does the pattern from p on fit the text from t on
    //@ Every attempt to continue counts as one step.
    count += 1;
    if (p === pattern.length) return true;
    if (pattern[p] === "*") {                            // a star takes as much as it can, then gives back
      //@ A star tries the longest piece first and then shorter ones. This is backtracking.
      for (let end = text.length; end >= t; end--) {
        if (match(p + 1, end)) return true;
      }
      return false;
    }
    return t < text.length && text[t] === pattern[p] && match(p + 1, t + 1);
  }

  //@ And all of it again from each place in the text.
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
//@ The same meaning with one star less.
console.log("one star, 80 letters, no = in the text:", wide(steps("*=*", "x".repeat(80)), 0), "steps");
console.log("'=' in text, 80 letters:", "x".repeat(80).includes("="), "after at most 80 looks");
