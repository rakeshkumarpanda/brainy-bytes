//@note A player is a function that gets the speed and the buffer and returns a size. In TypeScript functions are values as in Python, so the three of them lie in an object with their names.
// Three players watch the same film over the same bad line. Each piece lasts 4 seconds.
const LINE = [7, 7, 5, 1, 1, 1, 7, 7, 1, 1, 7];           // megabit per second while piece number n is loading
const SIZES = [1, 2.5, 5];                                // megabit for each second of film

type Player = (speed: number, buffer: number) => number;

const players: Record<string, Player> = {
  stubborn: () => 5,
  by_speed: (speed) => SIZES.findLast((s) => s <= 0.8 * speed) ?? SIZES[0],
  by_buffer: (speed, buffer) => (buffer < 8 ? SIZES[0] : buffer < 14 ? SIZES[1] : SIZES[2]),
};

function watch(choose: Player): { stop: number; shown: number[] } {
  let buffer = 0, speed = 0, stop = 0;
  const shown: number[] = [];
  for (const [n, line] of LINE.entries()) {
    const size = choose(speed, buffer);
    const load = 4 * size / line;                         // seconds until the piece is here
    if (n > 0) {                                          // the wait before the first picture is not counted
      stop += Math.max(0, load - buffer);
      buffer = Math.max(0, buffer - load);
    }
    buffer = Math.min(buffer + 4, 20);
    speed = line;
    shown.push(size);
  }
  return { stop, shown };
}

for (const [name, choose] of Object.entries(players)) {
  const { stop, shown } = watch(choose);
  const average = shown.reduce((sum, size) => sum + size, 0) / shown.length;
  console.log(`${name.padEnd(9)} stands still ${stop.toFixed(1).padStart(4)} s, average ${average.toFixed(1)} megabit`);
  console.log("         ", ...shown);
}
