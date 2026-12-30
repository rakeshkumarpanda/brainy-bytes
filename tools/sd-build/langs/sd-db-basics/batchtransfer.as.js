//== starter

function runBatch(accounts, transactions) {
  // your code here
  return [accounts, []];
}
//== solution

function runBatch(accounts, transactions) {
  let state = { ...accounts };
  const done = [];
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
