# Tries in depth: insert and search, prefix counts and autocomplete, deleting with pruning,
# binary tries for maximum XOR, compressed (radix) tries and many words on a grid.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('trie', py=r'''
class TrieNode:
    def __init__(self):
        self.children = {}                      # letter -> next node
        self.end = False                        # does a word finish here?


class Trie:
    def __init__(self):
        self.root = TrieNode()
        self.nodes = 1

    def insert(self, word):
        node = self.root
        for ch in word:
            if ch not in node.children:         # no path yet: grow a new node
                node.children[ch] = TrieNode()
                self.nodes += 1
            node = node.children[ch]
        node.end = True

    def walk(self, s):                          # follow s letter by letter, None if the path breaks
        node = self.root
        for ch in s:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def search(self, word):
        node = self.walk(word)
        return node is not None and node.end

    def starts_with(self, prefix):
        return self.walk(prefix) is not None


t = Trie()
for w in ["car", "cart", "cat", "dog", "do"]:
    t.insert(w)
print("nodes in the trie:", t.nodes)
for w in ["car", "ca", "dot", "do"]:
    print(f"search {w}: {'yes' if t.search(w) else 'no'}")
for p in ["ca", "dx"]:
    print(f"any word starting with {p}: {'yes' if t.starts_with(p) else 'no'}")
''', js=r'''
class TrieNode {
  constructor() { this.children = new Map(); this.end = false; }   // letter -> next node, word ends here?
}

class Trie {
  constructor() { this.root = new TrieNode(); this.nodes = 1; }

  insert(word) {
    let node = this.root;
    for (const ch of word) {
      if (!node.children.has(ch)) { node.children.set(ch, new TrieNode()); this.nodes++; }   // grow a node
      node = node.children.get(ch);
    }
    node.end = true;
  }

  walk(s) {                                      // follow s letter by letter, null if the path breaks
    let node = this.root;
    for (const ch of s) {
      node = node.children.get(ch);
      if (!node) return null;
    }
    return node;
  }

  search(word) { const node = this.walk(word); return node !== null && node.end; }
  startsWith(prefix) { return this.walk(prefix) !== null; }
}

const t = new Trie();
for (const w of ["car", "cart", "cat", "dog", "do"]) t.insert(w);
console.log("nodes in the trie:", t.nodes);
for (const w of ["car", "ca", "dot", "do"]) console.log(`search ${w}: ${t.search(w) ? "yes" : "no"}`);
for (const p of ["ca", "dx"]) console.log(`any word starting with ${p}: ${t.startsWith(p) ? "yes" : "no"}`);
''', java=r'''
import java.util.*;

public class TrieBasics {
    static class TrieNode {
        Map<Character, TrieNode> children = new TreeMap<>();   // letter -> next node
        boolean end;                                           // does a word finish here?
    }

    static TrieNode root = new TrieNode();
    static int nodes = 1;

    static void insert(String word) {
        TrieNode node = root;
        for (char ch : word.toCharArray()) {
            if (!node.children.containsKey(ch)) { node.children.put(ch, new TrieNode()); nodes++; }   // grow
            node = node.children.get(ch);
        }
        node.end = true;
    }

    static TrieNode walk(String s) {                  // follow s letter by letter, null if the path breaks
        TrieNode node = root;
        for (char ch : s.toCharArray()) {
            node = node.children.get(ch);
            if (node == null) return null;
        }
        return node;
    }

    static boolean search(String word) { TrieNode n = walk(word); return n != null && n.end; }
    static boolean startsWith(String prefix) { return walk(prefix) != null; }

    public static void main(String[] args) {
        for (String w : new String[]{"car", "cart", "cat", "dog", "do"}) insert(w);
        System.out.println("nodes in the trie: " + nodes);
        for (String w : new String[]{"car", "ca", "dot", "do"}) System.out.println("search " + w + ": " + (search(w) ? "yes" : "no"));
        for (String p : new String[]{"ca", "dx"}) System.out.println("any word starting with " + p + ": " + (startsWith(p) ? "yes" : "no"));
    }
}
''', ts=r'''
class TrieNode {
  children: Map<string, TrieNode> = new Map();   // letter -> next node
  end = false;                                   // does a word finish here?
}

class Trie {
  root = new TrieNode();
  nodes = 1;

  insert(word: string): void {
    let node = this.root;
    for (const ch of word) {
      if (!node.children.has(ch)) { node.children.set(ch, new TrieNode()); this.nodes++; }   // grow a node
      node = node.children.get(ch)!;
    }
    node.end = true;
  }

  walk(s: string): TrieNode | null {             // follow s letter by letter, null if the path breaks
    let node: TrieNode | undefined = this.root;
    for (const ch of s) {
      node = node.children.get(ch);
      if (!node) return null;
    }
    return node;
  }

  search(word: string): boolean { const node = this.walk(word); return node !== null && node.end; }
  startsWith(prefix: string): boolean { return this.walk(prefix) !== null; }
}

const t = new Trie();
for (const w of ["car", "cart", "cat", "dog", "do"]) t.insert(w);
console.log("nodes in the trie:", t.nodes);
for (const w of ["car", "ca", "dot", "do"]) console.log(`search ${w}: ${t.search(w) ? "yes" : "no"}`);
for (const p of ["ca", "dx"]) console.log(`any word starting with ${p}: ${t.startsWith(p) ? "yes" : "no"}`);
''')

t.code('autocomplete', py=r'''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False
        self.passes = 0                         # how many words go through this node


root = TrieNode()


def insert(word):
    node = root
    for ch in word:
        node = node.children.setdefault(ch, TrieNode())
        node.passes += 1
    node.end = True


def suggest(prefix, limit=3):
    node = root
    for ch in prefix:                           # walk down to the end of the prefix
        if ch not in node.children:
            return 0, []
        node = node.children[ch]
    out = []

    def dfs(n, word):                           # visit children in a to z order
        if len(out) == limit:
            return
        if n.end:
            out.append(word)
        for ch in sorted(n.children):
            dfs(n.children[ch], word + ch)

    dfs(node, prefix)
    return node.passes, out


for w in ["apple", "app", "application", "apt", "bat", "bath", "banana"]:
    insert(w)
for p in ["app", "ba", "ap", "c"]:
    count, words = suggest(p)
    print(f"{p}: {count} words start with it, first three: {words}")
''', js=r'''
class TrieNode {
  constructor() { this.children = new Map(); this.end = false; this.passes = 0; }   // words passing here
}

const root = new TrieNode();

function insert(word) {
  let node = root;
  for (const ch of word) {
    if (!node.children.has(ch)) node.children.set(ch, new TrieNode());
    node = node.children.get(ch);
    node.passes++;
  }
  node.end = true;
}

function suggest(prefix, limit = 3) {
  let node = root;
  for (const ch of prefix) {                     // walk down to the end of the prefix
    if (!node.children.has(ch)) return [0, []];
    node = node.children.get(ch);
  }
  const out = [];
  const dfs = (n, word) => {                     // visit children in a to z order
    if (out.length === limit) return;
    if (n.end) out.push(word);
    for (const ch of [...n.children.keys()].sort()) dfs(n.children.get(ch), word + ch);
  };
  dfs(node, prefix);
  return [node.passes, out];
}

for (const w of ["apple", "app", "application", "apt", "bat", "bath", "banana"]) insert(w);
for (const p of ["app", "ba", "ap", "c"]) {
  const [count, words] = suggest(p);
  console.log(`${p}: ${count} words start with it, first three: [${words.map(w => `'${w}'`).join(", ")}]`);
}
''', java=r'''
import java.util.*;

public class Autocomplete {
    static class TrieNode {
        TreeMap<Character, TrieNode> children = new TreeMap<>();   // kept in a to z order
        boolean end;
        int passes;                                                // words going through this node
    }

    static TrieNode root = new TrieNode();

    static void insert(String word) {
        TrieNode node = root;
        for (char ch : word.toCharArray()) {
            node = node.children.computeIfAbsent(ch, k -> new TrieNode());
            node.passes++;
        }
        node.end = true;
    }

    static void dfs(TrieNode n, String word, List<String> out, int limit) {
        if (out.size() == limit) return;
        if (n.end) out.add(word);
        for (Map.Entry<Character, TrieNode> e : n.children.entrySet()) dfs(e.getValue(), word + e.getKey(), out, limit);
    }

    public static void main(String[] args) {
        for (String w : new String[]{"apple", "app", "application", "apt", "bat", "bath", "banana"}) insert(w);
        for (String p : new String[]{"app", "ba", "ap", "c"}) {
            TrieNode node = root;
            for (char ch : p.toCharArray()) { node = node == null ? null : node.children.get(ch); }   // walk the prefix
            List<String> out = new ArrayList<>();
            if (node != null) dfs(node, p, out, 3);
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < out.size(); i++) sb.append(i > 0 ? ", " : "").append("'").append(out.get(i)).append("'");
            System.out.println(p + ": " + (node == null ? 0 : node.passes) + " words start with it, first three: " + sb + "]");
        }
    }
}
''', ts=r'''
class TrieNode {
  children: Map<string, TrieNode> = new Map();
  end = false;
  passes = 0;                                    // how many words go through this node
}

const root = new TrieNode();

function insert(word: string): void {
  let node = root;
  for (const ch of word) {
    if (!node.children.has(ch)) node.children.set(ch, new TrieNode());
    node = node.children.get(ch)!;
    node.passes++;
  }
  node.end = true;
}

function suggest(prefix: string, limit = 3): [number, string[]] {
  let node = root;
  for (const ch of prefix) {                     // walk down to the end of the prefix
    const next = node.children.get(ch);
    if (!next) return [0, []];
    node = next;
  }
  const out: string[] = [];
  const dfs = (n: TrieNode, word: string): void => {   // visit children in a to z order
    if (out.length === limit) return;
    if (n.end) out.push(word);
    for (const ch of [...n.children.keys()].sort()) dfs(n.children.get(ch)!, word + ch);
  };
  dfs(node, prefix);
  return [node.passes, out];
}

for (const w of ["apple", "app", "application", "apt", "bat", "bath", "banana"]) insert(w);
for (const p of ["app", "ba", "ap", "c"]) {
  const [count, words] = suggest(p);
  console.log(`${p}: ${count} words start with it, first three: [${words.map(w => `'${w}'`).join(", ")}]`);
}
''')

t.code('trie_delete', py=r'''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False


root = TrieNode()


def insert(word):
    node = root
    for ch in word:
        node = node.children.setdefault(ch, TrieNode())
    node.end = True


def delete(node, word, i=0):
    """Remove word below node. Returns True if node itself can now be removed by its parent."""
    if i == len(word):
        if not node.end:
            return False                        # the word was never here
        node.end = False
    else:
        child = node.children.get(word[i])
        if child is None:
            return False
        if delete(child, word, i + 1):
            del node.children[word[i]]          # prune a branch nobody needs
    return not node.end and not node.children


def count(node):
    return 1 + sum(count(c) for c in node.children.values())


for w in ["tea", "ten", "to", "team"]:
    insert(w)
print("nodes:", count(root))
for w in ["team", "te", "to"]:
    delete(root, w)
    print(f"after deleting {w}: {count(root)} nodes")
''', js=r'''
class TrieNode {
  constructor() { this.children = new Map(); this.end = false; }
}

const root = new TrieNode();

function insert(word) {
  let node = root;
  for (const ch of word) {
    if (!node.children.has(ch)) node.children.set(ch, new TrieNode());
    node = node.children.get(ch);
  }
  node.end = true;
}

function remove(node, word, i = 0) {             // true if node itself can now be removed by its parent
  if (i === word.length) {
    if (!node.end) return false;                 // the word was never here
    node.end = false;
  } else {
    const child = node.children.get(word[i]);
    if (!child) return false;
    if (remove(child, word, i + 1)) node.children.delete(word[i]);   // prune a branch nobody needs
  }
  return !node.end && node.children.size === 0;
}

const count = node => 1 + [...node.children.values()].reduce((s, c) => s + count(c), 0);

for (const w of ["tea", "ten", "to", "team"]) insert(w);
console.log("nodes:", count(root));
for (const w of ["team", "te", "to"]) {
  remove(root, w);
  console.log(`after deleting ${w}: ${count(root)} nodes`);
}
''', java=r'''
import java.util.*;

public class TrieDelete {
    static class TrieNode {
        Map<Character, TrieNode> children = new TreeMap<>();
        boolean end;
    }

    static TrieNode root = new TrieNode();

    static void insert(String word) {
        TrieNode node = root;
        for (char ch : word.toCharArray()) node = node.children.computeIfAbsent(ch, k -> new TrieNode());
        node.end = true;
    }

    static boolean remove(TrieNode node, String word, int i) {   // true if node can now be removed
        if (i == word.length()) {
            if (!node.end) return false;                          // the word was never here
            node.end = false;
        } else {
            TrieNode child = node.children.get(word.charAt(i));
            if (child == null) return false;
            if (remove(child, word, i + 1)) node.children.remove(word.charAt(i));   // prune the branch
        }
        return !node.end && node.children.isEmpty();
    }

    static int count(TrieNode node) {
        int c = 1;
        for (TrieNode ch : node.children.values()) c += count(ch);
        return c;
    }

    public static void main(String[] args) {
        for (String w : new String[]{"tea", "ten", "to", "team"}) insert(w);
        System.out.println("nodes: " + count(root));
        for (String w : new String[]{"team", "te", "to"}) {
            remove(root, w, 0);
            System.out.println("after deleting " + w + ": " + count(root) + " nodes");
        }
    }
}
''', ts=r'''
class TrieNode {
  children: Map<string, TrieNode> = new Map();
  end = false;
}

const root = new TrieNode();

function insert(word: string): void {
  let node = root;
  for (const ch of word) {
    if (!node.children.has(ch)) node.children.set(ch, new TrieNode());
    node = node.children.get(ch)!;
  }
  node.end = true;
}

function remove(node: TrieNode, word: string, i = 0): boolean {   // true if node can now be removed
  if (i === word.length) {
    if (!node.end) return false;                 // the word was never here
    node.end = false;
  } else {
    const child = node.children.get(word[i]);
    if (!child) return false;
    if (remove(child, word, i + 1)) node.children.delete(word[i]);   // prune a branch nobody needs
  }
  return !node.end && node.children.size === 0;
}

const count = (node: TrieNode): number => 1 + [...node.children.values()].reduce((s, c) => s + count(c), 0);

for (const w of ["tea", "ten", "to", "team"]) insert(w);
console.log("nodes:", count(root));
for (const w of ["team", "te", "to"]) {
  remove(root, w);
  console.log(`after deleting ${w}: ${count(root)} nodes`);
}
''')

t.code('xortrie', py=r'''
BITS = 5                                        # numbers below 32 need 5 bits


def insert(root, x):
    node = root
    for b in range(BITS - 1, -1, -1):           # from the highest bit down
        bit = (x >> b) & 1
        if node[bit] is None:
            node[bit] = [None, None]
        node = node[bit]


def best_partner(root, x):
    node, partner = root, 0
    for b in range(BITS - 1, -1, -1):
        bit = (x >> b) & 1
        want = 1 - bit                          # the opposite bit makes this bit of the XOR a 1
        if node[want] is not None:
            partner |= want << b
            node = node[want]
        else:
            partner |= bit << b
            node = node[bit]
    return partner


nums = [3, 10, 5, 25, 2, 8]
root = [None, None]
for x in nums:
    insert(root, x)
best = 0
for x in nums:
    p = best_partner(root, x)
    print(f"{x:2} = {x:05b}  best partner {p:2} = {p:05b}  xor = {x ^ p}")
    best = max(best, x ^ p)
print("maximum xor of two numbers:", best)
''', js=r'''
const BITS = 5;                                  // numbers below 32 need 5 bits
const bin = x => x.toString(2).padStart(BITS, "0");
const pad = x => String(x).padStart(2, " ");

function insert(root, x) {
  let node = root;
  for (let b = BITS - 1; b >= 0; b--) {          // from the highest bit down
    const bit = (x >> b) & 1;
    if (node[bit] === null) node[bit] = [null, null];
    node = node[bit];
  }
}

function bestPartner(root, x) {
  let node = root, partner = 0;
  for (let b = BITS - 1; b >= 0; b--) {
    const bit = (x >> b) & 1, want = 1 - bit;    // the opposite bit makes this bit of the XOR a 1
    if (node[want] !== null) { partner |= want << b; node = node[want]; }
    else { partner |= bit << b; node = node[bit]; }
  }
  return partner;
}

const nums = [3, 10, 5, 25, 2, 8], root = [null, null];
for (const x of nums) insert(root, x);
let best = 0;
for (const x of nums) {
  const p = bestPartner(root, x);
  console.log(`${pad(x)} = ${bin(x)}  best partner ${pad(p)} = ${bin(p)}  xor = ${x ^ p}`);
  best = Math.max(best, x ^ p);
}
console.log("maximum xor of two numbers:", best);
''', java=r'''
public class XorTrie {
    static final int BITS = 5;                         // numbers below 32 need 5 bits

    static class BitNode { BitNode[] kid = new BitNode[2]; }

    static String bin(int x) { return String.format("%5s", Integer.toBinaryString(x)).replace(' ', '0'); }

    static void insert(BitNode root, int x) {
        BitNode node = root;
        for (int b = BITS - 1; b >= 0; b--) {           // from the highest bit down
            int bit = (x >> b) & 1;
            if (node.kid[bit] == null) node.kid[bit] = new BitNode();
            node = node.kid[bit];
        }
    }

    static int bestPartner(BitNode root, int x) {
        BitNode node = root;
        int partner = 0;
        for (int b = BITS - 1; b >= 0; b--) {
            int bit = (x >> b) & 1, want = 1 - bit;     // the opposite bit makes this XOR bit a 1
            if (node.kid[want] != null) { partner |= want << b; node = node.kid[want]; }
            else { partner |= bit << b; node = node.kid[bit]; }
        }
        return partner;
    }

    public static void main(String[] args) {
        int[] nums = {3, 10, 5, 25, 2, 8};
        BitNode root = new BitNode();
        for (int x : nums) insert(root, x);
        int best = 0;
        for (int x : nums) {
            int p = bestPartner(root, x);
            System.out.println(String.format("%2d", x) + " = " + bin(x) + "  best partner " + String.format("%2d", p) + " = " + bin(p) + "  xor = " + (x ^ p));
            best = Math.max(best, x ^ p);
        }
        System.out.println("maximum xor of two numbers: " + best);
    }
}
''', ts=r'''
const BITS = 5;                                  // numbers below 32 need 5 bits
const bin = (x: number): string => x.toString(2).padStart(BITS, "0");
const pad = (x: number): string => String(x).padStart(2, " ");

type BitNode = [BitNode | null, BitNode | null];

function insert(root: BitNode, x: number): void {
  let node = root;
  for (let b = BITS - 1; b >= 0; b--) {          // from the highest bit down
    const bit = (x >> b) & 1;
    if (node[bit] === null) node[bit] = [null, null];
    node = node[bit]!;
  }
}

function bestPartner(root: BitNode, x: number): number {
  let node = root, partner = 0;
  for (let b = BITS - 1; b >= 0; b--) {
    const bit = (x >> b) & 1, want = 1 - bit;    // the opposite bit makes this bit of the XOR a 1
    if (node[want] !== null) { partner |= want << b; node = node[want]!; }
    else { partner |= bit << b; node = node[bit]!; }
  }
  return partner;
}

const nums: number[] = [3, 10, 5, 25, 2, 8], root: BitNode = [null, null];
for (const x of nums) insert(root, x);
let best = 0;
for (const x of nums) {
  const p = bestPartner(root, x);
  console.log(`${pad(x)} = ${bin(x)}  best partner ${pad(p)} = ${bin(p)}  xor = ${x ^ p}`);
  best = Math.max(best, x ^ p);
}
console.log("maximum xor of two numbers:", best);
''')

t.code('radix', py=r'''
def build_trie(words):
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = {}                          # "$" marks the end of a word
    return root


def count(node):
    return 1 + sum(count(c) for k, c in node.items() if k != "$")


def compress(node):
    """Turn a letter trie into a radix tree: {edge label: child}."""
    out = {}
    for ch in sorted(k for k in node if k != "$"):
        label, child = ch, node[ch]
        while "$" not in child and len(child) == 1:   # a chain with one way on: glue it into one edge
            (nxt, child), = child.items()
            label += nxt
        out[label] = (child.get("$") is not None, compress(child))
    return out


def show(tree, depth=0):
    total = 0
    for label, (is_word, kids) in tree.items():
        print("  " * depth + label + (" *" if is_word else ""))
        total += 1 + show(kids, depth + 1)
    return total


words = ["romane", "romanus", "romulus", "rubens", "ruber", "rubicon", "rubicundus"]
trie = build_trie(words)
print("letter trie nodes:", count(trie))
print("radix tree (* marks a whole word):")
print("radix tree nodes:", 1 + show(compress(trie)))
''', js=r'''
function buildTrie(words) {
  const root = new Map();
  for (const w of words) {
    let node = root;
    for (const ch of w) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch);
    }
    node.set("$", new Map());                    // "$" marks the end of a word
  }
  return root;
}

const count = node => 1 + [...node.entries()].filter(([k]) => k !== "$").reduce((s, [, c]) => s + count(c), 0);

function compress(node) {                        // turn a letter trie into a radix tree
  const out = [];
  for (const ch of [...node.keys()].filter(k => k !== "$").sort()) {
    let label = ch, child = node.get(ch);
    while (!child.has("$") && child.size === 1) {   // a chain with one way on: glue it into one edge
      const [nxt, c] = [...child.entries()][0];
      label += nxt;
      child = c;
    }
    out.push([label, child.has("$"), compress(child)]);
  }
  return out;
}

function show(tree, depth = 0) {
  let total = 0;
  for (const [label, isWord, kids] of tree) {
    console.log("  ".repeat(depth) + label + (isWord ? " *" : ""));
    total += 1 + show(kids, depth + 1);
  }
  return total;
}

const words = ["romane", "romanus", "romulus", "rubens", "ruber", "rubicon", "rubicundus"];
const trie = buildTrie(words);
console.log("letter trie nodes:", count(trie));
console.log("radix tree (* marks a whole word):");
console.log("radix tree nodes:", 1 + show(compress(trie)));
''', java=r'''
import java.util.*;

public class RadixTree {
    static class Letter { TreeMap<Character, Letter> kids = new TreeMap<>(); boolean end; }
    static class Edge { String label; boolean word; List<Edge> kids = new ArrayList<>(); }

    static int count(Letter n) { int c = 1; for (Letter k : n.kids.values()) c += count(k); return c; }

    static List<Edge> compress(Letter node) {          // turn a letter trie into a radix tree
        List<Edge> out = new ArrayList<>();
        for (Map.Entry<Character, Letter> e : node.kids.entrySet()) {
            StringBuilder label = new StringBuilder().append(e.getKey());
            Letter child = e.getValue();
            while (!child.end && child.kids.size() == 1) {   // a chain with one way on: glue it together
                Map.Entry<Character, Letter> only = child.kids.firstEntry();
                label.append(only.getKey());
                child = only.getValue();
            }
            Edge ed = new Edge();
            ed.label = label.toString();
            ed.word = child.end;
            ed.kids = compress(child);
            out.add(ed);
        }
        return out;
    }

    static int show(List<Edge> tree, int depth) {
        int total = 0;
        for (Edge e : tree) {
            System.out.println("  ".repeat(depth) + e.label + (e.word ? " *" : ""));
            total += 1 + show(e.kids, depth + 1);
        }
        return total;
    }

    public static void main(String[] args) {
        Letter root = new Letter();
        for (String w : new String[]{"romane", "romanus", "romulus", "rubens", "ruber", "rubicon", "rubicundus"}) {
            Letter node = root;
            for (char ch : w.toCharArray()) node = node.kids.computeIfAbsent(ch, k -> new Letter());
            node.end = true;
        }
        System.out.println("letter trie nodes: " + count(root));
        System.out.println("radix tree (* marks a whole word):");
        System.out.println("radix tree nodes: " + (1 + show(compress(root), 0)));
    }
}
''', ts=r'''
type Letters = Map<string, Letters>;
type Edge = [string, boolean, Edge[]];

function buildTrie(words: string[]): Letters {
  const root: Letters = new Map();
  for (const w of words) {
    let node = root;
    for (const ch of w) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch)!;
    }
    node.set("$", new Map());                    // "$" marks the end of a word
  }
  return root;
}

const count = (node: Letters): number =>
  1 + [...node.entries()].filter(([k]) => k !== "$").reduce((s, [, c]) => s + count(c), 0);

function compress(node: Letters): Edge[] {       // turn a letter trie into a radix tree
  const out: Edge[] = [];
  for (const ch of [...node.keys()].filter(k => k !== "$").sort()) {
    let label = ch, child = node.get(ch)!;
    while (!child.has("$") && child.size === 1) {   // a chain with one way on: glue it into one edge
      const [nxt, c] = [...child.entries()][0];
      label += nxt;
      child = c;
    }
    out.push([label, child.has("$"), compress(child)]);
  }
  return out;
}

function show(tree: Edge[], depth = 0): number {
  let total = 0;
  for (const [label, isWord, kids] of tree) {
    console.log("  ".repeat(depth) + label + (isWord ? " *" : ""));
    total += 1 + show(kids, depth + 1);
  }
  return total;
}

const words = ["romane", "romanus", "romulus", "rubens", "ruber", "rubicon", "rubicundus"];
const trie = buildTrie(words);
console.log("letter trie nodes:", count(trie));
console.log("radix tree (* marks a whole word):");
console.log("radix tree nodes:", 1 + show(compress(trie)));
''')

t.code('wordgrid', py=r'''
board = ["oaan",
         "etae",
         "ihkr",
         "iflv"]
words = ["oath", "pea", "eat", "rain"]

root = {}
for w in words:                                 # one trie holds every word
    node = root
    for ch in w:
        node = node.setdefault(ch, {})
    node["$"] = w

found, visits = [], 0
used = [[False] * 4 for _ in range(4)]


def dfs(r, c, node):
    global visits
    if not (0 <= r < 4 and 0 <= c < 4) or used[r][c]:
        return
    nxt = node.get(board[r][c])
    if nxt is None:                             # no word continues with this letter: turn back
        return
    visits += 1
    if "$" in nxt:
        found.append(nxt.pop("$"))              # pop so the same word is not reported twice
    used[r][c] = True
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        dfs(r + dr, c + dc, nxt)
    used[r][c] = False


for r in range(4):
    for c in range(4):
        dfs(r, c, root)
print("words found:", sorted(found))
print("cells stepped on:", visits)
''', js=r'''
const board = ["oaan",
               "etae",
               "ihkr",
               "iflv"];
const words = ["oath", "pea", "eat", "rain"];

const root = new Map();
for (const w of words) {                         // one trie holds every word
  let node = root;
  for (const ch of w) {
    if (!node.has(ch)) node.set(ch, new Map());
    node = node.get(ch);
  }
  node.set("$", w);
}

const found = [], used = Array.from({ length: 4 }, () => new Array(4).fill(false));
let visits = 0;

function dfs(r, c, node) {
  if (r < 0 || r >= 4 || c < 0 || c >= 4 || used[r][c]) return;
  const nxt = node.get(board[r][c]);
  if (!nxt) return;                              // no word continues with this letter: turn back
  visits++;
  if (nxt.has("$")) { found.push(nxt.get("$")); nxt.delete("$"); }   // report each word once
  used[r][c] = true;
  for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dfs(r + dr, c + dc, nxt);
  used[r][c] = false;
}

for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) dfs(r, c, root);
console.log("words found:", `[${found.sort().map(w => `'${w}'`).join(", ")}]`);
console.log("cells stepped on:", visits);
''', java=r'''
import java.util.*;

public class WordGrid {
    static class TrieNode { Map<Character, TrieNode> kids = new HashMap<>(); String word; }

    static String[] board = {"oaan",
                             "etae",
                             "ihkr",
                             "iflv"};
    static boolean[][] used = new boolean[4][4];
    static List<String> found = new ArrayList<>();
    static int visits = 0;
    static int[][] moves = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

    static void dfs(int r, int c, TrieNode node) {
        if (r < 0 || r >= 4 || c < 0 || c >= 4 || used[r][c]) return;
        TrieNode nxt = node.kids.get(board[r].charAt(c));
        if (nxt == null) return;                         // no word continues with this letter: turn back
        visits++;
        if (nxt.word != null) { found.add(nxt.word); nxt.word = null; }   // report each word once
        used[r][c] = true;
        for (int[] m : moves) dfs(r + m[0], c + m[1], nxt);
        used[r][c] = false;
    }

    public static void main(String[] args) {
        TrieNode root = new TrieNode();
        for (String w : new String[]{"oath", "pea", "eat", "rain"}) {   // one trie holds every word
            TrieNode node = root;
            for (char ch : w.toCharArray()) node = node.kids.computeIfAbsent(ch, k -> new TrieNode());
            node.word = w;
        }
        for (int r = 0; r < 4; r++) for (int c = 0; c < 4; c++) dfs(r, c, root);
        Collections.sort(found);
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < found.size(); i++) sb.append(i > 0 ? ", " : "").append("'").append(found.get(i)).append("'");
        System.out.println("words found: " + sb + "]");
        System.out.println("cells stepped on: " + visits);
    }
}
''', ts=r'''
const board: string[] = ["oaan",
                          "etae",
                          "ihkr",
                          "iflv"];
const words: string[] = ["oath", "pea", "eat", "rain"];

class GridTrie { kids: Map<string, GridTrie> = new Map(); word: string | null = null; }

const root = new GridTrie();
for (const w of words) {                         // one trie holds every word
  let node = root;
  for (const ch of w) {
    if (!node.kids.has(ch)) node.kids.set(ch, new GridTrie());
    node = node.kids.get(ch)!;
  }
  node.word = w;
}

const found: string[] = [], used: boolean[][] = Array.from({ length: 4 }, () => new Array(4).fill(false));
let visits = 0;

function dfs(r: number, c: number, node: GridTrie): void {
  if (r < 0 || r >= 4 || c < 0 || c >= 4 || used[r][c]) return;
  const nxt = node.kids.get(board[r][c]);
  if (!nxt) return;                              // no word continues with this letter: turn back
  visits++;
  if (nxt.word !== null) { found.push(nxt.word); nxt.word = null; }   // report each word once
  used[r][c] = true;
  for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dfs(r + dr, c + dc, nxt);
  used[r][c] = false;
}

for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) dfs(r, c, root);
console.log("words found:", `[${found.sort().map(w => `'${w}'`).join(", ")}]`);
console.log("cells stepped on:", visits);
''')

# ---------------------------------------------------------------- LeetCode programs
t.code('p_lcp', py=r'''
def longest_common_prefix(strs):
    root = {}
    for s in strs:                              # put every word in one trie
        node = root
        for ch in s:
            node = node.setdefault(ch, {})
        node["$"] = {}
    prefix, node = "", root
    while len(node) == 1 and "$" not in node:   # walk while there is exactly one way on
        (ch, node), = node.items()
        prefix += ch
    return prefix


print(repr(longest_common_prefix(["flower", "flow", "flight"])))
print(repr(longest_common_prefix(["dog", "racecar", "car"])))
print(repr(longest_common_prefix(["interview", "internet", "interval"])))
''', js=r'''
function longestCommonPrefix(strs) {
  const root = new Map();
  for (const s of strs) {                        // put every word in one trie
    let node = root;
    for (const ch of s) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch);
    }
    node.set("$", new Map());
  }
  let prefix = "", node = root;
  while (node.size === 1 && !node.has("$")) {    // walk while there is exactly one way on
    const [ch, next] = [...node.entries()][0];
    prefix += ch;
    node = next;
  }
  return prefix;
}

console.log(`'${longestCommonPrefix(["flower", "flow", "flight"])}'`);
console.log(`'${longestCommonPrefix(["dog", "racecar", "car"])}'`);
console.log(`'${longestCommonPrefix(["interview", "internet", "interval"])}'`);
''', java=r'''
import java.util.*;

public class LongestCommonPrefix {
    static class TrieNode { Map<Character, TrieNode> kids = new HashMap<>(); boolean end; }

    static String longestCommonPrefix(String[] strs) {
        TrieNode root = new TrieNode();
        for (String s : strs) {                            // put every word in one trie
            TrieNode node = root;
            for (char ch : s.toCharArray()) node = node.kids.computeIfAbsent(ch, k -> new TrieNode());
            node.end = true;
        }
        StringBuilder prefix = new StringBuilder();
        TrieNode node = root;
        while (node.kids.size() == 1 && !node.end) {       // walk while there is exactly one way on
            Map.Entry<Character, TrieNode> e = node.kids.entrySet().iterator().next();
            prefix.append(e.getKey());
            node = e.getValue();
        }
        return prefix.toString();
    }

    public static void main(String[] args) {
        System.out.println("'" + longestCommonPrefix(new String[]{"flower", "flow", "flight"}) + "'");
        System.out.println("'" + longestCommonPrefix(new String[]{"dog", "racecar", "car"}) + "'");
        System.out.println("'" + longestCommonPrefix(new String[]{"interview", "internet", "interval"}) + "'");
    }
}
''', ts=r'''
type PNode = Map<string, PNode>;

function longestCommonPrefix(strs: string[]): string {
  const root: PNode = new Map();
  for (const s of strs) {                        // put every word in one trie
    let node = root;
    for (const ch of s) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch)!;
    }
    node.set("$", new Map());
  }
  let prefix = "", node = root;
  while (node.size === 1 && !node.has("$")) {    // walk while there is exactly one way on
    const [ch, next] = [...node.entries()][0];
    prefix += ch;
    node = next;
  }
  return prefix;
}

console.log(`'${longestCommonPrefix(["flower", "flow", "flight"])}'`);
console.log(`'${longestCommonPrefix(["dog", "racecar", "car"])}'`);
console.log(`'${longestCommonPrefix(["interview", "internet", "interval"])}'`);
''')

t.code('p_impl', py=r'''
class Trie:
    def __init__(self):
        self.kids = [None] * 26                 # one slot per letter a to z
        self.end = False

    def insert(self, word):
        node = self
        for ch in word:
            i = ord(ch) - 97
            if node.kids[i] is None:
                node.kids[i] = Trie()
            node = node.kids[i]
        node.end = True

    def _find(self, s):
        node = self
        for ch in s:
            node = node.kids[ord(ch) - 97]
            if node is None:
                return None
        return node

    def search(self, word):
        node = self._find(word)
        return node is not None and node.end

    def startsWith(self, prefix):
        return self._find(prefix) is not None


trie = Trie()
trie.insert("apple")
print("search apple:", str(trie.search("apple")).lower())
print("search app:", str(trie.search("app")).lower())
print("startsWith app:", str(trie.startsWith("app")).lower())
trie.insert("app")
print("search app:", str(trie.search("app")).lower())
''', js=r'''
class Trie {
  constructor() { this.kids = new Array(26).fill(null); this.end = false; }   // one slot per letter

  insert(word) {
    let node = this;
    for (const ch of word) {
      const i = ch.charCodeAt(0) - 97;
      if (node.kids[i] === null) node.kids[i] = new Trie();
      node = node.kids[i];
    }
    node.end = true;
  }

  find(s) {
    let node = this;
    for (const ch of s) {
      node = node.kids[ch.charCodeAt(0) - 97];
      if (node === null) return null;
    }
    return node;
  }

  search(word) { const n = this.find(word); return n !== null && n.end; }
  startsWith(prefix) { return this.find(prefix) !== null; }
}

const trie = new Trie();
trie.insert("apple");
console.log("search apple:", trie.search("apple"));
console.log("search app:", trie.search("app"));
console.log("startsWith app:", trie.startsWith("app"));
trie.insert("app");
console.log("search app:", trie.search("app"));
''', java=r'''
public class ImplementTrie {
    static class Trie {
        Trie[] kids = new Trie[26];                       // one slot per letter a to z
        boolean end;

        void insert(String word) {
            Trie node = this;
            for (char ch : word.toCharArray()) {
                int i = ch - 'a';
                if (node.kids[i] == null) node.kids[i] = new Trie();
                node = node.kids[i];
            }
            node.end = true;
        }

        Trie find(String s) {
            Trie node = this;
            for (char ch : s.toCharArray()) {
                node = node.kids[ch - 'a'];
                if (node == null) return null;
            }
            return node;
        }

        boolean search(String word) { Trie n = find(word); return n != null && n.end; }
        boolean startsWith(String prefix) { return find(prefix) != null; }
    }

    public static void main(String[] args) {
        Trie trie = new Trie();
        trie.insert("apple");
        System.out.println("search apple: " + trie.search("apple"));
        System.out.println("search app: " + trie.search("app"));
        System.out.println("startsWith app: " + trie.startsWith("app"));
        trie.insert("app");
        System.out.println("search app: " + trie.search("app"));
    }
}
''', ts=r'''
class Trie {
  kids: (Trie | null)[] = new Array(26).fill(null);   // one slot per letter a to z
  end = false;

  insert(word: string): void {
    let node: Trie = this;
    for (const ch of word) {
      const i = ch.charCodeAt(0) - 97;
      if (node.kids[i] === null) node.kids[i] = new Trie();
      node = node.kids[i]!;
    }
    node.end = true;
  }

  find(s: string): Trie | null {
    let node: Trie | null = this;
    for (const ch of s) {
      node = node.kids[ch.charCodeAt(0) - 97];
      if (node === null) return null;
    }
    return node;
  }

  search(word: string): boolean { const n = this.find(word); return n !== null && n.end; }
  startsWith(prefix: string): boolean { return this.find(prefix) !== null; }
}

const trie = new Trie();
trie.insert("apple");
console.log("search apple:", trie.search("apple"));
console.log("search app:", trie.search("app"));
console.log("startsWith app:", trie.startsWith("app"));
trie.insert("app");
console.log("search app:", trie.search("app"));
''')

t.code('p_replace', py=r'''
def replace_words(dictionary, sentence):
    root = {}
    for w in dictionary:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = w
    out = []
    for word in sentence.split():
        node, rep = root, word
        for ch in word:                         # stop at the first root word on the way down
            if ch not in node:
                break
            node = node[ch]
            if "$" in node:
                rep = node["$"]
                break
        out.append(rep)
    return " ".join(out)


print(replace_words(["cat", "bat", "rat"], "the cattle was rattled by the battery"))
print(replace_words(["a", "b", "c"], "aadsfasf absbs bbab cadsfafs"))
''', js=r'''
function replaceWords(dictionary, sentence) {
  const root = new Map();
  for (const w of dictionary) {
    let node = root;
    for (const ch of w) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch);
    }
    node.set("$", w);
  }
  return sentence.split(" ").map(word => {
    let node = root;
    for (const ch of word) {                     // stop at the first root word on the way down
      if (!node.has(ch)) break;
      node = node.get(ch);
      if (node.has("$")) return node.get("$");
    }
    return word;
  }).join(" ");
}

console.log(replaceWords(["cat", "bat", "rat"], "the cattle was rattled by the battery"));
console.log(replaceWords(["a", "b", "c"], "aadsfasf absbs bbab cadsfafs"));
''', java=r'''
import java.util.*;

public class ReplaceWords {
    static class TrieNode { TrieNode[] kids = new TrieNode[26]; String root; }

    static String replaceWords(List<String> dictionary, String sentence) {
        TrieNode top = new TrieNode();
        for (String w : dictionary) {
            TrieNode node = top;
            for (char ch : w.toCharArray()) {
                if (node.kids[ch - 'a'] == null) node.kids[ch - 'a'] = new TrieNode();
                node = node.kids[ch - 'a'];
            }
            node.root = w;
        }
        StringBuilder out = new StringBuilder();
        for (String word : sentence.split(" ")) {
            TrieNode node = top;
            String rep = word;
            for (char ch : word.toCharArray()) {               // stop at the first root on the way down
                node = node.kids[ch - 'a'];
                if (node == null) break;
                if (node.root != null) { rep = node.root; break; }
            }
            if (out.length() > 0) out.append(' ');
            out.append(rep);
        }
        return out.toString();
    }

    public static void main(String[] args) {
        System.out.println(replaceWords(List.of("cat", "bat", "rat"), "the cattle was rattled by the battery"));
        System.out.println(replaceWords(List.of("a", "b", "c"), "aadsfasf absbs bbab cadsfafs"));
    }
}
''', ts=r'''
class RootNode { kids: Map<string, RootNode> = new Map(); root: string | null = null; }

function replaceWords(dictionary: string[], sentence: string): string {
  const top = new RootNode();
  for (const w of dictionary) {
    let node = top;
    for (const ch of w) {
      if (!node.kids.has(ch)) node.kids.set(ch, new RootNode());
      node = node.kids.get(ch)!;
    }
    node.root = w;
  }
  return sentence.split(" ").map(word => {
    let node: RootNode | undefined = top;
    for (const ch of word) {                     // stop at the first root word on the way down
      node = node.kids.get(ch);
      if (!node) break;
      if (node.root !== null) return node.root;
    }
    return word;
  }).join(" ");
}

console.log(replaceWords(["cat", "bat", "rat"], "the cattle was rattled by the battery"));
console.log(replaceWords(["a", "b", "c"], "aadsfasf absbs bbab cadsfafs"));
''')

t.code('p_mapsum', py=r'''
class MapSum:
    def __init__(self):
        self.root = {"#": 0}                    # "#" holds the sum of values below this node
        self.vals = {}

    def insert(self, key, val):
        delta = val - self.vals.get(key, 0)     # replacing a key only adds the difference
        self.vals[key] = val
        node = self.root
        node["#"] += delta
        for ch in key:
            node = node.setdefault(ch, {"#": 0})
            node["#"] += delta

    def sum(self, prefix):
        node = self.root
        for ch in prefix:
            if ch not in node:
                return 0
            node = node[ch]
        return node["#"]


m = MapSum()
m.insert("apple", 3)
print("sum ap:", m.sum("ap"))
m.insert("app", 2)
print("sum ap:", m.sum("ap"))
m.insert("apple", 2)
print("sum ap:", m.sum("ap"))
print("sum b:", m.sum("b"))
''', js=r'''
class MapSum {
  constructor() { this.root = { sum: 0, kids: new Map() }; this.vals = new Map(); }

  insert(key, val) {
    const delta = val - (this.vals.get(key) || 0);   // replacing a key only adds the difference
    this.vals.set(key, val);
    let node = this.root;
    node.sum += delta;
    for (const ch of key) {
      if (!node.kids.has(ch)) node.kids.set(ch, { sum: 0, kids: new Map() });
      node = node.kids.get(ch);
      node.sum += delta;
    }
  }

  sum(prefix) {
    let node = this.root;
    for (const ch of prefix) {
      if (!node.kids.has(ch)) return 0;
      node = node.kids.get(ch);
    }
    return node.sum;
  }
}

const m = new MapSum();
m.insert("apple", 3);
console.log("sum ap:", m.sum("ap"));
m.insert("app", 2);
console.log("sum ap:", m.sum("ap"));
m.insert("apple", 2);
console.log("sum ap:", m.sum("ap"));
console.log("sum b:", m.sum("b"));
''', java=r'''
import java.util.*;

public class MapSumPairs {
    static class SumNode { Map<Character, SumNode> kids = new HashMap<>(); int sum; }

    static SumNode root = new SumNode();
    static Map<String, Integer> vals = new HashMap<>();

    static void insert(String key, int val) {
        int delta = val - vals.getOrDefault(key, 0);       // replacing a key only adds the difference
        vals.put(key, val);
        SumNode node = root;
        node.sum += delta;
        for (char ch : key.toCharArray()) {
            node = node.kids.computeIfAbsent(ch, k -> new SumNode());
            node.sum += delta;
        }
    }

    static int sum(String prefix) {
        SumNode node = root;
        for (char ch : prefix.toCharArray()) {
            node = node.kids.get(ch);
            if (node == null) return 0;
        }
        return node.sum;
    }

    public static void main(String[] args) {
        insert("apple", 3);
        System.out.println("sum ap: " + sum("ap"));
        insert("app", 2);
        System.out.println("sum ap: " + sum("ap"));
        insert("apple", 2);
        System.out.println("sum ap: " + sum("ap"));
        System.out.println("sum b: " + sum("b"));
    }
}
''', ts=r'''
class SumNode { kids: Map<string, SumNode> = new Map(); sum = 0; }

class MapSum {
  root = new SumNode();
  vals: Map<string, number> = new Map();

  insert(key: string, val: number): void {
    const delta = val - (this.vals.get(key) ?? 0);   // replacing a key only adds the difference
    this.vals.set(key, val);
    let node = this.root;
    node.sum += delta;
    for (const ch of key) {
      if (!node.kids.has(ch)) node.kids.set(ch, new SumNode());
      node = node.kids.get(ch)!;
      node.sum += delta;
    }
  }

  sum(prefix: string): number {
    let node: SumNode | undefined = this.root;
    for (const ch of prefix) {
      node = node.kids.get(ch);
      if (!node) return 0;
    }
    return node.sum;
  }
}

const m = new MapSum();
m.insert("apple", 3);
console.log("sum ap:", m.sum("ap"));
m.insert("app", 2);
console.log("sum ap:", m.sum("ap"));
m.insert("apple", 2);
console.log("sum ap:", m.sum("ap"));
console.log("sum b:", m.sum("b"));
''')

t.code('p_wild', py=r'''
class WordDictionary:
    def __init__(self):
        self.root = {}

    def addWord(self, word):
        node = self.root
        for ch in word:
            node = node.setdefault(ch, {})
        node["$"] = True

    def search(self, word):
        def go(node, i):
            if i == len(word):
                return "$" in node
            ch = word[i]
            if ch == ".":                       # a dot may be any letter: try every branch
                return any(go(kid, i + 1) for k, kid in node.items() if k != "$")
            return ch in node and go(node[ch], i + 1)
        return go(self.root, 0)


d = WordDictionary()
for w in ["bad", "dad", "mad"]:
    d.addWord(w)
for q in ["pad", "bad", ".ad", "b..", "b."]:
    print(f"search {q}: {str(d.search(q)).lower()}")
''', js=r'''
class WordDictionary {
  constructor() { this.root = new Map(); }

  addWord(word) {
    let node = this.root;
    for (const ch of word) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch);
    }
    node.set("$", true);
  }

  search(word) {
    const go = (node, i) => {
      if (i === word.length) return node.has("$");
      const ch = word[i];
      if (ch === ".") {                          // a dot may be any letter: try every branch
        for (const [k, kid] of node) if (k !== "$" && go(kid, i + 1)) return true;
        return false;
      }
      return node.has(ch) && go(node.get(ch), i + 1);
    };
    return go(this.root, 0);
  }
}

const d = new WordDictionary();
for (const w of ["bad", "dad", "mad"]) d.addWord(w);
for (const q of ["pad", "bad", ".ad", "b..", "b."]) console.log(`search ${q}: ${d.search(q)}`);
''', java=r'''
public class WildcardWords {
    static class TrieNode { TrieNode[] kids = new TrieNode[26]; boolean end; }

    static TrieNode root = new TrieNode();

    static void addWord(String word) {
        TrieNode node = root;
        for (char ch : word.toCharArray()) {
            if (node.kids[ch - 'a'] == null) node.kids[ch - 'a'] = new TrieNode();
            node = node.kids[ch - 'a'];
        }
        node.end = true;
    }

    static boolean go(TrieNode node, String word, int i) {
        if (i == word.length()) return node.end;
        char ch = word.charAt(i);
        if (ch == '.') {                                   // a dot may be any letter: try every branch
            for (TrieNode kid : node.kids) if (kid != null && go(kid, word, i + 1)) return true;
            return false;
        }
        TrieNode kid = node.kids[ch - 'a'];
        return kid != null && go(kid, word, i + 1);
    }

    public static void main(String[] args) {
        for (String w : new String[]{"bad", "dad", "mad"}) addWord(w);
        for (String q : new String[]{"pad", "bad", ".ad", "b..", "b."}) System.out.println("search " + q + ": " + go(root, q, 0));
    }
}
''', ts=r'''
type WNode = Map<string, WNode>;

class WordDictionary {
  root: WNode = new Map();

  addWord(word: string): void {
    let node = this.root;
    for (const ch of word) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch)!;
    }
    node.set("$", new Map());
  }

  search(word: string): boolean {
    const go = (node: WNode, i: number): boolean => {
      if (i === word.length) return node.has("$");
      const ch = word[i];
      if (ch === ".") {                          // a dot may be any letter: try every branch
        for (const [k, kid] of node) if (k !== "$" && go(kid, i + 1)) return true;
        return false;
      }
      const kid = node.get(ch);
      return kid !== undefined && go(kid, i + 1);
    };
    return go(this.root, 0);
  }
}

const d = new WordDictionary();
for (const w of ["bad", "dad", "mad"]) d.addWord(w);
for (const q of ["pad", "bad", ".ad", "b..", "b."]) console.log(`search ${q}: ${d.search(q)}`);
''')

t.code('p_suggest', py=r'''
def suggested_products(products, search_word):
    root = {"top": []}
    for p in sorted(products):                  # sorted, so each node keeps its first three
        node = root
        for ch in p:
            node = node.setdefault(ch, {"top": []})
            if len(node["top"]) < 3:
                node["top"].append(p)
    out, node = [], root
    for ch in search_word:
        node = node.get(ch) if node else None   # once the path breaks, every later answer is empty
        out.append(node["top"] if node else [])
    return out


for row in suggested_products(["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mouse"):
    print(row)
print(suggested_products(["havana"], "tatiana"))
''', js=r'''
function suggestedProducts(products, searchWord) {
  const root = { top: [], kids: new Map() };
  for (const p of [...products].sort()) {        // sorted, so each node keeps its first three
    let node = root;
    for (const ch of p) {
      if (!node.kids.has(ch)) node.kids.set(ch, { top: [], kids: new Map() });
      node = node.kids.get(ch);
      if (node.top.length < 3) node.top.push(p);
    }
  }
  const out = [];
  let node = root;
  for (const ch of searchWord) {
    node = node ? node.kids.get(ch) : undefined;   // once the path breaks, later answers are empty
    out.push(node ? node.top : []);
  }
  return out;
}

const show = row => `[${row.map(w => `'${w}'`).join(", ")}]`;
for (const row of suggestedProducts(["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mouse")) console.log(show(row));
console.log(`[${suggestedProducts(["havana"], "tatiana").map(show).join(", ")}]`);
''', java=r'''
import java.util.*;

public class SearchSuggestions {
    static class TrieNode { TrieNode[] kids = new TrieNode[26]; List<String> top = new ArrayList<>(); }

    static List<List<String>> suggestedProducts(String[] products, String searchWord) {
        Arrays.sort(products);                            // sorted, so each node keeps its first three
        TrieNode root = new TrieNode();
        for (String p : products) {
            TrieNode node = root;
            for (char ch : p.toCharArray()) {
                if (node.kids[ch - 'a'] == null) node.kids[ch - 'a'] = new TrieNode();
                node = node.kids[ch - 'a'];
                if (node.top.size() < 3) node.top.add(p);
            }
        }
        List<List<String>> out = new ArrayList<>();
        TrieNode node = root;
        for (char ch : searchWord.toCharArray()) {
            node = node == null ? null : node.kids[ch - 'a'];   // once broken, later answers are empty
            out.add(node == null ? new ArrayList<>() : node.top);
        }
        return out;
    }

    static String show(List<String> row) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < row.size(); i++) sb.append(i > 0 ? ", " : "").append("'").append(row.get(i)).append("'");
        return sb.append("]").toString();
    }

    public static void main(String[] args) {
        for (List<String> row : suggestedProducts(new String[]{"mobile", "mouse", "moneypot", "monitor", "mousepad"}, "mouse"))
            System.out.println(show(row));
        StringBuilder all = new StringBuilder("[");
        List<List<String>> rows = suggestedProducts(new String[]{"havana"}, "tatiana");
        for (int i = 0; i < rows.size(); i++) all.append(i > 0 ? ", " : "").append(show(rows.get(i)));
        System.out.println(all.append("]"));
    }
}
''', ts=r'''
class ShopNode { top: string[] = []; kids: Map<string, ShopNode> = new Map(); }

function suggestedProducts(products: string[], searchWord: string): string[][] {
  const root = new ShopNode();
  for (const p of [...products].sort()) {        // sorted, so each node keeps its first three
    let node = root;
    for (const ch of p) {
      if (!node.kids.has(ch)) node.kids.set(ch, new ShopNode());
      node = node.kids.get(ch)!;
      if (node.top.length < 3) node.top.push(p);
    }
  }
  const out: string[][] = [];
  let node: ShopNode | undefined = root;
  for (const ch of searchWord) {
    node = node ? node.kids.get(ch) : undefined;   // once the path breaks, later answers are empty
    out.push(node ? node.top : []);
  }
  return out;
}

const show = (row: string[]): string => `[${row.map(w => `'${w}'`).join(", ")}]`;
for (const row of suggestedProducts(["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mouse")) console.log(show(row));
console.log(`[${suggestedProducts(["havana"], "tatiana").map(show).join(", ")}]`);
''')

t.code('p_wordsearch', py=r'''
def find_words(board, words):
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = w
    rows, cols, found = len(board), len(board[0]), []

    def dfs(r, c, parent):
        ch = board[r][c]
        node = parent[ch]
        if "$" in node:
            found.append(node.pop("$"))
        board[r][c] = "#"                       # mark the cell as used on this path
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] in node:
                dfs(nr, nc, node)
        board[r][c] = ch
        if not node:                            # nothing left below: cut this branch off the trie
            parent.pop(ch)

    for r in range(rows):
        for c in range(cols):
            if board[r][c] in root:
                dfs(r, c, root)
    return sorted(found)


print(find_words([list("ab"), list("cd")], ["abcb", "abdc", "acdb", "ab", "dcba"]))
print(find_words([list("oaan"), list("etae"), list("ihkr"), list("iflv")], ["oath", "pea", "eat", "rain"]))
''', js=r'''
function findWords(board, words) {
  const root = new Map();
  for (const w of words) {
    let node = root;
    for (const ch of w) {
      if (!node.has(ch)) node.set(ch, new Map());
      node = node.get(ch);
    }
    node.set("$", w);
  }
  const rows = board.length, cols = board[0].length, found = [];
  const dfs = (r, c, parent) => {
    const ch = board[r][c], node = parent.get(ch);
    if (node.has("$")) { found.push(node.get("$")); node.delete("$"); }
    board[r][c] = "#";                           // mark the cell as used on this path
    for (const [nr, nc] of [[r + 1, c], [r - 1, c], [r, c + 1], [r, c - 1]])
      if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && node.has(board[nr][nc])) dfs(nr, nc, node);
    board[r][c] = ch;
    if (node.size === 0) parent.delete(ch);      // nothing left below: cut this branch off the trie
  };
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) if (root.has(board[r][c])) dfs(r, c, root);
  return found.sort();
}

const show = a => `[${a.map(w => `'${w}'`).join(", ")}]`;
console.log(show(findWords([[..."ab"], [..."cd"]], ["abcb", "abdc", "acdb", "ab", "dcba"])));
console.log(show(findWords([[..."oaan"], [..."etae"], [..."ihkr"], [..."iflv"]], ["oath", "pea", "eat", "rain"])));
''', java=r'''
import java.util.*;

public class WordSearchII {
    static class TrieNode { Map<Character, TrieNode> kids = new HashMap<>(); String word; }

    static char[][] board;
    static List<String> found;

    static void dfs(int r, int c, TrieNode parent) {
        char ch = board[r][c];
        TrieNode node = parent.kids.get(ch);
        if (node.word != null) { found.add(node.word); node.word = null; }
        board[r][c] = '#';                                // mark the cell as used on this path
        int[][] next = {{r + 1, c}, {r - 1, c}, {r, c + 1}, {r, c - 1}};
        for (int[] p : next)
            if (p[0] >= 0 && p[0] < board.length && p[1] >= 0 && p[1] < board[0].length && node.kids.containsKey(board[p[0]][p[1]]))
                dfs(p[0], p[1], node);
        board[r][c] = ch;
        if (node.kids.isEmpty() && node.word == null) parent.kids.remove(ch);   // cut a dead branch
    }

    static List<String> findWords(String[] rows, String[] words) {
        board = new char[rows.length][];
        for (int i = 0; i < rows.length; i++) board[i] = rows[i].toCharArray();
        TrieNode root = new TrieNode();
        for (String w : words) {
            TrieNode node = root;
            for (char ch : w.toCharArray()) node = node.kids.computeIfAbsent(ch, k -> new TrieNode());
            node.word = w;
        }
        found = new ArrayList<>();
        for (int r = 0; r < board.length; r++)
            for (int c = 0; c < board[0].length; c++)
                if (root.kids.containsKey(board[r][c])) dfs(r, c, root);
        Collections.sort(found);
        return found;
    }

    static String show(List<String> a) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < a.size(); i++) sb.append(i > 0 ? ", " : "").append("'").append(a.get(i)).append("'");
        return sb.append("]").toString();
    }

    public static void main(String[] args) {
        System.out.println(show(findWords(new String[]{"ab", "cd"}, new String[]{"abcb", "abdc", "acdb", "ab", "dcba"})));
        System.out.println(show(findWords(new String[]{"oaan", "etae", "ihkr", "iflv"}, new String[]{"oath", "pea", "eat", "rain"})));
    }
}
''', ts=r'''
class BoardNode { kids: Map<string, BoardNode> = new Map(); word: string | null = null; }

function findWords(board: string[][], words: string[]): string[] {
  const root = new BoardNode();
  for (const w of words) {
    let node = root;
    for (const ch of w) {
      if (!node.kids.has(ch)) node.kids.set(ch, new BoardNode());
      node = node.kids.get(ch)!;
    }
    node.word = w;
  }
  const rows = board.length, cols = board[0].length, found: string[] = [];
  const dfs = (r: number, c: number, parent: BoardNode): void => {
    const ch = board[r][c], node = parent.kids.get(ch)!;
    if (node.word !== null) { found.push(node.word); node.word = null; }
    board[r][c] = "#";                           // mark the cell as used on this path
    for (const [nr, nc] of [[r + 1, c], [r - 1, c], [r, c + 1], [r, c - 1]])
      if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && node.kids.has(board[nr][nc])) dfs(nr, nc, node);
    board[r][c] = ch;
    if (node.kids.size === 0 && node.word === null) parent.kids.delete(ch);   // cut a dead branch
  };
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) if (root.kids.has(board[r][c])) dfs(r, c, root);
  return found.sort();
}

const show = (a: string[]): string => `[${a.map(w => `'${w}'`).join(", ")}]`;
console.log(show(findWords([[..."ab"], [..."cd"]], ["abcb", "abdc", "acdb", "ab", "dcba"])));
console.log(show(findWords([[..."oaan"], [..."etae"], [..."ihkr"], [..."iflv"]], ["oath", "pea", "eat", "rain"])));
''')

t.code('p_maxxor', py=r'''
BITS = 4                                        # these examples fit in 4 bits, LeetCode needs 30


def maximize_xor(nums, queries):
    nums = sorted(nums)
    order = sorted(range(len(queries)), key=lambda q: queries[q][1])   # answer queries by growing limit
    root, ans, i = [None, None], [0] * len(queries), 0
    for q in order:
        x, limit = queries[q]
        while i < len(nums) and nums[i] <= limit:   # add every number allowed by this limit
            node = root
            for b in range(BITS - 1, -1, -1):
                bit = (nums[i] >> b) & 1
                if node[bit] is None:
                    node[bit] = [None, None]
                node = node[bit]
            i += 1
        if i == 0:
            ans[q] = -1                         # no number is small enough
            continue
        node, best = root, 0
        for b in range(BITS - 1, -1, -1):
            want = 1 - ((x >> b) & 1)
            if node[want] is not None:
                best |= 1 << b
                node = node[want]
            else:
                node = node[1 - want]
        ans[q] = best
    return ans


print(maximize_xor([0, 1, 2, 3, 4], [[3, 1], [1, 3], [5, 6]]))
print(maximize_xor([5, 2, 4, 6, 6, 3], [[12, 4], [8, 1], [6, 3]]))
''', js=r'''
const BITS = 4;                                  // these examples fit in 4 bits, LeetCode needs 30

function maximizeXor(nums, queries) {
  nums = [...nums].sort((a, b) => a - b);
  const order = queries.map((_, q) => q).sort((a, b) => queries[a][1] - queries[b][1]);   // by limit
  const root = [null, null], ans = new Array(queries.length).fill(0);
  let i = 0;
  for (const q of order) {
    const [x, limit] = queries[q];
    while (i < nums.length && nums[i] <= limit) {   // add every number allowed by this limit
      let node = root;
      for (let b = BITS - 1; b >= 0; b--) {
        const bit = (nums[i] >> b) & 1;
        if (node[bit] === null) node[bit] = [null, null];
        node = node[bit];
      }
      i++;
    }
    if (i === 0) { ans[q] = -1; continue; }      // no number is small enough
    let node = root, best = 0;
    for (let b = BITS - 1; b >= 0; b--) {
      const want = 1 - ((x >> b) & 1);
      if (node[want] !== null) { best |= 1 << b; node = node[want]; }
      else node = node[1 - want];
    }
    ans[q] = best;
  }
  return ans;
}

console.log(`[${maximizeXor([0, 1, 2, 3, 4], [[3, 1], [1, 3], [5, 6]]).join(", ")}]`);
console.log(`[${maximizeXor([5, 2, 4, 6, 6, 3], [[12, 4], [8, 1], [6, 3]]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class MaxXorWithLimit {
    static final int BITS = 4;                  // these examples fit in 4 bits, LeetCode needs 30
    static class BitNode { BitNode[] kid = new BitNode[2]; }

    static int[] maximizeXor(int[] nums, int[][] queries) {
        Arrays.sort(nums);
        Integer[] order = new Integer[queries.length];
        for (int q = 0; q < order.length; q++) order[q] = q;
        Arrays.sort(order, (a, b) -> queries[a][1] - queries[b][1]);   // answer queries by growing limit
        BitNode root = new BitNode();
        int[] ans = new int[queries.length];
        int i = 0;
        for (int q : order) {
            int x = queries[q][0], limit = queries[q][1];
            while (i < nums.length && nums[i] <= limit) {      // add every number allowed by this limit
                BitNode node = root;
                for (int b = BITS - 1; b >= 0; b--) {
                    int bit = (nums[i] >> b) & 1;
                    if (node.kid[bit] == null) node.kid[bit] = new BitNode();
                    node = node.kid[bit];
                }
                i++;
            }
            if (i == 0) { ans[q] = -1; continue; }             // no number is small enough
            BitNode node = root;
            int best = 0;
            for (int b = BITS - 1; b >= 0; b--) {
                int want = 1 - ((x >> b) & 1);
                if (node.kid[want] != null) { best |= 1 << b; node = node.kid[want]; }
                else node = node.kid[1 - want];
            }
            ans[q] = best;
        }
        return ans;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(maximizeXor(new int[]{0, 1, 2, 3, 4}, new int[][]{{3, 1}, {1, 3}, {5, 6}})));
        System.out.println(Arrays.toString(maximizeXor(new int[]{5, 2, 4, 6, 6, 3}, new int[][]{{12, 4}, {8, 1}, {6, 3}})));
    }
}
''', ts=r'''
const BITS = 4;                                  // these examples fit in 4 bits, LeetCode needs 30
type XNode = [XNode | null, XNode | null];

function maximizeXor(input: number[], queries: number[][]): number[] {
  const nums = [...input].sort((a, b) => a - b);
  const order = queries.map((_, q) => q).sort((a, b) => queries[a][1] - queries[b][1]);   // by limit
  const root: XNode = [null, null], ans: number[] = new Array(queries.length).fill(0);
  let i = 0;
  for (const q of order) {
    const [x, limit] = queries[q];
    while (i < nums.length && nums[i] <= limit) {   // add every number allowed by this limit
      let node = root;
      for (let b = BITS - 1; b >= 0; b--) {
        const bit = (nums[i] >> b) & 1;
        if (node[bit] === null) node[bit] = [null, null];
        node = node[bit]!;
      }
      i++;
    }
    if (i === 0) { ans[q] = -1; continue; }      // no number is small enough
    let node = root, best = 0;
    for (let b = BITS - 1; b >= 0; b--) {
      const want = 1 - ((x >> b) & 1);
      if (node[want] !== null) { best |= 1 << b; node = node[want]!; }
      else node = node[1 - want]!;
    }
    ans[q] = best;
  }
  return ans;
}

console.log(`[${maximizeXor([0, 1, 2, 3, 4], [[3, 1], [1, 3], [5, 6]]).join(", ")}]`);
console.log(`[${maximizeXor([5, 2, 4, 6, 6, 3], [[12, 4], [8, 1], [6, 3]]).join(", ")}]`);
''')

# ---------------------------------------------------------------- practice
t.leet(14, 'e', 'p_lcp', title='Longest Common Prefix', url='https://leetcode.com/problems/longest-common-prefix/', diff='Easy',
       statement='<p>Return the longest starting piece that every word in the list shares. If they share nothing, return an empty string.</p>',
       example='["flower", "flow", "flight"]  →  "fl"\n["dog", "racecar", "car"]    →  ""',
       hint='Put all the words in a trie and walk down while there is only one way to go.',
       approach='<p>Insert every word. From the root, keep walking while the node has exactly one child and no word ends there. The letters on that walk are the common prefix. Comparing letters column by column also works in O(total letters), but the trie version shows why the prefix stops: the first fork or the first word end.</p>',
       time='O(total letters)', space='O(total letters)')
t.leet(208, 'e', 'p_impl', title='Implement Trie (Prefix Tree)', url='https://leetcode.com/problems/implement-trie-prefix-tree/', diff='Medium',
       statement='<p>Build a trie with insert(word), search(word), which is true only for whole words, and startsWith(prefix), which is true if any word begins with the prefix. Words use only a to z.</p>',
       example='insert("apple")\nsearch("apple")   →  true\nsearch("app")     →  false\nstartsWith("app") →  true\ninsert("app")\nsearch("app")     →  true',
       hint='Each node needs 26 child slots and one flag that says a word ends here.',
       approach='<p>Use an array of 26 children per node, indexed by letter minus "a". insert walks down, creating missing nodes, then sets the end flag. search and startsWith share one walk. search also checks the flag, startsWith only checks that the path exists.</p>',
       time='O(length) per call', space='O(total letters × 26)')
t.leet(648, 'm', 'p_replace', title='Replace Words', url='https://leetcode.com/problems/replace-words/', diff='Medium',
       statement='<p>You get a list of root words and a sentence. Replace every word in the sentence by the shortest root that starts it. Words with no root stay as they are.</p>',
       example='roots = ["cat", "bat", "rat"]\n"the cattle was rattled by the battery"\n→  "the cat was rat by the bat"',
       hint='Walk each sentence word down a trie of roots and stop at the first root you meet.',
       approach='<p>Insert every root and store the whole root at its last node. For each sentence word, walk down letter by letter. The first node that holds a root is the shortest one, so use it and stop. If the path breaks first, keep the word.</p>',
       time='O(total letters)', space='O(letters in the roots)')
t.leet(677, 'm', 'p_mapsum', title='Map Sum Pairs', url='https://leetcode.com/problems/map-sum-pairs/', diff='Medium',
       statement='<p>Design a map with insert(key, val), which adds a key or replaces its value, and sum(prefix), which returns the total of the values of all keys that start with prefix.</p>',
       example='insert("apple", 3)\nsum("ap")  →  3\ninsert("app", 2)\nsum("ap")  →  5',
       hint='Keep a running total in every node, and on a replacement add only the change.',
       approach='<p>Every node stores the sum of all values in its subtree. Remember each key\'s current value in a hash map. When a key is inserted again, compute delta = new − old and add delta to every node on its path. sum just walks to the prefix node and reads its total.</p>',
       time='O(key length) per call', space='O(total letters)')
t.leet(211, 'h', 'p_wild', title='Design Add and Search Words Data Structure', url='https://leetcode.com/problems/design-add-and-search-words-data-structure/', diff='Medium',
       statement='<p>Design a dictionary with addWord(word) and search(word). In a search, a dot "." matches any single letter.</p>',
       example='addWord("bad"), addWord("dad"), addWord("mad")\nsearch("pad")  →  false\nsearch("bad")  →  true\nsearch(".ad")  →  true\nsearch("b..")  →  true',
       hint='Letters follow one branch. A dot tries every branch.',
       approach='<p>Store words in a trie. Search recursively: a normal letter follows its child, a dot tries every child and succeeds if any of them does. At the end of the pattern, the node must mark a word end. Dots make the worst case grow with 26 to the power of the number of dots, but real tests stay small.</p>',
       time='O(length) without dots', space='O(total letters)')
t.leet(1268, 'h', 'p_suggest', title='Search Suggestions System', url='https://leetcode.com/problems/search-suggestions-system/', diff='Medium',
       statement='<p>After each letter typed of searchWord, return up to three products that start with what has been typed so far, in alphabetical order.</p>',
       example='products = ["mobile", "mouse", "moneypot", "monitor", "mousepad"], searchWord = "mouse"\nm      →  [mobile, moneypot, monitor]\nmo     →  [mobile, moneypot, monitor]\nmou    →  [mouse, mousepad]\nmous   →  [mouse, mousepad]\nmouse  →  [mouse, mousepad]',
       hint='Sort the products first, then let every trie node keep the first three words that pass through it.',
       approach='<p>Insert the products in sorted order. On the way down, each node appends the product to its list if the list has fewer than three words, so every list is already the three smallest. Typing a letter is then one step down the trie. Once the path breaks, every later answer is empty.</p>',
       time='O(total letters) to build, O(1) per typed letter', space='O(total letters)')
t.leet(212, 'x', 'p_wordsearch', title='Word Search II', url='https://leetcode.com/problems/word-search-ii/', diff='Hard',
       statement='<p>Given a grid of letters and a list of words, return every word that can be traced on the grid by moving up, down, left or right, without using a cell twice in one word.</p>',
       example='board = [ab, cd], words = [abcb, abdc, acdb, ab, dcba]\n→  [ab, abdc, acdb]   (dcba fails: b is not next to c)',
       hint='Do not search each word on its own. Put all the words in a trie and walk the grid once.',
       approach='<p>Build a trie of the words. Start a depth first search from every cell whose letter begins some word, and move only to neighbours whose letters continue a trie path. When a node marks a word, record it and clear the mark so it is not found twice. When a node has no children left, remove it from its parent so later searches never walk that dead branch again.</p>',
       time='O(cells × 4 × 3<sup>L−1</sup>) worst case, L = longest word', space='O(total letters)')
t.leet(1707, 'x', 'p_maxxor', title='Maximum XOR With an Element From Array', url='https://leetcode.com/problems/maximum-xor-with-an-element-from-array/', diff='Hard',
       statement='<p>For each query [x, m], return the maximum of x XOR y over all numbers y in nums with y ≤ m, or −1 if there is no such y.</p>',
       example='nums = [0, 1, 2, 3, 4], queries = [[3, 1], [1, 3], [5, 6]]  →  [3, 3, 7]\nnums = [5, 2, 4, 6, 6, 3], queries = [[12, 4], [8, 1], [6, 3]]  →  [15, −1, 5]',
       hint='Answer the queries in order of m, and add numbers to the binary trie only when they become allowed.',
       approach='<p>Sort nums, and sort the queries by their limit m. Before answering a query, insert every number that is at most m into a binary trie. Then walk from the top bit down, always taking the opposite bit of x when that branch exists. Answering queries offline in a clever order lets one trie serve them all.</p>',
       time='O((n + q) × 30 + q log q)', space='O(n × 30)')

# ---------------------------------------------------------------- lessons
PARTS = [
    dict(id='trie-basics', emoji='🌲', title='A trie: words that share their beginnings', html='''
<p>A <b>trie</b>, also called a prefix tree, stores words letter by letter. The root is empty. Each edge is one letter, so the path from the root to a node spells a prefix. Words that start the same way share the same path, so "car", "cart" and "cat" all use the nodes for c and a. A small flag on a node says "a whole word ends here".</p>
<div class="viz" data-viz="pk" data-pk="trie"></div>
<div class="c3" data-k="trie" data-label="Insert, search and starts with"></div>
<div class="tw"><table class="jt"><tr><th>Operation</th><th>Trie</th><th>Hash set of words</th></tr>
<tr><td>Is this word present?</td><td>O(L)</td><td>O(L) to hash it</td></tr>
<tr><td>Does any word start with this prefix?</td><td>O(L)</td><td>O(n × L), check every word</td></tr>
<tr><td>List words in a to z order</td><td>walk the tree</td><td>sort first</td></tr></table></div>
<div class="tip">L is the length of the word or prefix. A trie never depends on how many words it holds, only on how long the one you ask about is.</div>
'''),
    dict(id='autocomplete', emoji='⌨️', title='Counting prefixes and autocomplete', html='''
<p>When you type "app" into a search box, the box suggests "app", "apple" and "application". A trie makes this quick. Walk down to the node for the prefix, then explore the subtree below it in a to z order and collect whole words. If each node also counts how many words <b>pass through</b> it, you know at once how many words start with the prefix.</p>
<div class="viz" data-viz="pk" data-pk="auto"></div>
<div class="c3" data-k="autocomplete" data-label="Prefix counts and the first three suggestions"></div>
<div class="exam">Real search boxes rank suggestions by popularity, not by a to z order. A common trick stores the top few suggestions at every node, so typing a letter is a single step down the trie, as in LeetCode 1268.</div>
'''),
    dict(id='delete', emoji='✂️', title='Deleting a word and pruning branches', html='''
<p>Deleting "team" from a trie that also holds "tea" must not break "tea". Delete with recursion. Go down to the last letter and clear its end flag. On the way back up, a node can be removed only if <b>no word ends there and it has no children left</b>. The first node that still matters stops the pruning.</p>
<div class="viz" data-viz="pk" data-pk="del"></div>
<div class="c3" data-k="trie_delete" data-label="Delete with pruning, counting nodes"></div>
<div class="warn">Deleting a word that is only a prefix, like "te" here, must change nothing. Check the end flag before clearing anything.</div>
'''),
    dict(id='xor-trie', emoji='💡', title='Binary tries for maximum XOR', html='''
<p>A trie does not need letters. Write every number in binary, highest bit first, and store the bits as a path. Now ask: which stored number gives the biggest XOR with x? XOR gives a 1 where two bits differ, and a higher bit is worth more than all lower bits put together. So walk down from the top bit and <b>always take the opposite bit</b> when that branch exists.</p>
<div class="viz" data-viz="pk" data-pk="xor"></div>
<div class="c3" data-k="xortrie" data-label="Best XOR partner for each number"></div>
<span class="eq">2<sup>k</sup> &gt; 2<sup>k−1</sup> + 2<sup>k−2</sup> + … + 1 &nbsp; so one higher bit beats every lower bit together</span>
<div class="tip">The same binary trie answers "how many numbers have XOR with x below k" by keeping counts at nodes. It is a favourite of coding contests.</div>
'''),
    dict(id='radix', emoji='🗜️', title='Compressed tries (radix trees)', html='''
<p>A plain trie wastes nodes on long chains where there is only one way on, like the letters of "icundus". A <b>radix tree</b>, or compressed trie, glues every such chain into one edge that carries several letters. The words stay the same, but the number of nodes drops to at most twice the number of words.</p>
<div class="viz" data-viz="pk" data-pk="radix"></div>
<div class="c3" data-k="radix" data-label="From a letter trie to a radix tree"></div>
<div class="tip">Routers store IP address prefixes in compressed binary tries to find the longest matching route. Linux keeps its page cache in a radix tree, and the Ethereum blockchain uses a radix tree called a Merkle Patricia trie.</div>
'''),
    dict(id='grid-words', emoji='🔠', title='Many words on a grid: trie plus backtracking', html='''
<p>Finding one word on a letter grid is a backtracking search. Finding many words by running one search per word repeats the same steps again and again. Put all the words in one trie instead, and run a single walk over the grid. From a cell, step to a neighbour only if its letter continues <b>some</b> path in the trie. The moment no word continues, turn back.</p>
<div class="viz" data-viz="pk" data-pk="grid"></div>
<div class="c3" data-k="wordgrid" data-label="Find every listed word on a 4 by 4 grid"></div>
<div class="exam">Removing a word from the trie once it is found, and pruning empty branches, keeps later searches from walking paths that can no longer lead anywhere.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay. Every one of them is a trie with a small twist stored at the nodes.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Twist</th></tr>
<tr><td><a href="#lc14">14. Longest Common Prefix</a></td><td>Easy</td><td>walk while one way on</td></tr>
<tr><td><a href="#lc208">208. Implement Trie (Prefix Tree)</a></td><td>Easy</td><td>26 child slots</td></tr>
<tr><td><a href="#lc648">648. Replace Words</a></td><td>Medium</td><td>stop at the first root</td></tr>
<tr><td><a href="#lc677">677. Map Sum Pairs</a></td><td>Medium</td><td>subtree sums with deltas</td></tr>
<tr><td><a href="#lc211">211. Design Add and Search Words Data Structure</a></td><td>Hard</td><td>dots try every branch</td></tr>
<tr><td><a href="#lc1268">1268. Search Suggestions System</a></td><td>Hard</td><td>top three at each node</td></tr>
<tr><td><a href="#lc212">212. Word Search II</a></td><td>Expert</td><td>trie guided grid search</td></tr>
<tr><td><a href="#lc1707">1707. Maximum XOR With an Element From Array</a></td><td>Expert</td><td>binary trie, offline queries</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const pick = a => a[Math.floor(Math.random() * a.length)];
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

  /* a letter trie as plain objects: {id, ch, kids: {letter: node}, end, passes} with id = the prefix */
  const mk = (id, ch) => ({ id, ch, kids: {}, end: false, passes: 0 });
  const add = (root, w) => { let n = root; const path = [root.id], fresh = []; for (const ch of w) { if (!n.kids[ch]) { n.kids[ch] = mk(n.id + ch, ch); fresh.push(n.id + ch); } n = n.kids[ch]; n.passes++; path.push(n.id); } n.end = true; return { path, fresh }; };
  /* lay out an n-ary tree: leaves spread left to right, depth goes down */
  const layout = (root, w0 = 440, dy = 50) => {
    const nodes = [], edges = [], pos = {};
    let leaf = 0, maxd = 0;
    (function walk(n, d) {
      maxd = Math.max(maxd, d);
      const ks = Object.keys(n.kids).sort();
      if (!ks.length) { pos[n.id] = [leaf++, d]; return; }
      ks.forEach(k => { walk(n.kids[k], d + 1); edges.push([n.id, n.kids[k].id]); });
      const xs = ks.map(k => pos[n.kids[k].id][0]);
      pos[n.id] = [(xs[0] + xs[xs.length - 1]) / 2, d];
    })(root, 0);
    const w = Math.max(w0, leaf * 46 + 20), h = 40 + maxd * dy;
    const all = {};
    (function list(n) { all[n.id] = n; Object.values(n.kids).forEach(list); })(root);
    Object.entries(pos).forEach(([id, [x, d]]) => {
      const n = all[id];
      nodes.push([id, Math.round(leaf > 1 ? 23 + x * (w - 46) / (leaf - 1) : w / 2), 22 + d * dy, id === '' ? '·' : n.ch + (n.end ? '✓' : '')]);
    });
    return { nodes, edges, w, h };
  };
  const graph = (root, label, ncls = {}, ecls = {}, tag = {}) => { const L = layout(root); return { t: 'graph', label, w: L.w, h: L.h, nodes: L.nodes, edges: L.edges, ncls, ecls, tag }; };
  const pathE = path => Object.fromEntries(path.slice(1).map((id, i) => [path[i] + '-' + id, 'yes']));

  /* ---------- insert and search ---------- */
  D.trie = el => PK.widget(el, {
    title: 'Grow a trie, then ask it a question', sub: 'Each edge is one letter. Shared beginnings share nodes. ✓ marks a node where a whole word ends.',
    inputs: [{ k: 'w', label: 'Words', type: 'text', val: 'car cart cat dog do', w: 200 }, { k: 'q', label: 'Ask', type: 'text', val: 'ca', w: 80 },
             { k: 'm', label: 'Question', type: 'seg', val: 'word', opts: [['word', 'whole word?'], ['pre', 'prefix?']] }],
    random: () => ({ w: pick(['car cart cat dog do', 'sun sung sunny sand', 'tea ten team to', 'app apple ape bat']), q: pick(['ca', 'car', 'sun', 'te', 'ap', 'dot', 'sa']) }),
    check: v => { const ws = String(v.w).trim().toLowerCase().split(/[\s,]+/); return ws.length >= 1 && ws.length <= 6 && ws.every(x => /^[a-z]{1,6}$/.test(x)) && /^[a-z]{1,6}$/.test(String(v.q).trim().toLowerCase()) ? '' : 'Type 1 to 6 words of up to 6 letters, and a question of up to 6 letters.'; },
    frames: ({ w, q, m }) => {
      const words = String(w).trim().toLowerCase().split(/[\s,]+/), root = mk('', ''), F = [];
      q = String(q).trim().toLowerCase();
      F.push({ mood: 'think', msg: 'An empty trie is just a root. Insert the words one by one.', vars: {}, layers: [graph(root, 'The trie')] });
      let count = 1;
      for (const x of words) {
        const { path, fresh } = add(root, x);
        count += fresh.length;
        F.push({ mood: 'work', msg: fresh.length ? `Insert "${x}": ${path.length - 1 - fresh.length} letter${path.length - 1 - fresh.length === 1 ? '' : 's'} already there, ${fresh.length} new node${fresh.length === 1 ? '' : 's'}.` : `Insert "${x}": the path already exists, just mark its last node ✓.`, vars: { word: x, nodes: count }, layers: [graph(root, 'The trie', Object.assign(Object.fromEntries(path.map(id => [id, 'look'])), Object.fromEntries(fresh.map(id => [id, 'yes']))), pathE(path))] });
      }
      let n = root;
      const path = [''];
      for (const ch of q) {
        const nx = n.kids[ch];
        if (!nx) {
          F.push({ mood: 'sad', fx: 'shake', msg: `After "${q.slice(0, path.length - 1)}" there is no edge for "${ch}". No word ${m === 'pre' ? 'starts with' : 'is'} "${q}".`, vars: { asked: q }, layers: [graph(root, 'The trie', Object.assign(Object.fromEntries(path.map(id => [id, 'look'])), { [n.id]: 'no' }))] });
          return F;
        }
        n = nx; path.push(n.id);
        F.push({ mood: 'look', msg: `Follow "${ch}".`, vars: { asked: q, at: n.id }, layers: [graph(root, 'The trie', Object.fromEntries(path.map(id => [id, 'look'])), pathE(path))] });
      }
      const ok = m === 'pre' || n.end;
      F.push(ok
        ? { mood: 'wow', fx: 'rain', msg: m === 'pre' ? `The path for "${q}" exists, so at least one word starts with it (${n.passes} in fact).` : `The path ends on a ✓ node: "${q}" is a whole word.`, vars: { answer: 'yes' }, layers: [graph(root, 'The trie', Object.assign(Object.fromEntries(path.map(id => [id, 'look'])), { [n.id]: 'win' }), pathE(path))] }
        : { mood: 'sad', fx: 'shake', msg: `The path for "${q}" exists, but its last node has no ✓. "${q}" is only a prefix of other words.`, vars: { answer: 'no' }, layers: [graph(root, 'The trie', Object.assign(Object.fromEntries(path.map(id => [id, 'look'])), { [n.id]: 'no' }), pathE(path))] });
      return F;
    }
  });

  /* ---------- autocomplete ---------- */
  const AW = ['apple', 'app', 'application', 'apt', 'bat', 'bath', 'banana', 'ape'];
  D.auto = el => PK.widget(el, {
    title: 'Type a prefix, get suggestions', sub: 'Walk down to the prefix. The number under a node counts the words that pass through it. Then collect words below in a to z order.',
    inputs: [{ k: 'p', label: 'Typed so far', type: 'text', val: 'ap', w: 90 }],
    random: () => ({ p: pick(['a', 'ap', 'app', 'ba', 'bat', 'c', 'apt']) }),
    check: v => /^[a-z]{1,6}$/.test(String(v.p).trim().toLowerCase()) ? '' : 'Type 1 to 6 letters.',
    frames: ({ p }) => {
      p = String(p).trim().toLowerCase();
      const root = mk('', ''), F = [];
      AW.forEach(x => add(root, x));
      const tags = {};
      (function t(n) { if (n.id) tags[n.id] = n.passes; Object.values(n.kids).forEach(t); })(root);
      const G = (ncls, ecls) => graph(root, `Words: ${AW.join(', ')}`, ncls, ecls, tags);
      F.push({ mood: 'think', msg: `Eight words in the trie. The small number under each node counts the words that pass through it.`, vars: { typed: p }, layers: [G({})] });
      let n = root;
      const path = [''];
      for (const ch of p) {
        if (!n.kids[ch]) { F.push({ mood: 'sad', fx: 'shake', msg: `No edge for "${ch}". Nothing starts with "${p}", so there are no suggestions.`, vars: { typed: p, matches: 0 }, layers: [G(Object.assign(Object.fromEntries(path.map(id => [id, 'look'])), { [n.id]: 'no' }))] }); return F; }
        n = n.kids[ch]; path.push(n.id);
      }
      F.push({ mood: 'look', msg: `Walk "${p}": the last node says <b>${n.passes}</b> word${n.passes === 1 ? '' : 's'} start with it.`, vars: { typed: p, matches: n.passes }, layers: [G(Object.fromEntries(path.map(id => [id, 'look'])), pathE(path))] });
      const got = [], seen = Object.fromEntries(path.map(id => [id, 'look']));
      (function dfs(x) {
        if (got.length === 3) return;
        seen[x.id] = seen[x.id] === 'look' ? 'look' : 'sel';
        if (x.end) { got.push(x.id); seen[x.id] = 'win'; F.push({ mood: 'happy', msg: `"${x.id}" is a whole word: suggestion ${got.length}.`, vars: { suggestions: got.join(', ') }, layers: [G(Object.assign({}, seen))] }); }
        for (const k of Object.keys(x.kids).sort()) dfs(x.kids[k]);
      })(n);
      F.push({ mood: 'wow', fx: 'rain', msg: `Suggestions for "${p}": <b>${got.join(', ')}</b>${n.passes > 3 ? `, the first three of ${n.passes} in a to z order` : ''}.`, vars: { suggestions: got.join(', ') }, layers: [G(seen)] });
      return F;
    }
  });

  /* ---------- delete with pruning ---------- */
  D.del = el => PK.widget(el, {
    title: 'Delete a word, prune what nobody needs', sub: 'Clear the ✓ on the last letter, then climb back up removing nodes with no ✓ and no children.',
    inputs: [{ k: 'x', label: 'Delete', type: 'seg', val: 'team', opts: [['team', 'team'], ['to', 'to'], ['tea', 'tea'], ['te', 'te'], ['inn', 'inn']] }],
    frames: ({ x }) => {
      const root = mk('', ''), F = [];
      ['tea', 'ten', 'to', 'team', 'inn'].forEach(w => add(root, w));
      const G = (ncls = {}) => graph(root, 'Trie with tea, ten, to, team and inn', ncls);
      F.push({ mood: 'think', msg: `Delete "${x}". First walk down to its last letter.`, vars: {}, layers: [G()] });
      const chain = [root];
      for (const ch of x) chain.push(chain[chain.length - 1].kids[ch]);
      const last = chain[chain.length - 1];
      F.push({ mood: 'look', msg: `Reached "${x}".`, vars: {}, layers: [G(Object.fromEntries(chain.map(n => [n.id, 'look'])))] });
      if (!last.end) { F.push({ mood: 'sad', fx: 'shake', msg: `The node for "${x}" has no ✓. "${x}" is only a prefix, so nothing changes.`, vars: {}, layers: [G({ [last.id]: 'no' })] }); return F; }
      last.end = false;
      F.push({ mood: 'work', msg: `Clear the ✓ on "${x}".`, vars: {}, layers: [G({ [last.id]: 'mv' })] });
      let pruned = 0;
      for (let i = chain.length - 1; i >= 1; i--) {
        const n = chain[i], par = chain[i - 1];
        if (n.end || Object.keys(n.kids).length) { F.push({ mood: 'happy', msg: `"${n.id}" ${n.end ? 'ends another word' : 'still has children'}, so it stays. Pruning stops here.`, vars: { removed: pruned }, layers: [G({ [n.id]: 'yes' })] }); break; }
        F.push({ mood: 'work', msg: `"${n.id}" has no ✓ and no children. Remove it.`, vars: { removed: pruned + 1 }, layers: [G({ [n.id]: 'no' })] });
        delete par.kids[n.ch]; pruned++;
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `"${x}" is gone and ${pruned} node${pruned === 1 ? ' was' : 's were'} pruned. Every other word is untouched.`, vars: { removed: pruned }, layers: [G()] });
      return F;
    }
  });

  /* ---------- binary trie for XOR ---------- */
  const XN = [3, 10, 5, 25, 2, 8];
  const b5 = v => v.toString(2).padStart(5, '0');
  D.xor = el => PK.widget(el, {
    title: 'Pick the opposite bit whenever you can', sub: 'The stored numbers are 3, 10, 5, 25, 2 and 8. Walk from the top bit and try to make every XOR bit a 1.',
    inputs: [{ k: 'x', label: 'Number x', type: 'num', val: 5, min: 0, max: 31, w: 70 }],
    random: () => ({ x: rnd(0, 31) }),
    check: v => Number.isInteger(v.x) && v.x >= 0 && v.x <= 31 ? '' : 'Pick a whole number from 0 to 31.',
    frames: ({ x }) => {
      const F = [], rows = [];
      let alive = XN.slice(), partner = 0;
      const pic = (cls = {}) => [
        { t: 'bits', label: 'x in binary', v: x, n: 5, name: 'x' },
        { t: 'grid', label: 'Each bit, from the top', rows: rows.slice(), clab: ['bit', 'x has', 'want', 'took', 'numbers left'], cls },
      ];
      F.push({ mood: 'think', msg: `x = ${x} = ${b5(x)}. The stored numbers in binary are ${XN.map(b5).join(', ')}.`, vars: { partner: '?' }, layers: pic() });
      for (let b = 4; b >= 0; b--) {
        const bit = (x >> b) & 1, want = 1 - bit, ok = alive.some(v => ((v >> b) & 1) === want), took = ok ? want : bit;
        alive = alive.filter(v => ((v >> b) & 1) === took);
        partner |= took << b;
        rows.push([2 ** b, bit, want, took, alive.join(', ')]);
        F.push({ mood: ok ? 'happy' : 'sad', msg: ok ? `Bit ${2 ** b}: x has ${bit}, and a branch with ${want} exists. Take it, so this XOR bit is 1.` : `Bit ${2 ** b}: x has ${bit}, but no number left has ${want}. Take ${bit}, this XOR bit is 0.`, vars: { partner: b5(partner).slice(0, 5 - b) + '…' }, layers: pic({ [(rows.length - 1) + ',3']: ok ? 'yes' : 'no' }) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Best partner: <b>${partner}</b> = ${b5(partner)}. ${x} XOR ${partner} = <b>${x ^ partner}</b>, the largest possible with these numbers.`, vars: { partner, xor: x ^ partner }, layers: pic() });
      return F;
    }
  });

  /* ---------- radix tree ---------- */
  D.radix = el => PK.widget(el, {
    title: 'Glue the one way chains together', sub: 'A node with exactly one child and no ✓ is just a step on a chain. Merge each chain into one edge with several letters.',
    inputs: [{ k: 'w', label: 'Words', type: 'text', val: 'tea ten team to inn', w: 220 }],
    random: () => ({ w: pick(['tea ten team to inn', 'romane romanus romulus', 'test toaster toasting slow slowly', 'water watch wax']) }),
    check: v => { const ws = String(v.w).trim().toLowerCase().split(/[\s,]+/); return ws.length >= 1 && ws.length <= 5 && ws.every(x => /^[a-z]{1,8}$/.test(x)) ? '' : 'Type 1 to 5 words of up to 8 letters.'; },
    frames: ({ w }) => {
      const words = String(w).trim().toLowerCase().split(/[\s,]+/), root = mk('', ''), F = [];
      words.forEach(x => add(root, x));
      let plain = 0;
      (function c(n) { plain++; Object.values(n.kids).forEach(c); })(root);
      const chainy = n => !n.end && Object.keys(n.kids).length === 1;
      const marks = {};
      (function m(n) { if (n.id && chainy(n)) marks[n.id] = 'piv'; Object.values(n.kids).forEach(m); })(root);
      F.push({ mood: 'think', msg: `The plain letter trie has ${plain} nodes.`, vars: { nodes: plain }, layers: [graph(root, 'Letter trie')] });
      F.push({ mood: 'look', msg: `Orange nodes have one child and no ✓. Each one only passes you along, so it can be glued to the edge below it.`, vars: { 'chain nodes': Object.keys(marks).length }, layers: [graph(root, 'Letter trie', marks)] });
      /* build the radix tree: {id, label, end, kids: [...]} */
      const comp = n => Object.keys(n.kids).sort().map(k => { let lab = k, c = n.kids[k]; while (chainy(c)) { const only = Object.keys(c.kids)[0]; lab += only; c = c.kids[only]; } return { id: c.id, lab, end: c.end, kids: comp(c) }; });
      const top = comp(root);
      let count = 1, leaves = 0, maxd = 0;
      const pos = {}, nodes = [], edges = [];
      (function walk(list, d, parent) {
        list.forEach(e => { count++; maxd = Math.max(maxd, d); if (!e.kids.length) pos[e.id] = [leaves++, d]; else { walk(e.kids, d + 1, e.id); const xs = e.kids.map(k => pos[k.id][0]); pos[e.id] = [(xs[0] + xs[xs.length - 1]) / 2, d]; } edges.push([parent, e.id, e.lab]); });
      })(top, 1, 'R');
      const xs = top.map(e => pos[e.id][0]);
      pos.R = [(xs[0] + xs[xs.length - 1]) / 2, 0];
      const W = Math.max(380, leaves * 80 + 40), H = 46 + maxd * 64;
      const ends = {};
      (function e(list) { list.forEach(x => { ends[x.id] = x.end; e(x.kids); }); })(top);
      Object.entries(pos).forEach(([id, [x, d]]) => nodes.push([id, Math.round(leaves > 1 ? 30 + x * (W - 60) / (leaves - 1) : W / 2), 22 + d * 64, id === 'R' ? '·' : ends[id] ? '✓' : '']));
      F.push({ mood: 'wow', fx: 'rain', msg: `The radix tree has <b>${count}</b> nodes instead of ${plain}. Each edge now carries a whole piece of a word.`, vars: { before: plain, after: count }, layers: [{ t: 'graph', label: 'Radix tree, letters on the edges', w: W, h: H, nodes, edges, ncls: Object.fromEntries(nodes.filter(n => n[3] === '✓').map(n => [n[0], 'yes'])) }] });
      return F;
    }
  });

  /* ---------- grid walk guided by a trie ---------- */
  const BOARD = ['oaan', 'etae', 'ihkr', 'iflv'];
  D.grid = el => PK.widget(el, {
    title: 'One walk over the grid, guided by the trie', sub: 'Step to a neighbour only if its letter continues some word in the trie. A dead end means turn back at once.',
    inputs: [{ k: 'w', label: 'Words', type: 'text', val: 'oath pea eat rain', w: 200 }],
    random: () => ({ w: pick(['oath pea eat rain', 'eat tea ate oak', 'hike fit oat', 'taken thief vile']) }),
    check: v => { const ws = String(v.w).trim().toLowerCase().split(/[\s,]+/); return ws.length >= 1 && ws.length <= 5 && ws.every(x => /^[a-z]{2,6}$/.test(x)) ? '' : 'Type 1 to 5 words of 2 to 6 letters.'; },
    frames: ({ w }) => {
      const words = String(w).trim().toLowerCase().split(/[\s,]+/), root = mk('', ''), F = [];
      words.forEach(x => add(root, x));
      const rows = BOARD.map(r => r.split('')), found = [], used = {};
      let steps = 0;
      const pic = cls => [{ t: 'grid', label: `Looking for: ${words.join(', ')}`, rows, cls, sq: true }];
      F.push({ mood: 'think', msg: 'All the words sit in one trie. Start a walk from every cell whose letter begins some word.', vars: { found: '' }, layers: pic({}) });
      const dfs = (r, c, n, trail) => {
        if (steps > 60) return;
        const key = r + ',' + c;
        if (r < 0 || r > 3 || c < 0 || c > 3 || used[key]) return;
        const nx = n.kids[BOARD[r][c]];
        if (!nx) return;
        steps++;
        used[key] = true;
        const tr = trail.concat([key]), cls = Object.fromEntries(tr.map(k => [k, 'look']));
        if (nx.end && !found.includes(nx.id)) {
          found.push(nx.id);
          F.push({ mood: 'happy', fx: 'burst', msg: `"${nx.id}" is a whole word in the trie. Found it!`, vars: { found: found.join(', '), steps }, layers: pic(Object.fromEntries(tr.map(k => [k, 'yes']))) });
        } else F.push({ mood: 'work', msg: `Path "${nx.id}" is the start of a word, keep going.`, vars: { found: found.join(', '), steps }, layers: pic(Object.assign(cls, { [key]: 'cur' })) });
        for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dfs(r + dr, c + dc, nx, tr);
        used[key] = false;
      };
      for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) dfs(r, c, root, []);
      const missing = words.filter(x => !found.includes(x));
      F.push({ mood: found.length ? 'wow' : 'sad', fx: found.length ? 'rain' : 'shake', msg: `${found.length ? `Found <b>${found.join(', ')}</b>` : 'Found nothing'}${missing.length ? `. ${missing.join(', ')} cannot be traced on this grid` : ''}. The trie stopped every path that led nowhere, so only ${steps} cells were stepped on.`, vars: { found: found.join(', '), steps }, layers: pic({}) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Share the beginnings, answer prefix questions in O(length)',
    'panels': [
        {'s': [['e', '🌲'], ['t', 'c→a→t', {'b': 1}]], 'h': 'Trie', 't': 'One edge per letter.', 'more': 'O(L) insert and search.'},
        {'s': [['e', '⌨️'], ['t', 'app…', {'b': 1}]], 'h': 'Autocomplete', 't': 'Walk the prefix, list below.', 'more': 'Counts at nodes.'},
        {'s': [['e', '💡'], ['t', '0 / 1', {'b': 1}]], 'h': 'Binary trie', 't': 'Opposite bit for max XOR.', 'more': 'Top bit first.'},
        {'s': [['e', '🗜️'], ['t', 'ten|t', {'b': 1}]], 'h': 'Radix tree', 't': 'Chains glued into edges.', 'more': 'Fewer nodes.'},
    ],
    'remember': 'A trie answers questions about prefixes in time that depends only on the length of the prefix, never on how many words are stored.',
}

REAL = [
    ['🔍', 'Search boxes and phone keyboards', 'Typing a few letters shows likely words at once, because suggestions hang off the trie node for what you typed.'],
    ['🌐', 'Internet routing', 'Routers pick the longest matching address prefix for every packet, using compressed binary tries of IP prefixes.'],
    ['📝', 'Spell checkers and word games', 'Spell checkers walk a trie to suggest close words, and word game solvers prune every grid path that no word can continue.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to tries in depth. A trie stores words letter by letter, so words that start the same way share the same path. You will build one, use it for autocomplete, delete words without breaking others, find the biggest XOR with a binary trie, squeeze chains into a radix tree and find many words on a letter grid at once.'},
    {'id': 'trie-basics', 'h': 'Trie basics', 'en': 'In a trie, every edge is one letter and the path from the root spells a prefix. A flag on a node marks where a whole word ends. Searching a word or a prefix takes one step per letter, whatever the number of stored words.'},
    {'id': 'autocomplete', 'h': 'Autocomplete', 'en': 'For autocomplete, walk down to the node of the typed prefix. Every word below it starts with the prefix. Visit the children in a to z order to collect suggestions. A count stored at each node says how many words pass through it.'},
    {'id': 'delete', 'h': 'Delete', 'en': 'To delete a word, clear the end flag on its last node. Then climb back up and remove each node that has no end flag and no children. Stop at the first node that still ends a word or still has children.'},
    {'id': 'xor-trie', 'h': 'Binary trie', 'en': 'A binary trie stores numbers bit by bit from the highest bit. To find the biggest XOR with x, walk down and take the opposite bit of x whenever that branch exists. One high bit is worth more than all lower bits together, so greedy is right.'},
    {'id': 'radix', 'h': 'Radix tree', 'en': 'A radix tree is a compressed trie. A node with one child and no word ending is only a step on a chain, so each chain is glued into one edge with several letters. The words stay the same but there are far fewer nodes.'},
    {'id': 'grid-words', 'h': 'Words on a grid', 'en': 'To find many words on a letter grid, put them all in one trie and walk the grid once. Move to a neighbour only if its letter continues a trie path. As soon as no word continues, turn back.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from longest common prefix to maximum XOR with a limit. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every solution line by line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each problem, decide what each trie node should remember: an end flag, a count, a sum, the top three words, or a whole word. Then walk the trie one letter at a time. Open the hint if you are stuck.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'What does one edge of a letter trie stand for?', 'o': ['A whole word', 'One letter', 'A number of words', 'A pointer to the root'], 'a': 1, 'hint': 'Paths spell words.', 'why': 'Each edge carries one letter, so a path from the root spells a prefix.'},
    {'lv': 'e', 'q': 'A trie holds "car" and "cart". Why does searching "ca" return false?', 'o': ['The path is missing', 'The node for "ca" has no end of word flag', 'Tries cannot hold 2 letter words', 'It returns true'], 'a': 1, 'hint': 'Prefix versus whole word.', 'why': 'The path exists, but no word ends at that node, so it is only a prefix.'},
    {'lv': 'e', 'q': 'Searching a word of length L in a trie with n words takes about how long?', 'o': ['O(n)', 'O(L)', 'O(n × L)', 'O(log n)'], 'a': 1, 'hint': 'One step per letter.', 'why': 'The walk moves down one node per letter and never looks at other words.'},
    {'lv': 'e', 'q': 'Which question is a trie much faster at than a hash set of words?', 'o': ['Is this exact word present?', 'Does any word start with this prefix?', 'How many words are there?', 'Which word is longest?'], 'a': 1, 'hint': 'A hash set only knows whole words.', 'why': 'A hash set must check every word for a prefix, while a trie just walks the prefix.'},
    {'lv': 'm', 'q': 'Deleting "team" when "tea" is also stored. Which node stops the pruning?', 'o': ['The root', 'The node for "tea", because a word ends there', 'The node for "t"', 'Nothing stops it'], 'a': 1, 'hint': 'Prune only nodes with no flag and no children.', 'why': 'The "tea" node still ends a word, so it and everything above it must stay.'},
    {'lv': 'm', 'q': 'In a binary trie for max XOR, why start from the highest bit?', 'o': ['It is shorter', 'A 1 in a higher bit is worth more than all lower bits together', 'Numbers are stored backwards', 'Any order works the same'], 'a': 1, 'hint': '16 is more than 8 + 4 + 2 + 1.', 'why': 'Winning the highest differing bit decides the comparison, so greedy from the top is correct.'},
    {'lv': 'm', 'q': 'How does autocomplete list suggestions in a to z order?', 'o': ['Sort at the end only', 'Visit children in letter order during the walk below the prefix', 'Use a queue', 'It cannot'], 'a': 1, 'hint': 'Depth first, smallest letter first.', 'why': 'A depth first walk that tries children from a to z meets words in alphabetical order.'},
    {'lv': 'm', 'q': 'What does a radix tree merge?', 'o': ['Words that are equal', 'Chains of nodes with one child and no word end', 'All leaves', 'The root and its children'], 'a': 1, 'hint': 'Nodes that only pass you along.', 'why': 'Such a chain carries no choices, so it can become a single edge with several letters.'},
    {'lv': 'h', 'q': 'For Word Search II, why build one trie instead of searching each word alone?', 'o': ['It uses less code', 'Shared prefixes are explored once, and dead paths stop early for all words', 'Tries are always faster', 'The grid becomes smaller'], 'a': 1, 'hint': 'Many words start the same way.', 'why': 'One walk serves every word, and a letter that continues no word ends that path for all of them.'},
    {'lv': 'h', 'q': 'In Map Sum Pairs, a key is inserted again with a new value. What is added along its path?', 'o': ['The new value', 'new value − old value', 'Nothing', 'Twice the new value'], 'a': 1, 'hint': 'The old value is already counted.', 'why': 'Adding only the difference keeps every subtree sum correct.'},
    {'lv': 'h', 'q': 'A trie node uses an array of 26 children. What is the memory risk?', 'o': ['None', 'Many empty slots when few letters follow each node', 'It cannot store z', 'It is slower to search'], 'a': 1, 'hint': 'Most nodes have one or two children.', 'why': 'Each node reserves 26 slots, mostly empty. A hash map of children saves memory at some speed cost.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'root = {}\nfor w in ["to", "tea", "ten"]:\n    node = root\n    for ch in w:\n        node = node.setdefault(ch, {})\nprint(len(root["t"]))', 'o': ['1', '2', '3', '0'], 'a': 1, 'hint': 'What letters follow t?', 'why': 'After t come o and e, so the t node has 2 children.'},
    {'lv': 'x', 'q': 'For LeetCode 1707, why sort the queries by their limit m?', 'o': ['To print them in order', 'So numbers enter the trie only once, as they become allowed', 'Sorting is required by the judge', 'To remove duplicates'], 'a': 1, 'hint': 'Limits only grow in that order.', 'why': 'With growing limits, every number is inserted once and every query sees exactly the allowed numbers.'},
    {'lv': 'x', 'q': 'A radix tree holds n words. At most how many nodes can it have?', 'o': ['n', 'About 2n', 'n²', 'Unlimited'], 'a': 1, 'hint': 'Every inner node is a fork or a word end.', 'why': 'With no one child chains left, every inner node branches or ends a word, which bounds the count at about 2n.'},
    {'lv': 'x', 'q': 'Which real system uses a compressed binary trie to pick the longest matching prefix?', 'o': ['A spreadsheet', 'An internet router', 'A music player', 'A calculator'], 'a': 1, 'hint': 'Every packet needs a route.', 'why': 'Routers match each destination address against stored prefixes and pick the longest match.'},
    {'lv': 'x', 'q': 'Search with dots in LeetCode 211: what makes the worst case slow?', 'o': ['Long words', 'Each dot may try up to 26 branches', 'The root has no children', 'Deleting words'], 'a': 1, 'hint': 'A dot matches any letter.', 'why': 'Every dot can fan out to all children, so k dots can explore up to 26 to the power k paths.'},
]

CALC = [
    {'lv': 'e', 'q': 'Insert car, cart, cat, dog and do into an empty trie. How many nodes are there, counting the root?', 'ans': '9', 'hint': 'Count c, ca, car, cart, cat, then d, do, dog.', 'steps': ['c, ca, car, cart, cat: 5 nodes', 'd, do, dog: 3 nodes', '<span class="eq">5 + 3 + 1 root = 9</span>']},
    {'lv': 'e', 'q': 'How many child slots does a node of a lowercase letter trie with arrays have?', 'ans': '26', 'hint': 'a to z.', 'steps': ['One slot per letter of the alphabet.']},
    {'lv': 'm', 'q': 'Words apple, app, application, apt, bat, bath, banana. How many of them start with "ap"?', 'ans': '4', 'hint': 'Count the words that pass through the "ap" node.', 'steps': ['apple, app, application and apt.']},
    {'lv': 'm', 'q': 'A trie holds tea, ten, to and team. How many nodes are removed when team is deleted?', 'ans': '1', 'hint': 'tea still needs its nodes.', 'steps': ['Only the node for the final m has no word end and no children.']},
    {'lv': 'h', 'q': 'What is the largest XOR of any two numbers in [3, 10, 5, 25, 2, 8]?', 'ans': '28', 'hint': 'Try 5 with 25.', 'steps': ['<span class="eq">5 = 00101, 25 = 11001</span>', '<span class="eq">00101 XOR 11001 = 11100 = 28</span>']},
    {'lv': 'h', 'q': 'Map Sum: insert apple 3, insert app 2, then insert apple 2. What is sum("ap")?', 'ans': '4', 'hint': 'apple now has value 2.', 'steps': ['apple changes from 3 to 2, a delta of −1.', '<span class="eq">2 + 2 = 4</span>']},
    {'lv': 'x', 'q': 'A binary trie stores 1000 numbers of 30 bits. At most how many nodes does it have, not counting the root?', 'ans': '30000', 'hint': 'Each number adds at most one node per bit.', 'steps': ['<span class="eq">1000 × 30 = 30000</span>', 'Shared top bits make the real count smaller.']},
    {'lv': 'x', 'q': 'A word of 4 letters is searched with 2 dots in a full trie where every node has 26 children. How many paths can the search try at most?', 'ans': '676', 'hint': 'Each dot fans out into 26.', 'steps': ['<span class="eq">26 × 26 = 676</span>', 'The plain letters follow one branch each.']},
]

TALK = {
    'trie-basics': 'A trie is a tree built for words. The root is empty, and every edge carries one letter. Walk from the root along c, then a, then r, and you have spelled car. Now insert cart. Its first three letters already exist, so only one new node is added for the t. Insert cat, and it reuses c and a, adding a single node. That is the big idea: words that begin the same way share the same path. Each node also has a small flag that says whether a whole word ends there. That flag is how a trie tells the word car apart from the prefix ca. To search a word, walk its letters. If an edge is missing, the word is absent. If you reach the end, check the flag. To ask whether any word starts with a prefix, you only need the path to exist. Both take one step per letter, however many words you store.',
    'autocomplete': 'Every time you type into a search box, it tries to guess the rest. A trie makes those guesses cheap. First walk down the letters you typed, say a, p. Every word stored below that node starts with ap, and nothing outside it does. To list them in alphabetical order, do a depth first walk that always tries the children from a to z, and collect each node that ends a word. Stop after three if you only want three suggestions. A second trick is a counter in every node. Each time a word is inserted, add one to every node on its path. Then the node for ap knows at once that four words start with it, without visiting them. In the animation, typing a, p walks two steps, and the suggestions come out as ape, app and apple, the first three in alphabetical order.',
    'delete': 'Deleting from a trie needs care, because words share nodes. Suppose the trie holds tea, ten, to and team, and we delete team. First walk down to the m and clear its end flag. Now climb back up. The m node has no flag and no children, so nothing needs it, and we remove it. Next is the a of tea. It has a flag, because tea is still a word, so it must stay, and the pruning stops right there. If we delete to instead, the o node goes, but t stays because e still hangs below it. What if someone asks to delete te? Its node exists, but it has no end flag, because te was never inserted as a word. The right answer is to change nothing at all. Writing delete with recursion makes the climb back up natural, since each call returns whether its node can be removed.',
    'xor-trie': 'A trie does not have to hold letters. Write each number in binary, top bit first, and store the bits as a path, with zero and one as the only two edges. Now we can answer a classic question: which stored number gives the biggest XOR with x? XOR gives a one wherever two bits differ. And a one in a high bit is worth more than every lower bit added together, because sixteen is bigger than eight plus four plus two plus one. So walk down from the top bit. At each level, look at x\'s bit and try to go the opposite way. If that branch exists, this bit of the answer becomes one. If not, take the only branch there is. After five levels you have the best partner. In the animation with x equal to five, the walk picks twenty five, and five XOR twenty five is twenty eight.',
    'radix': 'A plain trie can waste a lot of nodes. Think of the word rubicundus. After rubic, there is no other word to share with, so the trie spends one node on each of the remaining letters, a long chain where every node has exactly one child. Such a node never offers a choice. It only passes you along. A radix tree, also called a compressed trie, glues each chain into a single edge that carries several letters, like the label undus. The stored words do not change, and searching still follows the letters, but there are far fewer nodes. In fact a radix tree never has more than about twice as many nodes as words. This matters in the real world. Routers keep internet address prefixes in compressed binary tries to route every packet, and the Linux kernel keeps its page cache in a radix tree.',
    'grid-words': 'Here is a word game. You have a four by four grid of letters and a list of words, and you must find which words can be traced by moving up, down, left or right without reusing a cell. Searching each word on its own repeats a lot of work, because many words start with the same letters. Instead, put every word into a single trie. Then start a depth first walk from each cell. You may step to a neighbour only if its letter continues some path in the trie. The moment a letter does not continue any word, turn back right away. Whenever you land on a node that ends a word, you have found it. In the animation, the words oath and eat are found, while pea and rain cannot be traced on this grid. Because the trie cuts off every hopeless path, the walk only steps on a small number of cells.',
    'leetcode': 'The LeetCode problems in this chapter are all tries with one extra idea stored at the nodes. The easy ones are longest common prefix, which walks down while there is only one way on, and implement trie, the classic insert, search and starts with. The medium ones are replace words, which stops at the first root on the way down, and map sum pairs, which keeps a running sum in every node and adds only the change when a key is replaced. The hard ones are add and search words, where a dot tries every branch, and search suggestions, which stores the top three products at every node. The expert ones are word search two, a trie guided walk over a grid, and maximum XOR with a limit, a binary trie with queries answered in a clever order. Each one is solved in four languages, and you can replay every line.',
}

T = t.finish({
    'slug': 'tries', 'title': 'Tries in Depth', 'short': 'Tries in depth', 'emoji': '🌲', 'topic': 'tries', 'prefix': 'dsatrie',
    'module': ('🌳', 'Trees and graphs'),
    'lead': 'Store words letter by letter so that words with the same beginning share one path. Build a trie, power an autocomplete box, delete words without breaking others, find the biggest XOR with a binary trie, squeeze chains into a radix tree and find many words on a grid in one walk.',
    'desc': 'Tries in DSA: prefix trees with insert, search and starts with, prefix counts and autocomplete, deletion with pruning, binary tries for maximum XOR, compressed radix trees and Word Search II, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 25,
    'summary': 'Prefix trees with insert, search and starts with, prefix counts and autocomplete, deletion with pruning, binary tries for maximum XOR, compressed radix trees and trie guided grid search. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['trie', 'prefix tree', 'digital tree', 'autocomplete', 'prefix count', 'starts with', 'delete from trie', 'binary trie', 'xor trie', 'maximum xor', 'radix tree', 'compressed trie', 'patricia trie', 'word search ii', 'longest common prefix', 'replace words', 'search suggestions'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('trees', 'trees', '🌲 Trees'),
    'next': ('heaps', 'heaps', '⛰️ Heaps in depth'),
})
