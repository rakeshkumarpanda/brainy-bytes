// 8.7 Design payments, a wallet and a stock exchange
// Assignment: A ledger that says no. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-post.js (Node.js 22 or newer).

function post(accounts, transfers) {
  const now = { ...accounts }, refused = [];
  transfers.forEach((lines, i) => {
    const after = Object.entries(lines).map(([name, amount]) => [name, now[name] + amount]);
    const sum = Object.values(lines).reduce((a, b) => a + b, 0);
    if (sum !== 0 || after.some(([name, balance]) => balance < 0 && name !== "bank")) refused.push(i + 1);
    else Object.assign(now, Object.fromEntries(after));
  });
  return [now, refused];
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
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
