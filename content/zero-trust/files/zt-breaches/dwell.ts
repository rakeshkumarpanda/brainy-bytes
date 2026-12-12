const entry: number = Date.UTC(2024, 1, 12);
const ransomware: number = Date.UTC(2024, 1, 21);
const days: number = Math.round((ransomware - entry) / 86400000);
const iso = (t: number): string => new Date(t).toISOString().slice(0, 10);
console.log("Change Healthcare: entry", iso(entry), "ransomware", iso(ransomware));
console.log("days inside before damage:", days);
for (const caughtOn of [1, 3, 9]) {
  console.log(`caught on day ${caughtOn}: ${days - caughtOn} days of warning left`);
}
