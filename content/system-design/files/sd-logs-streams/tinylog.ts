// 5.1 Logs, Kafka and brokers
// Program "tinylog" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node tinylog.ts (Node.js 22.18 or newer).

// A model of a log broker in plain TypeScript. It is not Kafka, but the rules are the same.
class Log {
  events: string[] = [];
  first = 0;                                   // the offset of the oldest event that is still kept
  places = new Map<string, number>();          // reader -> next offset

  write(event: string): number {
    this.events.push(event);
    return this.first + this.events.length - 1;
  }

  read(reader: string, most = 3): string {
    const place = Math.max(this.places.get(reader) ?? 0, this.first);
    const batch = this.events.slice(place - this.first).slice(0, most);
    this.places.set(reader, place + batch.length);
    return `(${place}, [${batch.join(", ")}])`;
  }

  keepOnly(count: number): void {
    const gone = Math.max(0, this.events.length - count);
    this.events.splice(0, gone);
    this.first += gone;
  }
}

const log = new Log();
for (let n = 1; n < 8; n++) log.write(`order ${n}`);
console.log("invoices  ", log.read("invoices"));
console.log("invoices  ", log.read("invoices"));
console.log("statistics", log.read("statistics"));
log.keepOnly(4);
console.log("after the clean-up the log starts at offset", log.first);
console.log("invoices  ", log.read("invoices"));
console.log("newcomer  ", log.read("newcomer"));
console.log("written at", log.write("order 8"));
