//@note An object lists the stages with their names. The spread { ...stages, notice: 2 } makes a copy in which one stage is other, as {**stages, "notice": 2} does in the Python version.
// Four faults a month. Where do the minutes go, and which habit gives the most back?
type Stages = Record<string, number>;

const stages: Stages = { "notice": 12, "answer": 8, "find the cause": 35, "repair": 15 };      // minutes of a usual fault
const month = 30 * 24 * 60;

function show(name: string, stages: Stages, faults = 4): void {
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
