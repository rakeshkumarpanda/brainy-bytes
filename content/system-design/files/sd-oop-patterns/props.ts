// 8.13 Object oriented design and patterns
// Program "props" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node props.ts (Node.js 22.18 or newer).

// A list that counts how many dishes were ever added. First by inheritance, then by composition.
class CountingList extends Array<string> {
  added = 0;

  push(dish: string): number {
    this.added += 1;
    return super.push(dish);
  }
}

class Menu {
  #dishes: string[] = [];
  added = 0;

  add(dish: string): void {
    this.added += 1;
    this.#dishes.push(dish);
  }

  addAll(dishes: string[]): void {
    for (const dish of dishes) this.add(dish);
  }

  get length(): number {
    return this.#dishes.length;
  }
}

const a = new CountingList();
a.push("soup");
a.splice(1, 0, "rice", "fish");
a[3] = "cake";
console.log("inheritance: holds", a.length, "and counted", a.added);

const b = new Menu();
b.add("soup");
b.addAll(["rice", "fish", "cake"]);
console.log("composition: holds", b.length, "and counted", b.added);
console.log("can somebody clear it:", "splice" in a, "splice" in b);
