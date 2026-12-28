//== starter
type Accounts = Record<string, number>;
type Transfer = [source: string, target: string, amount: number];

function runBatch(accounts: Accounts, transactions: Transfer[][]): [Accounts, boolean[]] {
  // your code here
  return [accounts, []];
}
//== solution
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
//== tests
runBatch({ a: 100, b: 0 }, [[["a", "b", 60]], [["a", "b", 60]]])
runBatch({ a: 100, b: 0, c: 0 }, [[["a", "b", 50], ["b", "c", 70]], [["a", "c", 10]]])
runBatch({ a: 5 }, [[["a", "x", 1]]])
runBatch({ a: 5 }, [])
