// 4.3 Consistency: what readers may expect
// Program "causal" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node causal.js (Node.js 22 or newer).

// A copy that shows a message only when everything that its writer had seen is there too.

class Copy {
  shown = [];
  waiting = [];

  constructor(careful) {
    this.careful = careful;
  }

  receive(message) {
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

const lost = { name: "A: I lost my ring", needs: [] };
const found = { name: "A: I found it", needs: ["A: I lost my ring"] };
const nice = { name: "B: how wonderful", needs: ["A: I lost my ring", "A: I found it"] };
const cat = { name: "C: my cat sleeps", needs: [] };

const arrivals = [lost, nice, cat, found];     // the order in which the messages reach Tokyo
for (const careful of [false, true]) {
  const tokyo = new Copy(careful);
  console.log(careful ? "causal copy:" : "simple copy:");
  for (const message of arrivals) {
    tokyo.receive(message);
    console.log(`   ${message.name.slice(3).padEnd(15)} arrives, readers see: ${tokyo.shown.map(s => s.slice(3)).join(" | ")}`);
  }
}
