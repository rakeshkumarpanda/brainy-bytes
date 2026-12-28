//@note The orders lie in a Map, because the keys of a plain object are always text. structuredClone makes the deep copy. The operator === would only ask whether two Maps are the same object, so the program compares their texts.
// The answer got lost, so the client sends the same request a second time. What does the shop look like then?
type Order = { cups: number };
type Shop = { next: number; orders: Map<number, Order> };

function handle(shop: Shop, method: string, order: number, cups: number): void {
  switch (method) {
    case "PUT":                                  // this is how order 7 shall look
      shop.orders.set(order, { cups });
      break;
    case "DELETE":                               // order 7 shall not exist
      shop.orders.delete(order);
      break;
    case "PATCH":                                // change a part, here: add to the amount
      shop.orders.get(order)!.cups += cups;
      break;
    case "POST":                                 // make a new one, the server picks the number
      shop.next += 1;
      shop.orders.set(shop.next, { cups });
      break;
  }
}

const show = (orders: Map<number, Order>) => "{" + [...orders].map(([id, order]) => `${id}: {cups: ${order.cups}}`).join(", ") + "}";

const start: Shop = { next: 7, orders: new Map([[7, { cups: 2 }]]) };
const requests: [string, number][] = [["PUT", 5], ["DELETE", 0], ["PATCH", 1], ["POST", 1]];
for (const [method, cups] of requests) {
  const shop = structuredClone(start);
  handle(shop, method, 7, cups);
  const once = structuredClone(shop.orders);
  handle(shop, method, 7, cups);
  const twice = shop.orders;
  console.log(`${method.padEnd(6)} once ${show(once)}`);
  console.log(`       twice ${show(twice)}   ${show(once) === show(twice) ? "the same" : "NOT the same"}`);
}
