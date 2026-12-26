// Program "park" in JavaScript, from the Brainy Bytes System Design subject.

const NEED = { bike: 1, car: 2, van: 3 };                         // the smallest spot size that fits

// First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours.
class HourlyFee {
  cents(minutes) {
    const m = Math.max(minutes, 1), days = Math.floor(m / 1440), hours = Math.ceil((m % 1440) / 60);
    const today = hours === 0 ? 0 : Math.min(2000, 300 + 200 * (hours - 1));
    return days * 2000 + today;
  }
}

class ParkingLot {
  #free;
  #tickets = new Map();
  #fee;

  constructor(spots, fee) {
    this.#free = [...spots].sort((a, b) => a.size - b.size);      // small ones first
    this.#fee = fee;
  }

  enter(plate, kind, now) {
    if (this.#tickets.has(plate)) return null;
    const i = this.#free.findIndex(s => s.size >= NEED[kind]);
    if (i < 0) return null;
    const [spot] = this.#free.splice(i, 1);
    const ticket = { plate, spot, since: now };
    this.#tickets.set(plate, ticket);
    return ticket;
  }

  leave(plate, now) {
    const ticket = this.#tickets.get(plate);
    if (!ticket) return null;
    this.#tickets.delete(plate);
    this.#free.push(ticket.spot);
    this.#free.sort((a, b) => a.size - b.size);
    return this.#fee.cents(now - ticket.since);
  }
}

const lot = new ParkingLot([{ name: 'L1', size: 3 }, { name: 'M1', size: 2 }, { name: 'S1', size: 1 }, { name: 'M2', size: 2 }], new HourlyFee());
for (const [plate, kind, now] of [['B7', 'bike', 0], ['C1', 'car', 5], ['C2', 'car', 10], ['C3', 'car', 20], ['V9', 'van', 30], ['C1', 'car', 31]]) {
  const t = lot.enter(plate, kind, now);
  console.log(`${plate} ${kind}: ${t ? 'spot ' + t.spot.name : 'no'}`);
}
console.log('C3 pays', lot.leave('C3', 115));
console.log('C3 again:', lot.leave('C3', 116) === null ? 'no' : 'yes');
const van = lot.enter('V9', 'van', 120);
console.log('V9 van:', van ? 'spot ' + van.spot.name : 'no');
console.log('V9 pays', lot.leave('V9', 120 + 1440 + 61));
