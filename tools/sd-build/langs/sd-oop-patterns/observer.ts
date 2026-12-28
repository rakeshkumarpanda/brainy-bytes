//@note In TypeScript a division by zero is no error. It gives the number Infinity, and the guest would get endless points. So the listener itself has to look at the number of guests and throw.
//@varies The error that the bus writes down is the RangeError of our own check.
// The sale announces an event. Whoever is interested has put his name on the list.
type Order = { dishes: number; cents: number; guests: number; to: string };
type Listener = (order: Order) => void;

class Bus {
  #listeners = new Map<string, Listener[]>();
  problems: [listener: string, error: string][] = [];

  on(event: string, listener: Listener): void {
    this.#listeners.set(event, [...(this.#listeners.get(event) ?? []), listener]);
  }

  announce(event: string, data: Order): void {
    for (const listener of this.#listeners.get(event) ?? []) {
      try {
        listener(data);
      } catch (e) {
        this.problems.push([listener.name, (e as Error).name]);
      }
    }
  }
}

function stock(order: Order): void { console.log("  stock: minus", order.dishes); }

function points(order: Order): void {
  if (order.guests === 0) throw new RangeError("no guests");
  console.log("  points: plus", Math.floor(order.cents / order.guests));
}

function mail(order: Order): void { console.log("  mail to", order.to); }

const bus = new Bus();
for (const listener of [stock, points, mail]) bus.on("sold", listener);

const orders: Order[] = [{ dishes: 2, cents: 900, guests: 2, to: "mira" }, { dishes: 1, cents: 650, guests: 0, to: "tom" }];
for (const order of orders) {
  console.log("sold for", order.cents);
  bus.announce("sold", order);
}
console.log("problems to look at:", bus.problems);
