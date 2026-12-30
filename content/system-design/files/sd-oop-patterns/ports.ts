// 8.13 Object oriented design and patterns
// Program "ports" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ports.ts (Node.js 22.18 or newer).

// The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.
interface Clock {
  hour(): number;
}

interface Sender {
  send(to: string, text: string): void;
}

type Guest = { name: string; cents: number };

class Reminder {
  #clock: Clock;
  #sender: Sender;

  constructor(clock: Clock, sender: Sender) {
    this.#clock = clock;
    this.#sender = sender;
  }

  run(guests: Guest[]): string {
    const hour = this.#clock.hour();
    if (hour < 9 || hour >= 20) return "too late for messages";
    for (const { name, cents } of guests) {
      if (cents < 300) this.#sender.send(name, `Your card has ${(cents / 100).toFixed(2)} left`);
    }
    return "done";
  }
}

const fixedClock = (hour: number): Clock => ({ hour: () => hour });     // for tests: the hour is what we say

class Notebook implements Sender {                                      // for tests: writes down instead of sending
  sent: [to: string, text: string][] = [];
  send(to: string, text: string): void { this.sent.push([to, text]); }
}

const guests: Guest[] = [{ name: "Mira", cents: 550 }, { name: "Tom", cents: 120 }];
for (const hour of [12, 23]) {
  const book = new Notebook();
  const result = new Reminder(fixedClock(hour), book).run(guests);
  console.log(`${hour}:00  ${result}, ${book.sent.length} sent`, ...book.sent);
}
