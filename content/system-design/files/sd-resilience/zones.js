// 6.7 Resilience: when the neighbours are in trouble
// Program "zones" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node zones.js (Node.js 22 or newer).

// How much must run so that one zone may fail and nobody has to react?
const needed = 60;                     // servers for the busiest hour
const percent = (share) => (100 * share).toFixed(0) + "%";
const row = (...cells) => cells.map((cell, i) => String(cell).padStart([5, 11, 9, 8, 13][i])).join("");

console.log("zones   per zone   in all   extra   load on a normal busy day");
for (const zones of [2, 3, 4, 6]) {
  const perZone = Math.ceil(needed / (zones - 1));
  const total = perZone * zones;
  console.log(row(zones, perZone, total, percent(total / needed - 1), percent(needed / total)));
}
