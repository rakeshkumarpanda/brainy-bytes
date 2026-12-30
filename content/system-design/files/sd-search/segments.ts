// 2.7 Search and typeahead
// Program "segments" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node segments.ts (Node.js 22.18 or newer).

// A tiny index made of segments that never change. New pages wait in a buffer until a refresh.
type Lists = Map<string, number[]>;                     // word -> the pages that contain it

class Index {
  buffer = new Map<number, string[]>();
  segments: Lists[] = [];
  deleted = new Set<number>();
  next = 0;

  add(text: string): number {
    this.buffer.set(this.next, text.split(" "));
    return this.next++;
  }

  delete(page: number): void {
    this.buffer.delete(page);
    this.deleted.add(page);                             // the segments stay as they are
  }

  refresh(): void {
    if (this.buffer.size === 0) return;
    const lists: Lists = new Map();
    for (const [page, text] of this.buffer) {
      for (const word of new Set(text)) lists.set(word, [...(lists.get(word) ?? []), page]);
    }
    this.segments.push(lists);                          // written once, never changed again
    this.buffer = new Map();
  }

  merge(): void {
    const together: Lists = new Map();
    for (const lists of this.segments) {                // old to new, so the lists stay sorted
      for (const [word, pages] of lists) {
        const alive = pages.filter((p) => !this.deleted.has(p));
        together.set(word, [...(together.get(word) ?? []), ...alive]);
      }
    }
    this.segments = [together];
    this.deleted = new Set();
  }

  search(word: string): number[] {
    return this.segments.flatMap((lists) => lists.get(word) ?? []).filter((p) => !this.deleted.has(p));
  }
}

const index = new Index();

function show(what: string): void {
  const size = index.segments.reduce((sum, lists) => sum + [...lists.values()].flat().length, 0);
  const found = `[${index.search("teapot").join(", ")}]`;
  console.log(`${what.padEnd(26)} teapot: ${found.padEnd(13)} segments ${index.segments.length}, entries ${size}, deleted ${index.deleted.size}`);
}

index.add("red teapot");
show("added a page");
index.refresh();
show("refresh");
for (const text of ["blue teapot", "blue cup"]) index.add(text);
index.refresh();
show("two more and a refresh");
index.delete(0);
index.add("green teapot");                              // a change is a delete and an add
index.refresh();
show("page 0 became page 3");
index.merge();
show("merge");
