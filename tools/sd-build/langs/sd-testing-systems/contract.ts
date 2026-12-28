//@note The stand-in is a Proxy, an object that calls a function of ours whenever a field is read. So the code of the shop can read p.title as usual. The kinds are those that typeof gives, and JavaScript has one kind for all numbers.
//@varies The kinds have the names of JavaScript, string and number. The verdicts are the same. JavaScript would turn the text 1250 into a number by itself when it divides, so this shop would not have crashed in the third version. A sum with the text would be wrong without any error, so the contract is just as useful.
// The shop writes down what it needs by testing itself against a stand-in. The price service then has to pass the list.
type Answer = Record<string, string | number>;
type Prices = { get(path: string): Answer };

const contract: { path: string; needs: Record<string, string> }[] = [];

/** Answers like the price service and remembers what was asked and what was used. */
class StandIn implements Prices {
  path: string;
  answer: Answer;
  used = new Set<string>();

  constructor(path: string, answer: Answer) {
    this.path = path;
    this.answer = answer;
  }

  get(path: string): Answer {
    if (path !== this.path) throw new Error(`nobody expected the question ${path}`);
    return new Proxy(this.answer, {
      get: (answer, field: string) => {
        this.used.add(field);
        return answer[field];
      },
    });
  }

  writeDown(): void {
    const needs = Object.fromEntries([...this.used].sort().map((field) => [field, typeof this.answer[field]]));
    contract.push({ path: this.path, needs });
  }
}

function label(prices: Prices, item: number): string {       // the code of the shop
  const p = prices.get(`/price/${item}`);
  return `${p.title}: ${((p.cents as number) / 100).toFixed(2)}`;
}

const prices = new StandIn("/price/7", { title: "Atlas", cents: 1250, currency: "EUR" });
console.log("test of the shop:", label(prices, 7));
prices.writeDown();
console.log("contract:", contract);

function verify(service: (path: string) => Answer): string[] | string {      // runs in the build of the price service
  const problems: string[] = [];
  for (const { path, needs } of contract) {
    const answer = service(path);
    for (const [field, kind] of Object.entries(needs)) {
      const got = typeof answer[field];
      if (got !== kind) {
        problems.push(`${field} should be ${kind}, is ${got === "undefined" ? "missing" : got}`);
      }
    }
  }
  return problems.length > 0 ? problems : "all fine";
}

const versions: Record<string, (path: string) => Answer> = {
  "today": () => ({ title: "Atlas", cents: 1250, currency: "EUR" }),
  "new field weight, currency dropped": () => ({ title: "Atlas", cents: 1250, weight: 800 }),
  "cents became text": () => ({ title: "Atlas", cents: "1250", currency: "EUR" }),
  "cents renamed to amount": () => ({ title: "Atlas", amount: 1250, currency: "EUR" }),
};
for (const [name, service] of Object.entries(versions)) {
  console.log(name.padEnd(36), verify(service));
}
