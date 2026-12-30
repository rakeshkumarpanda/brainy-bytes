//@note A Set of JavaScript cannot find an equal pair again, because two arrays with the same content are two different things. So the basket keeps a Map from the tag to the thing. That works because no tag is ever used twice.
type Counts = Record<string, number>;

function merge(a: Counts, b: Counts): Counts {             // the larger number in each place
  const all = { ...a };
  for (const [device, n] of Object.entries(b)) all[device] = Math.max(all[device] ?? 0, n);
  return all;
}

const sum = (counts: Counts) => Object.values(counts).reduce((a, b) => a + b, 0);

/** The items in every possible order. */
function* permutations(items: number[]): Generator<number[]> {
  if (items.length === 0) yield [];
  for (let i = 0; i < items.length; i++) {
    for (const rest of permutations(items.toSpliced(i, 1))) yield [items[i], ...rest];
  }
}

// three phones counted alone. Likes and withdrawn likes are kept apart.
const plus: Counts[] = [{ a: 5 }, { b: 2 }, { c: 4 }];
const minus: Counts[] = [{ a: 1 }, {}, { c: 1 }];

const results = new Set<number>();
for (const order of permutations([0, 1, 2, 0])) {          // phone 0 even sends its state twice
  let p: Counts = {}, m: Counts = {};
  for (const i of order) {
    p = merge(p, plus[i]);
    m = merge(m, minus[i]);
  }
  results.add(sum(p) - sum(m));
}
console.log("counter, all orders give:", [...results]);

// a shopping basket: every added thing gets a tag of its own, a removal lists the tags that it has seen
class Basket {
  added = new Map<string, string>();                       // tag -> thing
  removed = new Set<string>();                             // tags

  add(thing: string, tag: string): void {
    this.added.set(tag, thing);
  }

  remove(thing: string): void {
    for (const [tag, name] of this.added) if (name === thing) this.removed.add(tag);
  }

  merge(other: Basket): void {
    for (const [tag, thing] of other.added) this.added.set(tag, thing);
    for (const tag of other.removed) this.removed.add(tag);
  }

  things(): string[] {
    const left = [...this.added].filter(([tag]) => !this.removed.has(tag));
    return [...new Set(left.map(([, thing]) => thing))].sort();
  }
}

const phone = new Basket(), laptop = new Basket();
phone.add("milk", "p1");
phone.add("tea", "p2");
laptop.merge(phone);
console.log("both see:", laptop.things());
phone.remove("milk");                                      // on the phone, without a network
laptop.add("milk", "l1");                                  // at the same time on the laptop
laptop.remove("tea");
phone.merge(laptop);
laptop.merge(phone);
console.log("phone: ", phone.things(), " laptop:", laptop.things());
phone.remove("milk");
laptop.merge(phone);
console.log("after one more removal:", laptop.things(), " tags kept:", laptop.added.size, "added,", laptop.removed.size, "removed");
