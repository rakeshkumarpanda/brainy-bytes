// 4.3 Consistency: what readers may expect
// Program "causal" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node causal.ts (Node.js 22.18 or newer).

// A copy that shows a message only when everything that its writer had seen is there too.
type Message = { name: string; needs: string[] };

class Copy {
  readonly careful: boolean;
  readonly shown: string[] = [];
  private waiting: Message[] = [];

  constructor(careful: boolean) {
    this.careful = careful;
  }

  receive(message: Message): void {
    this.waiting.push(message);
    let moved = true;
    while (moved) {                            // one arrival may set free several others
      moved = false;
      for (const m of [...this.waiting]) {
        if (!this.careful || m.needs.every(n => this.shown.includes(n))) {
          this.waiting = this.waiting.filter(w => w !== m);
          this.shown.push(m.name);
          moved = true;
        }
      }
    }
  }
}

const lost: Message = { name: "A: I lost my ring", needs: [] };
const found: Message = { name: "A: I found it", needs: ["A: I lost my ring"] };
const nice: Message = { name: "B: how wonderful", needs: ["A: I lost my ring", "A: I found it"] };
const cat: Message = { name: "C: my cat sleeps", needs: [] };

const arrivals = [lost, nice, cat, found];     // the order in which the messages reach Tokyo
for (const careful of [false, true]) {
  const tokyo = new Copy(careful);
  console.log(careful ? "causal copy:" : "simple copy:");
  for (const message of arrivals) {
    tokyo.receive(message);
    console.log(`   ${message.name.slice(3).padEnd(15)} arrives, readers see: ${tokyo.shown.map(s => s.slice(3)).join(" | ")}`);
  }
}
