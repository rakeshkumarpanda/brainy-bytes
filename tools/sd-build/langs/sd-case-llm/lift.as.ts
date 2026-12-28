//== starter
function serve(requests: [prompt: number, answer: number][], blocks: number): number[] {
  // your code here
  return [-1];
}
//== solution
function serve(requests: [prompt: number, answer: number][], blocks: number): number[] {
  const ready: number[] = requests.map(() => 0);
  const running = new Map<number, number>();         // number of the request -> blocks it holds
  let next = 0, step = 0;
  while (next < requests.length || running.size > 0) {
    step += 1;
    let free = blocks - running.size;                // every running request takes one more block now
    for (const held of running.values()) free -= held;
    while (next < requests.length && requests[next][0] + 1 <= free) {
      running.set(next, requests[next][0]);
      free -= requests[next][0] + 1;
      next += 1;
    }
    for (const [i, held] of running) {
      const [prompt, answer] = requests[i];
      if (held + 1 === prompt + answer) {
        ready[i] = step;
        running.delete(i);
      } else {
        running.set(i, held + 1);
      }
    }
  }
  return ready;
}
//== tests
serve([[2, 1], [2, 2], [2, 1]], 6)
serve([[4, 2], [4, 1], [1, 1]], 6)
serve([[1, 1], [1, 1], [1, 1]], 100)
serve([], 5)
