// 8.13 Object oriented design and patterns
// Program "ports" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node ports.js (Node.js 22 or newer).

// The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.

class Reminder {
  #clock;
  #sender;

  constructor(clock, sender) {
    this.#clock = clock;
    this.#sender = sender;
  }

  run(guests) {
    const hour = this.#clock.hour();
    if (hour < 9 || hour >= 20) return "too late for messages";
    for (const { name, cents } of guests) {
      if (cents < 300) this.#sender.send(name, `Your card has ${(cents / 100).toFixed(2)} left`);
    }
    return "done";
  }
}

const fixedClock = (hour) => ({ hour: () => hour });     // for tests: the hour is what we say

class Notebook {                                      // for tests: writes down instead of sending
  sent = [];
  send(to, text) { this.sent.push([to, text]); }
}

const guests = [{ name: "Mira", cents: 550 }, { name: "Tom", cents: 120 }];
for (const hour of [12, 23]) {
  const book = new Notebook();
  const result = new Reminder(fixedClock(hour), book).run(guests);
  console.log(`${hour}:00  ${result}, ${book.sent.length} sent`, ...book.sent);
}
