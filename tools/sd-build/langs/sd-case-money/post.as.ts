//== starter
type Amounts = Record<string, number>;

function post(accounts: Amounts, transfers: Amounts[]): [now: Amounts, refused: number[]] {
  // your code here
  return [{ ...accounts }, []];
}
//== solution
type Amounts = Record<string, number>;

function post(accounts: Amounts, transfers: Amounts[]): [now: Amounts, refused: number[]] {
  const now = { ...accounts }, refused: number[] = [];
  transfers.forEach((lines, i) => {
    const after = Object.entries(lines).map(([name, amount]): [string, number] => [name, now[name] + amount]);
    const sum = Object.values(lines).reduce((a, b) => a + b, 0);
    if (sum !== 0 || after.some(([name, balance]) => balance < 0 && name !== "bank")) refused.push(i + 1);
    else Object.assign(now, Object.fromEntries(after));
  });
  return [now, refused];
}
//== tests
post({ bank: 0, asha: 0 }, [{ bank: -500, asha: 500 }])
post({ asha: 100, shop: 0, fees: 0 }, [{ asha: -100, shop: 98, fees: 2 }, { asha: -1, shop: 1 }])
post({ asha: 100, shop: 0 }, [{ asha: -50, shop: 49 }, { asha: -60, shop: 60 }])
