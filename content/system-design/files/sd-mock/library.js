// 8.16 Mock interviews and the final exam
// Program "library" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node library.js (Node.js 22 or newer).

// The core of the library task: copies, loans and a fair line of waiting readers.
class Library {
  titles;
  days;
  hold;

  constructor(copies, days = 14, hold = 3) {
    this.titles = new Map(Object.entries(copies).map(([title, free]) => [title, { free, loans: new Map(), line: [], kept: new Map() }]));
    this.days = days;
    this.hold = hold;
  }

  borrow(who, title, today) {
    const t = this.titles.get(title);
    if (!t) return "no";
    this.expire(t, today);
    if (t.loans.has(who)) return "no";
    if (t.kept.has(who)) {                            // a copy was laid aside for this reader
      t.kept.delete(who);
    } else if (t.free > 0) {
      t.free--;
    } else {
      if (!t.line.includes(who)) t.line.push(who);
      return `place ${t.line.indexOf(who) + 1} in line`;
    }
    t.loans.set(who, today + this.days);
    return `until day ${today + this.days}`;
  }

  giveBack(who, title, today) {
    const t = this.titles.get(title);
    if (!t?.loans.delete(who)) return "no";
    this.passOn(t, today);
    return "thanks";
  }

  passOn(t, today) {     // the next in line, or the shelf
    const next = t.line.shift();
    if (next) t.kept.set(next, today + this.hold);
    else t.free++;
  }

  expire(t, today) {     // laid aside and not fetched in time
    for (const [who, last] of [...t.kept]) {
      if (last >= today) continue;
      t.kept.delete(who);
      this.passOn(t, today);
    }
  }

  copies(title) {                     // always true: this number never changes
    const t = this.titles.get(title);
    return t ? t.free + t.loans.size + t.kept.size : 0;
  }
}

const lib = new Library({ Momo: 1 });
const steps = [["borrow", "Ada", 1], ["borrow", "Ben", 2], ["borrow", "Cem", 3], ["give_back", "Ada", 9],
  ["borrow", "Dia", 10], ["borrow", "Cem", 13], ["give_back", "Ben", 14], ["borrow", "Ben", 14]];
for (const [act, who, day] of steps) {
  const answer = act === "borrow" ? lib.borrow(who, "Momo", day) : lib.giveBack(who, "Momo", day);
  console.log(`day ${String(day).padStart(2)} ${who} ${act.padEnd(9)} ${answer.padEnd(16)} copies ${lib.copies("Momo")}`);
}
