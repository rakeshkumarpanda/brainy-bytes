// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "places" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node places.ts (Node.js 22.18 or newer).

// One request passes a gateway and a service. Which check catches which mistake?
const orders = new Map([[1, { owner: "asha", sum: 40 }], [2, { owner: "ben", sum: 900 }]]);
const sessions = new Map([["s-asha", "asha"], ["s-ben", "ben"]]);

function service(user: string, method: string, number: number, checksOwner: boolean): string {
  const order = orders.get(number);
  if (checksOwner && order?.owner !== user) return "404";       // the same answer for foreign and for missing orders
  return order ? `200 sum ${order.sum}` : "404";
}

function gateway(session: string, method: string, number: number, checksOwner: boolean): string {
  const user = sessions.get(session);
  if (!user) return "401";                                      // we do not know you
  if (method === "DELETE") return "403";                        // we know you, and customers may not do this
  return service(user, method, number, checksOwner);
}

const requests: [text: string, session: string, method: string, number: number][] = [
  ["no login", "", "GET", 1],
  ["asha deletes", "s-asha", "DELETE", 1],
  ["asha, her own", "s-asha", "GET", 1],
  ["asha, the order of ben", "s-asha", "GET", 2],
  ["asha, no such order", "s-asha", "GET", 9],
];
for (const [text, session, method, number] of requests) {
  const [careless, careful] = [false, true].map((checksOwner) => gateway(session, method, number, checksOwner));
  console.log(`${text.padEnd(23)} gateway only: ${careless.padEnd(12)} with the owner check: ${careful}`);
}
console.log("somebody inside calls the service directly:", service("nobody", "GET", 2, false), "|", service("nobody", "GET", 2, true));
