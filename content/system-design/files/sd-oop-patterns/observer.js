// 8.13 Object oriented design and patterns
// Program "observer" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node observer.js (Node.js 22 or newer).

// The sale announces an event. Whoever is interested has put his name on the list.

class Bus {
  #listeners = new Map();
  problems = [];

  on(event, listener) {
    this.#listeners.set(event, [...(this.#listeners.get(event) ?? []), listener]);
  }

  announce(event, data) {
    for (const listener of this.#listeners.get(event) ?? []) {
      try {
        listener(data);
      } catch (e) {
        this.problems.push([listener.name, e.name]);
      }
    }
  }
}

function stock(order) { console.log("  stock: minus", order.dishes); }

function points(order) {
  if (order.guests === 0) throw new RangeError("no guests");
  console.log("  points: plus", Math.floor(order.cents / order.guests));
}

function mail(order) { console.log("  mail to", order.to); }

const bus = new Bus();
for (const listener of [stock, points, mail]) bus.on("sold", listener);

const orders = [{ dishes: 2, cents: 900, guests: 2, to: "mira" }, { dishes: 1, cents: 650, guests: 0, to: "tom" }];
for (const order of orders) {
  console.log("sold for", order.cents);
  bus.announce("sold", order);
}
console.log("problems to look at:", bus.problems);
