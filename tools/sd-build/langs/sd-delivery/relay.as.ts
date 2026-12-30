//== starter
function carry(notes: number[], batch: number, crashes: number[]): [log: number[], handled: number[]] {
  // your code here
  return [[], []];
}
//== solution
function carry(notes: number[], batch: number, crashes: number[]): [log: number[], handled: number[]] {
  let outbox = notes;
  const log: number[] = [];
  for (let round = 1; outbox.length > 0; round++) {
    log.push(...outbox.slice(0, batch));
    if (!crashes.includes(round)) outbox = outbox.slice(batch);
  }
  const handled = [...new Set(log)];               // the inbox lets each id through once
  return [log, handled];
}
//== tests
carry([1, 2, 3], 2, [])
carry([1, 2, 3], 2, [1])
carry([1, 2, 3], 3, [1, 2])
carry([5, 6], 1, [2])
carry([], 2, [1])
