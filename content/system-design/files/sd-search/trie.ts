// 2.7 Search and typeahead
// Program "trie" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node trie.ts (Node.js 22.18 or newer).

// A trie for suggestions. Every node keeps the best three completions below it.
type Entry = [word: string, count: number];

class Node {
  next = new Map<string, Node>();
  best: Entry[] = [];
}

const root = new Node();
let nodes = 1;

function add(word: string, count: number): void {
  let node = root;
  for (const letter of word) {
    if (!node.next.has(letter)) {
      node.next.set(letter, new Node());
      nodes++;
    }
    node = node.next.get(letter)!;
    node.best.push([word, count]);
    node.best.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));     // most wanted first, then by name
    node.best = node.best.slice(0, 3);
  }
}

function suggest(prefix: string): string[] {
  let node: Node | undefined = root;
  for (const letter of prefix) {
    node = node.next.get(letter);
    if (!node) return [];
  }
  return node.best.map(([word]) => word);
}

const words: Entry[] = [["tea", 90], ["teapot", 60], ["teacher", 80], ["team", 95], ["ten", 40], ["toy", 70]];
for (const [word, count] of words) add(word, count);
console.log("letters in all words:", words.reduce((sum, [word]) => sum + word.length, 0), " nodes:", nodes);
for (const prefix of ["t", "te", "tea", "teap", "x"]) console.log(`${prefix.padEnd(5)} [${suggest(prefix).join(", ")}]`);
