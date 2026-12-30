//@note JavaScript has a type for a day with a time, but none for a clock on the wall. So the function at turns the text into minutes since midnight, and two times are subtracted like normal numbers.
// The two numbers of a recovery, worked out from the clock on the wall.

/** Minutes since midnight. */
function at(text: string): number {
  const [hours, minutes] = text.split(":").map(Number);
  return hours * 60 + minutes;
}

const lastBackup  = at("02:00");
const disaster    = at("13:20");
const noticed     = at("13:35");
const decided     = at("14:10");
const dataGb      = 720;
const mbPerS      = 100;
const checkingMin = 30;

const lost = disaster - lastBackup;
const copy = dataGb * 1000 / mbPerS / 60;
const parts = {
  "until noticed": noticed - disaster,
  "until decided": decided - noticed,
  "copying": copy,
  "checking": checkingMin,
};
const closed = Object.values(parts).reduce((sum, minutes) => sum + minutes, 0);
console.log(`work lost: ${(lost / 60).toFixed(1)} hours`);
for (const [name, minutes] of Object.entries(parts)) {
  console.log(`  ${name.padEnd(14)} ${minutes.toFixed(0).padStart(5)} min`);
}
console.log(`closed for: ${(closed / 60).toFixed(1)} hours`);
console.log("promise of 1 hour lost work kept: ", lost <= 60);
console.log("promise of 4 hours closed kept:   ", closed <= 240);
