//@note One request follows the other here, so a plain variable can hold the tenant. A real server has many requests open at the same time, and there AsyncLocalStorage from node:async_hooks does the work of ContextVar.
// The database is right, and still a customer sees foreign numbers. Three places that forgot the tenant.
type Order = [tenant: string, number: number, sum: number];

const orders: Order[] = [["north", 1, 40], ["south", 1, 900], ["south", 2, 70]];
let tenant = "";                                              // set once at the entrance of each request
const cache = new Map<string, number>();

function total(key: string): number {
  let value = cache.get(key);
  if (value === undefined) {
    value = orders.filter(([t]) => t === tenant).reduce((sum, [, , s]) => sum + s, 0);
    cache.set(key, value);
  }
  return value;
}

for (const name of ["north", "south"]) {
  tenant = name;
  console.log(`${name}: key 'total' gives ${total("total")}, key with tenant gives ${total(`${name}:total`)}`);
}

function order(number: number): Order | undefined {           // the lookup forgets the tenant
  return orders.find(([, n]) => n === number);
}

function orderSafe(number: number): Order | undefined {
  return orders.find(([t, n]) => t === tenant && n === number);
}

console.log("south asks for order 1:", order(1), "| with the tenant:", orderSafe(1));

const queue = [{ job: "send invoice", order: 1 }];            // which order 1?
const queueSafe = [{ job: "send invoice", order: 1, tenant: "south" }];
tenant = "nobody";                                            // the worker runs later, outside of any request
const [job] = queueSafe;
tenant = job.tenant;
console.log("the worker with the tenant in the job:", orderSafe(job.order));
console.log("the worker without it: does not know whose order", queue[0].order, "is meant");
