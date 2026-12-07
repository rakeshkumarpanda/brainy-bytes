// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx guard.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A hand written type guard: after it returns true, TypeScript knows the exact shape.
type Booking = { name: string; seats: number; travelClass: "SL" | "3A" | "2A" };

function isBooking(x: unknown): x is Booking {
  if (typeof x !== "object" || x === null) return false;
  const o = x as Record<string, unknown>;
  return typeof o.name === "string"
    && Number.isInteger(o.seats) && (o.seats as number) >= 1 && (o.seats as number) <= 6
    && (o.travelClass === "SL" || o.travelClass === "3A" || o.travelClass === "2A");
}

const replies = [
  '{"name": "Asha", "seats": 2, "travelClass": "3A"}',
  '{"name": "Asha", "seats": "2", "travelClass": "3A"}',
  '{"name": "Asha", "seats": 9, "travelClass": "1A"}',
];
for (const r of replies) {
  const data: unknown = JSON.parse(r);
  if (isBooking(data)) console.log("valid:", data.name, data.seats, data.travelClass);
  else console.log("rejected:", r);
}
