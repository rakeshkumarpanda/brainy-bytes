//@note A Map cannot find a pair by its content, so the name of a letter is a text such as "7 asha", and the letter carries its number and its person too. The Map keeps each name once, so merging twice changes nothing.
// Letters with names. To merge two copies means to put their letters together.
type Letter = { clock: number; who: string; after: string; ch: string };       // number and person make the name
type Letters = Map<string, Letter>;
const START = "";
const nameOf = (letter: Letter) => `${letter.clock} ${letter.who}`;

function show(letters: Letters, deleted: Set<string>): string {
  let out = "";
  const walk = (name: string) => {
    if (name !== START && !deleted.has(name)) out += letters.get(name)!.ch;
    const children = [...letters.values()].filter((letter) => letter.after === name);
    children.sort((a, b) => b.clock - a.clock || (a.who < b.who ? 1 : -1));    // the newest name first
    for (const child of children) walk(nameOf(child));
  };
  walk(START);
  return out;
}

function typed(who: string, clock: number, after: string, word: string): Letters {
  const letters: Letters = new Map();
  for (const ch of word) {
    clock += 1;
    const letter = { clock, who, after, ch };
    letters.set(nameOf(letter), letter);
    after = nameOf(letter);
  }
  return letters;
}

function permutations<T>(items: T[]): T[][] {
  if (items.length === 0) return [[]];
  return items.flatMap((first, i) => permutations(items.toSpliced(i, 1)).map((rest) => [first, ...rest]));
}

const nobody = new Set<string>();
const base = typed("asha", 0, START, "Hi you");                    // names "1 asha" to "6 asha"
const asha = typed("asha", 6, "2 asha", " dear");                  // after the i, offline
const ben = typed("ben", 6, "2 asha", ", all");
const gone = new Set(["4 asha", "5 asha", "6 asha"]);              // Ben also deletes "you"
console.log("asha sees ", show(new Map([...base, ...asha]), nobody));
console.log("ben sees  ", show(new Map([...base, ...ben]), gone));

const parts: [Letters, Set<string>][] = [[base, nobody], [asha, nobody], [ben, nobody], [new Map(), gone], [asha, nobody]];     // asha comes twice
const results = new Set<string>();
let letters: Letters = new Map(), deleted = new Set<string>();
for (const order of permutations(parts)) {
  letters = new Map();
  deleted = new Set();
  for (const [more, dead] of order) {
    letters = new Map([...letters, ...more]);
    deleted = new Set([...deleted, ...dead]);
  }
  results.add(show(letters, deleted));
}
console.log("all 120 orders of arrival give:", [...results]);
console.log("letters kept for", show(letters, deleted).length, "visible ones:", letters.size);
