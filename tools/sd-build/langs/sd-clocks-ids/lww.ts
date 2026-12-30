//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
// The later timestamp wins. Two servers, and the clock of the second one is a little behind.
class Register {
  private stamp = -1;
  value: string | number | null = null;

  write(stamp: number, value: string | number): boolean {
    if (stamp > this.stamp) {
      this.stamp = stamp;
      this.value = value;
      return true;
    }
    return false;                              // an older stamp: thrown away, and nobody is told
  }
}

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const one = new Register();
console.log("true time 1000, server A stamps 1000:", one.write(1000, "Main Street"));
console.log("true time 1050, server B stamps  950:", one.write(1050 - 100, "Station Road"));
console.log("the register says:", one.value);

console.log();
console.log("clock error   confirmed writes that vanished although they came later");
for (const error of [0, 10, 50, 100, 500]) {
  const random = mulberry32(2), r = new Register();
  let trueTime = 0, lost = 0;
  for (let n = 0; n < 10_000; n++) {
    trueTime += 1 + Math.floor(100 * random());  // about 50 ms between two writes of the same key
    const behind = random() < 0.5 ? error : 0;
    if (!r.write(trueTime - behind, n)) lost++;
  }
  console.log(`${String(error).padStart(8)} ms   ${String(lost).padStart(5)} of 10000`);
}
