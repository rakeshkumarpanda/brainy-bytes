// 3.1 Database basics for design
// Assignment: Transfers that happen completely or not at all. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-batchtransfer.ts (Node.js 22.18 or newer).

type Accounts = Record<string, number>;
type Transfer = [source: string, target: string, amount: number];

function runBatch(accounts: Accounts, transactions: Transfer[][]): [Accounts, boolean[]] {
  let state = { ...accounts };
  const done: boolean[] = [];
  for (const transfers of transactions) {
    const draft = { ...state };
    let ok = true;
    for (const [source, target, amount] of transfers) {
      if (!(source in draft) || !(target in draft) || draft[source] < amount) {
        ok = false;
        break;
      }
      draft[source] -= amount;
      draft[target] += amount;
    }
    if (ok) state = draft;
    done.push(ok);
  }
  return [state, done];
}

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("runBatch({ a: 100, b: 0 }, [[[\"a\", \"b\", 60]], [[\"a\", \"b\", 60]]])", "[{\"a\":40,\"b\":60},[true,false]]", () => runBatch({ a: 100, b: 0 }, [[["a", "b", 60]], [["a", "b", 60]]]));
  await bbCheck("runBatch({ a: 100, b: 0, c: 0 }, [[[\"a\", \"b\", 50], [\"b\", \"c\", 70]], [[\"a\", \"c\", 10]]])", "[{\"a\":90,\"b\":0,\"c\":10},[false,true]]", () => runBatch({ a: 100, b: 0, c: 0 }, [[["a", "b", 50], ["b", "c", 70]], [["a", "c", 10]]]));
  await bbCheck("runBatch({ a: 5 }, [[[\"a\", \"x\", 1]]])", "[{\"a\":5},[false]]", () => runBatch({ a: 5 }, [[["a", "x", 1]]]));
  await bbCheck("runBatch({ a: 5 }, [])", "[{\"a\":5},[]]", () => runBatch({ a: 5 }, []));
}
bbMain();
