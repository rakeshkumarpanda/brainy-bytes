// 7.2 SLOs, incidents and postmortems
// Program "minutes" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node minutes.js (Node.js 22 or newer).

// Four faults a month. Where do the minutes go, and which habit gives the most back?
const stages = { "notice": 12, "answer": 8, "find the cause": 35, "repair": 15 };      // minutes of a usual fault
const month = 30 * 24 * 60;

function show(name, stages, faults = 4) {
  const each = Object.values(stages).reduce((sum, minutes) => sum + minutes, 0);
  const lost = faults * each;
  const available = (100 * (1 - lost / month)).toFixed(3);
  console.log(`${name.padEnd(34)} ${String(each).padStart(3)} min each, ${String(lost).padStart(3)} a month, available ${available}%`);
}

show("today", stages);
show("half as many faults", stages, 2);
show("a good alarm", { ...stages, "notice": 2 });
const firstRepair = { "notice": 12, "answer": 8, "take the change back": 6 };
show("undo first, search later", firstRepair);
show("both habits", { ...firstRepair, "notice": 2 });
