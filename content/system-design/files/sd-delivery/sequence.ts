// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "sequence" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node sequence.ts (Node.js 22.18 or newer).

/** The leader of one partition. For each producer it remembers the last number it has taken. */
class Partition {
  log: string[] = [];
  last = new Map<string, number>();

  append(producer: string, number: number, value: string): string {
    const last = this.last.get(producer) ?? -1;
    if (number <= last) return "known, not written again";
    if (number > last + 1) return `refused, number ${last + 1} is missing`;
    this.log.push(value);
    this.last.set(producer, number);
    return `written at ${this.log.length - 1}`;
  }
}

const p = new Partition();
console.log("m0:         ", p.append("P7", 0, "m0"));
console.log("m1:         ", p.append("P7", 1, "m1"), "(the answer gets lost)");
console.log("m1 again:   ", p.append("P7", 1, "m1"));
console.log("m3 too soon:", p.append("P7", 3, "m3"));
console.log("m2:         ", p.append("P7", 2, "m2"));
console.log("m3 again:   ", p.append("P7", 3, "m3"));
console.log(p.log);

// The program is started again. It gets a new producer id and sends m3 once more.
console.log("after a restart:", p.append("P8", 0, "m3"));
console.log(p.log);
