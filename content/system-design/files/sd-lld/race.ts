// Program "race" in TypeScript, from the Brainy Bytes System Design subject.

const pause = (ms: number) => new Promise<void>(done => setTimeout(done, ms));

class Lot {
  private free: number;
  private guarded: boolean;
  private line: Promise<unknown> = Promise.resolve();    // the end of the waiting line

  constructor(free: number, guarded: boolean) { this.free = free; this.guarded = guarded; }

  enter(): Promise<boolean> {
    if (!this.guarded) return this.lookThenTake();
    const mine = this.line.then(() => this.lookThenTake());   // begin when the one before me is done
    this.line = mine.catch(() => {});                         // an error must not block the line
    return mine;
  }

  private async lookThenTake(): Promise<boolean> {
    if (this.free <= 0) return false;
    await pause(20);                                 // printing the ticket. At await the others go on
    this.free--;
    return true;
  }
}

async function rush(lot: Lot, cars: number): Promise<number> {
  const answers = await Promise.all(Array.from({ length: cars }, () => lot.enter()));
  return answers.filter(Boolean).length;
}

async function main(): Promise<void> {
  for (const guarded of [false, true])
    console.log(guarded ? 'with a lock:' : 'without:', await rush(new Lot(1, guarded), 8), 'of 8 cars got the last spot');
}
main();
