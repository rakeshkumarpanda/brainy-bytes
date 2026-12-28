// 8.7 Design payments, a wallet and a stock exchange
// Assignment: A ledger that says no. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-post.ts (Node.js 22.18 or newer).

type Amounts = Record<string, number>;

function post(accounts: Amounts, transfers: Amounts[]): [now: Amounts, refused: number[]] {
  // your code here
  return [{ ...accounts }, []];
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
  await bbCheck("post({ bank: 0, asha: 0 }, [{ bank: -500, asha: 500 }])", "[{\"bank\":-500,\"asha\":500},[]]", () => post({ bank: 0, asha: 0 }, [{ bank: -500, asha: 500 }]));
  await bbCheck("post({ asha: 100, shop: 0, fees: 0 }, [{ asha: -100, shop: 98, fees: 2 }, { asha: -1, shop: 1 }])", "[{\"asha\":0,\"shop\":98,\"fees\":2},[2]]", () => post({ asha: 100, shop: 0, fees: 0 }, [{ asha: -100, shop: 98, fees: 2 }, { asha: -1, shop: 1 }]));
  await bbCheck("post({ asha: 100, shop: 0 }, [{ asha: -50, shop: 49 }, { asha: -60, shop: 60 }])", "[{\"asha\":40,\"shop\":60},[1]]", () => post({ asha: 100, shop: 0 }, [{ asha: -50, shop: 49 }, { asha: -60, shop: 60 }]));
}
bbMain();
