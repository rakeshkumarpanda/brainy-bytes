// 6.7 Resilience: when the neighbours are in trouble
// Program "budget" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node budget.ts (Node.js 22.18 or newer).

// One deadline for the whole journey. Every step looks at the time that is left. The clock is a number we move ourselves.
class TooLate extends Error {}

let now = 0;

/** takes: how long it lasts today. usual: how long it normally lasts. */
function call(name: string, takes: number, deadline: number, usual: number): void {
  const left = deadline - now;
  const say = (text: string) => console.log(`  ${String(now).padStart(5)} ms  ${name}: ${text}`);
  if (left < usual) {
    say(`${left} ms left, usually needs ${usual}. Not even started`);
    throw new TooLate(name);
  }
  const spent = Math.min(takes, left);
  now += spent;
  if (takes > left) {
    say(`stopped after ${spent} ms, the time is up`);
    throw new TooLate(name);
  }
  say(`done, ${deadline - now} ms left`);
}

function order(stockMs: number, paymentMs: number, deadline = 1000): string {
  now = 0;
  try {
    call("stock", stockMs, deadline, 100);
    call("payment", paymentMs, deadline, 400);
    call("save", 50, deadline, 50);
    return "order accepted";
  } catch (error) {
    if (error instanceof TooLate) return `sorry, please try again (${error.message})`;
    throw error;
  }
}

for (const [stockMs, paymentMs] of [[100, 400], [700, 400], [100, 5000]]) {
  console.log(`stock takes ${stockMs} ms, payment ${paymentMs} ms`);
  console.log("  ->", order(stockMs, paymentMs));
}
