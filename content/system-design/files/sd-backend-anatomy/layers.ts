// 6.6 Anatomy of a production service
// Program "layers" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node layers.ts (Node.js 22.18 or newer).

// One order through three layers. Each layer has its own words for what goes wrong.
class SoldOut extends Error {}
class StorageDown extends Error {}

class Repository {                                            // knows how tickets are stored
  #left: number;
  #broken: boolean;

  constructor(left: number, broken = false) {
    this.#left = left;
    this.#broken = broken;
  }

  ticketsLeft(): number {
    if (this.#broken) throw new StorageDown("no answer from the database");
    return this.#left;
  }

  saveOrder(quantity: number): void {
    this.#left -= quantity;
  }
}

class TicketService {                                         // knows the rules of the business
  #repo: Repository;

  constructor(repo: Repository) {
    this.#repo = repo;
  }

  order(quantity: number): number {
    const left = this.#repo.ticketsLeft();
    if (quantity > left) throw new SoldOut(`wanted ${quantity}, left ${left}`);
    this.#repo.saveOrder(quantity);
    return left - quantity;
  }
}

type Form = { quantity?: string };

function handler(service: TicketService, form: Form): [status: number, text: string] {      // knows HTTP, and nothing else
  if (!/^\d+$/.test(form.quantity ?? "")) return [400, "quantity is missing or not a number"];
  try {
    return [201, `order accepted, ${service.order(Number(form.quantity))} left`];
  } catch (error) {
    if (error instanceof SoldOut) return [409, `not enough tickets: ${error.message}`];
    if (error instanceof StorageDown) return [503, "please try again later"];
    throw error;
  }
}

const service = new TicketService(new Repository(3));
const forms: Form[] = [{ quantity: "2" }, { quantity: "2" }, {}, { quantity: "1" }];
for (const form of forms) console.log(form, "->", ...handler(service, form));
console.log("database down ->", ...handler(new TicketService(new Repository(3, true)), { quantity: "1" }));
