// 3.3 Logs, LSM trees and B-trees
// Assignment: Recovery from the log. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-recoverlog.ts (Node.js 22.18 or newer).

type Pages = Record<string, number>;
type Entry = ["set", tx: number, page: string, value: number] | ["commit", tx: number] | null;

function recover(disk: Pages, log: Entry[]): Pages {
  // your code here
  return {};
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
  await bbCheck("recover({ a: 5, b: 3 }, [[\"set\", 1, \"a\", 4], [\"set\", 1, \"b\", 4], [\"commit\", 1]])", "{\"a\":4,\"b\":4}", () => recover({ a: 5, b: 3 }, [["set", 1, "a", 4], ["set", 1, "b", 4], ["commit", 1]]));
  await bbCheck("recover({ a: 4, b: 3 }, [[\"set\", 1, \"a\", 4], [\"set\", 1, \"b\", 4], [\"commit\", 1], [\"set\", 2, \"a\", 1]])", "{\"a\":4,\"b\":4}", () => recover({ a: 4, b: 3 }, [["set", 1, "a", 4], ["set", 1, "b", 4], ["commit", 1], ["set", 2, "a", 1]]));
  await bbCheck("recover({ a: 5 }, [[\"set\", 1, \"a\", 4], null])", "{\"a\":5}", () => recover({ a: 5 }, [["set", 1, "a", 4], null]));
  await bbCheck("recover({ a: 0 }, [[\"set\", 1, \"a\", 7], [\"set\", 2, \"a\", 9], [\"commit\", 2], [\"commit\", 1]])", "{\"a\":9}", () => recover({ a: 0 }, [["set", 1, "a", 7], ["set", 2, "a", 9], ["commit", 2], ["commit", 1]]));
  await bbCheck("recover({ a: 5 }, [[\"set\", 1, \"a\", 4], null, [\"commit\", 1]])", "{\"a\":5}", () => recover({ a: 5 }, [["set", 1, "a", 4], null, ["commit", 1]]));
}
bbMain();
