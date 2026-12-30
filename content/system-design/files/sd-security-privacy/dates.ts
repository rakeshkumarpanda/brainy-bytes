// 7.8 Security and privacy architecture
// Program "dates" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node dates.ts (Node.js 22.18 or newer).

// Two calendars: which part of India's data law is in force on a day, and when a report after a leak is due.
const DAY = 24 * 3600 * 1000;                                // in milliseconds
const iso = (d: Date): string => d.toISOString().slice(0, 10);

const PHASES = [
  { start: new Date("2026-11-13"), text: "consent managers can register" },
  { start: new Date("2027-05-13"), text: "duties of companies and rights of people" },
];
for (const today of [new Date("2026-10-01"), new Date("2026-12-25"), new Date("2027-06-01")]) {
  const active = PHASES.filter(p => p.start <= today).map(p => p.text);
  const waiting = PHASES.filter(p => p.start > today).map(p => (p.start.getTime() - today.getTime()) / DAY);
  console.log(iso(today), "| in force:", active.join("; ") || "only the first part", "| next part in", waiting[0] ?? 0, "days");
}

const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const weekdayAndTime = (d: Date): string => `${WEEKDAYS[d.getUTCDay()]} ${d.toISOString().slice(11, 16)}`;

const known = new Date("2027-06-04T18:30Z");                 // a Friday evening
const due = new Date(known.getTime() + 3 * DAY);
console.log("leak known:", weekdayAndTime(known), "| detailed report due:", weekdayAndTime(due));
const asked = new Date("2027-06-04");
console.log("a request of a person, answered within 90 days: until", iso(new Date(asked.getTime() + 90 * DAY)));
