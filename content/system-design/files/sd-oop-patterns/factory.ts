// 8.13 Object oriented design and patterns
// Program "factory" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node factory.ts (Node.js 22.18 or newer).

// Three ways to send a lunch, chosen by a word from the settings file. The checkout knows only cost().
interface Delivery {
  cost(km: number, grams: number): number;
}

type Dish = { price: number; grams: number };

class Bike implements Delivery {
  cost(km: number): number { return 200 + 50 * km; }
}

class Van implements Delivery {
  base: number;
  constructor(base = 600) { this.base = base; }
  cost(km: number): number { return this.base + 10 * km; }
}

class Free implements Delivery {
  cost(): number { return 0; }
}

const MAKERS = new Map<string, () => Delivery>([
  ["bike", () => new Bike()],
  ["van", () => new Van()],
  ["city-van", () => new Van(450)],
  ["free", () => new Free()],
]);

function makeDelivery(name: string): Delivery {
  const make = MAKERS.get(name);
  if (!make) throw new Error(`unknown delivery '${name}', known are ${[...MAKERS.keys()].sort().join(", ")}`);
  return make();
}

function checkout(basket: Dish[], delivery: Delivery, km: number): number {
  const grams = basket.reduce((sum, dish) => sum + dish.grams, 0);
  return basket.reduce((sum, dish) => sum + dish.price, 0) + delivery.cost(km, grams);
}

const basket: Dish[] = [{ price: 650, grams: 500 }, { price: 250, grams: 200 }];
for (const name of ["bike", "van", "city-van", "free"]) {
  const way = makeDelivery(name);
  const parts = [2, 10].map((km) => `${String(km).padStart(2)} km ${String(checkout(basket, way, km)).padStart(5)}`);
  console.log(name.padEnd(9), ...parts);
}
try {
  makeDelivery("drone");
} catch (e) {
  console.log("refused:", (e as Error).message);
}
