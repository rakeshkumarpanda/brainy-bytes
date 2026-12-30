// 1.5 The design interview method
// Program "order" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node order.ts (Node.js 22.18 or newer).

// Scans of one parcel in the order in which they reach us. One comes twice, and one comes late.
type Scan = { eventId: string; scannedAt: string; text: string };

const arrivals: Scan[] = [
  { eventId: "e1", scannedAt: "08:00", text: "accepted in Pune" },
  { eventId: "e2", scannedAt: "14:10", text: "left Pune" },
  { eventId: "e4", scannedAt: "19:45", text: "out for delivery" },
  { eventId: "e4", scannedAt: "19:45", text: "out for delivery" },      // the scanner got no answer and sent it again
  { eventId: "e5", scannedAt: "20:30", text: "delivered" },
  { eventId: "e3", scannedAt: "18:20", text: "arrived in Mumbai" },     // this scanner had no network for two hours
];

// The simple way: count every message and let the newest message win.
let count = 0, status = "";
for (const scan of arrivals) {
  count++;
  status = scan.text;
}
console.log("by arrival:  ", count, "scans, status:", status);

// The careful way: one row per event id, and the time of the scan decides.
const rows = new Map<string, Scan>();
let latest = arrivals[0];
for (const scan of arrivals) {
  if (rows.has(scan.eventId)) continue;
  rows.set(scan.eventId, scan);
  if (scan.scannedAt > latest.scannedAt) latest = scan;
}
console.log("by scan time:", rows.size, "scans, status:", latest.text);
