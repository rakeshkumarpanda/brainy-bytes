// 2.6 Rate limiting and load shedding
// Program "bucket" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node bucket.ts (Node.js 22.18 or newer).

// A token bucket without a clock that ticks. The tokens are worked out when a request comes.
class Bucket {
  size: number;
  rate: number;
  tokens: number;
  last: number;

  constructor(size: number, perSecond: number) {
    this.size = size;
    this.rate = perSecond;
    this.tokens = size;                                 // a new customer starts with a full bucket
    this.last = 0;
  }

  allow(now: number): boolean {
    const gained = (now - this.last) * this.rate;
    this.tokens = Math.min(this.size, this.tokens + gained);     // never more than the bucket can hold
    this.last = now;
    if (this.tokens < 1) return false;
    this.tokens -= 1;
    return true;
  }
}

const bucket = new Bucket(4, 0.5);
for (const now of [0, 0, 0, 0, 0, 1, 2, 2.5, 4, 20, 20]) {
  const ok = bucket.allow(now);
  console.log(`second ${String(now).padStart(4)}: ${ok ? "yes" : "no "}   ${bucket.tokens.toFixed(2)} tokens left`);
}
