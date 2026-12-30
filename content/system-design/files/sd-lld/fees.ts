// 8.14 The low level design round
// Program "fees" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node fees.ts (Node.js 22.18 or newer).

// The interviewer changes his mind three times. The lot is never opened, only the fee is put together anew.
interface Fee {
  cents(minutes: number): number;
}

class HourlyFee implements Fee {
  cents(minutes: number): number {
    const m = Math.max(minutes, 1), days = Math.floor(m / 1440), hours = Math.ceil((m % 1440) / 60);
    return days * 2000 + (hours === 0 ? 0 : Math.min(2000, 300 + 200 * (hours - 1)));
  }
}

class FreeStart implements Fee {                   // "the first ten minutes should be free"
  inner: Fee;
  minutes: number;
  constructor(inner: Fee, minutes: number) { this.inner = inner; this.minutes = minutes; }
  cents(minutes: number): number { return minutes <= this.minutes ? 0 : this.inner.cents(minutes); }
}

class Resident implements Fee {                    // "people who live here pay half"
  inner: Fee;
  constructor(inner: Fee) { this.inner = inner; }
  cents(minutes: number): number { return Math.floor(this.inner.cents(minutes) / 2); }
}

class AtMost implements Fee {                      // "but on Sundays never more than 4.00"
  inner: Fee;
  limit: number;
  constructor(inner: Fee, limit: number) { this.inner = inner; this.limit = limit; }
  cents(minutes: number): number { return Math.min(this.limit, this.inner.cents(minutes)); }
}

const plain = new HourlyFee();
const rules: Record<string, Fee> = {
  "plain": plain,
  "free start": new FreeStart(plain, 10),
  "resident": new Resident(new FreeStart(plain, 10)),
  "resident Sunday": new AtMost(new Resident(new FreeStart(plain, 10)), 400),
};
const stays = [8, 60, 61, 300];
const row = (name: string, numbers: number[]) => console.log(name.padEnd(16), ...numbers.map((n) => String(n).padStart(5)));

row("minutes", stays);
for (const [name, fee] of Object.entries(rules)) row(name, stays.map((m) => fee.cents(m)));
