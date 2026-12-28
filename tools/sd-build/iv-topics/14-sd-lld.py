# Interviews 8.14: the low level design round. Checked against Nancy Leveson and Clark Turner, "An Investigation of the
# Therac-25 Accidents" (IEEE Computer 26, July 1993, read in the MIT copy, part 3: the Yakima accident of 17 January 1987 and the
# variable Class3), the Python 3.14 documentation of threading.Lock, the Java SE 21 documentation of ReentrantLock and the
# Node.js 22 documentation (type stripping). The time plan and the examples are of this course. No company publishes the
# way in which it scores this round, and nothing here claims so. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl
from lldkit import four

chapter('sd-lld')
K = Kit()

K.code('fees', r'''
# The interviewer changes his mind three times. The lot is never opened, only the fee is put together anew.
class HourlyFee:
    def cents(self, minutes):
        days, rest = divmod(max(minutes, 1), 1440)
        hours = (rest + 59) // 60
        return days * 2000 + (min(2000, 300 + 200 * (hours - 1)) if hours else 0)

class FreeStart:                                   # "the first ten minutes should be free"
    def __init__(self, inner, minutes): self.inner, self.minutes = inner, minutes
    def cents(self, minutes):
        return 0 if minutes <= self.minutes else self.inner.cents(minutes)

class Resident:                                    # "people who live here pay half"
    def __init__(self, inner): self.inner = inner
    def cents(self, minutes): return self.inner.cents(minutes) // 2

class AtMost:                                      # "but on Sundays never more than 4.00"
    def __init__(self, inner, limit): self.inner, self.limit = inner, limit
    def cents(self, minutes): return min(self.limit, self.inner.cents(minutes))

plain = HourlyFee()
rules = {
    "plain": plain,
    "free start": FreeStart(plain, 10),
    "resident": Resident(FreeStart(plain, 10)),
    "resident Sunday": AtMost(Resident(FreeStart(plain, 10)), 400),
}
print(f"{'minutes':16s}", *(f"{m:5d}" for m in (8, 60, 61, 300)))
for name, fee in rules.items():
    print(f"{name:16s}", *(f"{fee.cents(m):5d}" for m in (8, 60, 61, 300)))
''')
K.code('invariant', r'''
# Random cars come and go. After every step we check the rule that must always be true.
import random

class Lot:
    def __init__(self, names): self.all, self.free, self.used = set(names), list(names), {}
    def enter(self, plate):
        if plate in self.used or not self.free: return False
        self.used[plate] = self.free.pop()
        return True
    def leave(self, plate):
        if plate not in self.used: return False
        self.free.append(self.used.pop(plate))
        return True

class ForgetfulLot(Lot):                           # one check is missing
    def enter(self, plate):
        if not self.free: return False
        self.used[plate] = self.free.pop()
        return True

def broken(lot):
    places = lot.free + list(lot.used.values())
    if len(places) != len(set(places)): return "a spot is there twice"
    if set(places) != lot.all: return "a spot is lost"

def first_fault(kind, seed, steps=1000):
    dice, lot = random.Random(seed), kind(["S1", "M1", "L1"])
    for n in range(1, steps + 1):
        what, plate = dice.choice(("enter", "leave")), dice.choice("ABCD")
        getattr(lot, what)(plate)
        if broken(lot): return f"step {n}, {what} {plate}: {broken(lot)}"
    return f"{steps} steps without a fault"

for kind in (Lot, ForgetfulLot):
    print(f"{kind.__name__:13s}", first_fault(kind, seed=7))
''', long=True)

DEAD = r'''
# Two employees move money between two boxes in opposite directions. Each needs both boxes at the same time.
import threading
import time


class Box:
    def __init__(self, name, cents):
        self.name, self.cents, self.lock = name, cents, threading.Lock()


def move(a, b, cents, in_order, answers):
    first, second = sorted((a, b), key=lambda box: box.name) if in_order else (a, b)
    with first.lock:
        time.sleep(0.05)                                   # enough time for the other one to take his first box
        if not second.lock.acquire(timeout=0.5):
            answers.append("gave up")
            return
        try:
            a.cents -= cents
            b.cents += cents
            answers.append("done")
        finally:
            second.lock.release()


for in_order in (False, True):
    north, south, answers = Box("north", 1000), Box("south", 1000), []
    jobs = [threading.Thread(target=move, args=(north, south, 300, in_order, answers)),
            threading.Thread(target=move, args=(south, north, 100, in_order, answers))]
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
    label = "always north first:" if in_order else "each his own order: "
    print(label, "at least one gave up" if "gave up" in answers else "both done",
          "" if not in_order else f"north {north.cents} south {south.cents}")
'''

PARK = {'python': r'''
from dataclasses import dataclass

NEED = {"bike": 1, "car": 2, "van": 3}               # the smallest spot size that fits


@dataclass
class Spot:
    name: str
    size: int


@dataclass
class Ticket:
    plate: str
    spot: Spot
    since: int                                       # minutes


class HourlyFee:
    """First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours."""

    def cents(self, minutes):
        days, rest = divmod(max(minutes, 1), 1440)
        hours = (rest + 59) // 60
        today = min(2000, 300 + 200 * (hours - 1)) if hours else 0
        return days * 2000 + today


class ParkingLot:
    def __init__(self, spots, fee):
        self._free = sorted(spots, key=lambda s: s.size)     # small ones first
        self._tickets = {}                                   # plate to ticket
        self._fee = fee

    def enter(self, plate, kind, now):
        if plate in self._tickets:
            return None
        for spot in self._free:
            if spot.size >= NEED[kind]:
                self._free.remove(spot)
                ticket = Ticket(plate, spot, now)
                self._tickets[plate] = ticket
                return ticket
        return None

    def leave(self, plate, now):
        ticket = self._tickets.pop(plate, None)
        if ticket is None:
            return None
        self._free.append(ticket.spot)
        self._free.sort(key=lambda s: s.size)
        return self._fee.cents(now - ticket.since)


lot = ParkingLot([Spot("L1", 3), Spot("M1", 2), Spot("S1", 1), Spot("M2", 2)], HourlyFee())
for plate, kind, now in [("B7", "bike", 0), ("C1", "car", 5), ("C2", "car", 10), ("C3", "car", 20), ("V9", "van", 30), ("C1", "car", 31)]:
    t = lot.enter(plate, kind, now)
    print(f"{plate} {kind}: " + (f"spot {t.spot.name}" if t else "no"))
print("C3 pays", lot.leave("C3", 115))
print("C3 again:", "no" if lot.leave("C3", 116) is None else "yes")
t = lot.enter("V9", "van", 120)
print("V9 van:", "spot " + t.spot.name if t else "no")
print("V9 pays", lot.leave("V9", 120 + 1440 + 61))
''', 'java': r'''
import java.util.*;

public class park {
    enum Kind { BIKE(1), CAR(2), VAN(3); final int need; Kind(int need) { this.need = need; } }

    record Spot(String name, int size) {}

    record Ticket(String plate, Spot spot, int since) {}

    interface Fee { int cents(int minutes); }

    /** First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours. */
    static class HourlyFee implements Fee {
        public int cents(int minutes) {
            int m = Math.max(minutes, 1), days = m / 1440, hours = (m % 1440 + 59) / 60;
            int today = hours == 0 ? 0 : Math.min(2000, 300 + 200 * (hours - 1));
            return days * 2000 + today;
        }
    }

    static class ParkingLot {
        private final List<Spot> free;
        private final Map<String, Ticket> tickets = new HashMap<>();
        private final Fee fee;

        ParkingLot(List<Spot> spots, Fee fee) {
            this.free = new ArrayList<>(spots);
            this.free.sort(Comparator.comparingInt(Spot::size));
            this.fee = fee;
        }

        Optional<Ticket> enter(String plate, Kind kind, int now) {
            if (tickets.containsKey(plate)) return Optional.empty();
            for (Spot spot : free) {
                if (spot.size() >= kind.need) {
                    free.remove(spot);
                    Ticket ticket = new Ticket(plate, spot, now);
                    tickets.put(plate, ticket);
                    return Optional.of(ticket);
                }
            }
            return Optional.empty();
        }

        OptionalInt leave(String plate, int now) {
            Ticket ticket = tickets.remove(plate);
            if (ticket == null) return OptionalInt.empty();
            free.add(ticket.spot());
            free.sort(Comparator.comparingInt(Spot::size));
            return OptionalInt.of(fee.cents(now - ticket.since()));
        }
    }

    static String show(Optional<Ticket> t) { return t.map(x -> "spot " + x.spot().name()).orElse("no"); }

    public static void main(String[] args) {
        ParkingLot lot = new ParkingLot(List.of(new Spot("L1", 3), new Spot("M1", 2), new Spot("S1", 1), new Spot("M2", 2)), new HourlyFee());
        System.out.println("B7 bike: " + show(lot.enter("B7", Kind.BIKE, 0)));
        System.out.println("C1 car: " + show(lot.enter("C1", Kind.CAR, 5)));
        System.out.println("C2 car: " + show(lot.enter("C2", Kind.CAR, 10)));
        System.out.println("C3 car: " + show(lot.enter("C3", Kind.CAR, 20)));
        System.out.println("V9 van: " + show(lot.enter("V9", Kind.VAN, 30)));
        System.out.println("C1 car: " + show(lot.enter("C1", Kind.CAR, 31)));
        System.out.println("C3 pays " + lot.leave("C3", 115).getAsInt());
        System.out.println("C3 again: " + (lot.leave("C3", 116).isEmpty() ? "no" : "yes"));
        System.out.println("V9 van: " + show(lot.enter("V9", Kind.VAN, 120)));
        System.out.println("V9 pays " + lot.leave("V9", 120 + 1440 + 61).getAsInt());
    }
}
''', 'javascript': r'''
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
''', 'typescript': r'''
type Kind = 'bike' | 'car' | 'van';
const NEED: Record<Kind, number> = { bike: 1, car: 2, van: 3 };   // the smallest spot size that fits

interface Spot { name: string; size: number }
interface Ticket { plate: string; spot: Spot; since: number }
interface Fee { cents(minutes: number): number }

/** First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours. */
class HourlyFee implements Fee {
  cents(minutes: number): number {
    const m = Math.max(minutes, 1), days = Math.floor(m / 1440), hours = Math.ceil((m % 1440) / 60);
    const today = hours === 0 ? 0 : Math.min(2000, 300 + 200 * (hours - 1));
    return days * 2000 + today;
  }
}

class ParkingLot {
  private free: Spot[];
  private tickets = new Map<string, Ticket>();
  private fee: Fee;

  constructor(spots: Spot[], fee: Fee) {
    this.free = [...spots].sort((a, b) => a.size - b.size);       // small ones first
    this.fee = fee;
  }

  enter(plate: string, kind: Kind, now: number): Ticket | null {
    if (this.tickets.has(plate)) return null;
    const i = this.free.findIndex(s => s.size >= NEED[kind]);
    if (i < 0) return null;
    const [spot] = this.free.splice(i, 1);
    const ticket = { plate, spot, since: now };
    this.tickets.set(plate, ticket);
    return ticket;
  }

  leave(plate: string, now: number): number | null {
    const ticket = this.tickets.get(plate);
    if (!ticket) return null;
    this.tickets.delete(plate);
    this.free.push(ticket.spot);
    this.free.sort((a, b) => a.size - b.size);
    return this.fee.cents(now - ticket.since);
  }
}

const lot = new ParkingLot([{ name: 'L1', size: 3 }, { name: 'M1', size: 2 }, { name: 'S1', size: 1 }, { name: 'M2', size: 2 }], new HourlyFee());
const arrivals: [string, Kind, number][] = [['B7', 'bike', 0], ['C1', 'car', 5], ['C2', 'car', 10], ['C3', 'car', 20], ['V9', 'van', 30], ['C1', 'car', 31]];
for (const [plate, kind, now] of arrivals) {
  const t = lot.enter(plate, kind, now);
  console.log(`${plate} ${kind}: ${t ? 'spot ' + t.spot.name : 'no'}`);
}
console.log('C3 pays', lot.leave('C3', 115));
console.log('C3 again:', lot.leave('C3', 116) === null ? 'no' : 'yes');
const van = lot.enter('V9', 'van', 120);
console.log('V9 van:', van ? 'spot ' + van.spot.name : 'no');
console.log('V9 pays', lot.leave('V9', 120 + 1440 + 61));
'''}
LIFT = {'python': r'''
class Lift:
    """One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still."""

    def __init__(self, floor, top):
        self.floor, self.top = floor, top
        self.state = "idle"                          # idle, up, down
        self.calls = set()

    def call(self, floor):
        if not 0 <= floor <= self.top:
            return False
        self.calls.add(floor)
        return True

    def _choose(self):
        above = any(f > self.floor for f in self.calls)
        below = any(f < self.floor for f in self.calls)
        if self.state == "up":
            return "up" if above else "down" if below else "idle"
        if self.state == "down":
            return "down" if below else "up" if above else "idle"
        if not self.calls:
            return "idle"
        nearest = min(self.calls, key=lambda f: (abs(f - self.floor), f))
        return "up" if nearest > self.floor else "down"

    def step(self):
        if self.floor in self.calls:
            self.calls.remove(self.floor)
            self.state = self._choose()
            return "open"
        self.state = self._choose()
        if self.state == "up":
            self.floor += 1
        elif self.state == "down":
            self.floor -= 1
        return self.state


lift = Lift(3, 9)
for f in (5, 2, 8, 1):
    lift.call(f)
print("floor 12:", "yes" if lift.call(12) else "no")
log, moved = [], 0
for t in range(40):
    if t == 4:
        lift.call(6)                                 # somebody presses while the lift is moving
    did = lift.step()
    if did == "idle":
        break
    if did == "open":
        log.append(f"{lift.floor}@{t}")
    else:
        moved += 1
print("stops:", " ".join(log))
print("floors moved:", moved, "and now", lift.state)
''', 'java': r'''
import java.util.*;

public class lift {
    enum State { IDLE, UP, DOWN }

    /** One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still. */
    static class Lift {
        private int floor;
        private final int top;
        private State state = State.IDLE;
        private final TreeSet<Integer> calls = new TreeSet<>();

        Lift(int floor, int top) { this.floor = floor; this.top = top; }

        int floor() { return floor; }

        State state() { return state; }

        boolean call(int f) {
            if (f < 0 || f > top) return false;
            calls.add(f);
            return true;
        }

        private State choose() {
            Integer up = calls.higher(floor), down = calls.lower(floor);
            if (up == null && down == null) return State.IDLE;
            if (up == null) return State.DOWN;
            if (down == null) return State.UP;
            if (state != State.IDLE) return state;
            return up - floor < floor - down ? State.UP : State.DOWN;
        }

        String step() {
            if (calls.remove(floor)) {
                state = choose();
                return "open";
            }
            state = choose();
            if (state == State.UP) floor++;
            else if (state == State.DOWN) floor--;
            return state.name().toLowerCase();
        }
    }

    public static void main(String[] args) {
        Lift lift = new Lift(3, 9);
        for (int f : new int[] {5, 2, 8, 1}) lift.call(f);
        System.out.println("floor 12: " + (lift.call(12) ? "yes" : "no"));
        List<String> log = new ArrayList<>();
        int moved = 0;
        for (int t = 0; t < 40; t++) {
            if (t == 4) lift.call(6);                // somebody presses while the lift is moving
            String did = lift.step();
            if (did.equals("idle")) break;
            if (did.equals("open")) log.add(lift.floor() + "@" + t);
            else moved++;
        }
        System.out.println("stops: " + String.join(" ", log));
        System.out.println("floors moved: " + moved + " and now " + lift.state().name().toLowerCase());
    }
}
''', 'javascript': r'''
// One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still.
class Lift {
  floor;
  state = 'idle';                                    // idle, up, down
  #top;
  #calls = new Set();

  constructor(floor, top) { this.floor = floor; this.#top = top; }

  call(f) {
    if (f < 0 || f > this.#top) return false;
    this.#calls.add(f);
    return true;
  }

  #choose() {
    const all = [...this.#calls], above = all.some(f => f > this.floor), below = all.some(f => f < this.floor);
    if (!above && !below) return 'idle';
    if (!above) return 'down';
    if (!below) return 'up';
    if (this.state !== 'idle') return this.state;
    const near = all.sort((a, b) => Math.abs(a - this.floor) - Math.abs(b - this.floor) || a - b)[0];
    return near > this.floor ? 'up' : 'down';
  }

  step() {
    if (this.#calls.delete(this.floor)) {
      this.state = this.#choose();
      return 'open';
    }
    this.state = this.#choose();
    if (this.state === 'up') this.floor++;
    else if (this.state === 'down') this.floor--;
    return this.state;
  }
}

const lift = new Lift(3, 9);
for (const f of [5, 2, 8, 1]) lift.call(f);
console.log('floor 12:', lift.call(12) ? 'yes' : 'no');
const log = [];
let moved = 0;
for (let t = 0; t < 40; t++) {
  if (t === 4) lift.call(6);                         // somebody presses while the lift is moving
  const did = lift.step();
  if (did === 'idle') break;
  if (did === 'open') log.push(`${lift.floor}@${t}`);
  else moved++;
}
console.log('stops:', log.join(' '));
console.log('floors moved:', moved, 'and now', lift.state);
''', 'typescript': r'''
type State = 'idle' | 'up' | 'down';

/** One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still. */
class Lift {
  floor: number;
  state: State = 'idle';
  private top: number;
  private calls = new Set<number>();

  constructor(floor: number, top: number) { this.floor = floor; this.top = top; }

  call(f: number): boolean {
    if (f < 0 || f > this.top) return false;
    this.calls.add(f);
    return true;
  }

  private choose(): State {
    const all = [...this.calls], above = all.some(f => f > this.floor), below = all.some(f => f < this.floor);
    if (!above && !below) return 'idle';
    if (!above) return 'down';
    if (!below) return 'up';
    if (this.state !== 'idle') return this.state;
    const near = all.sort((a, b) => Math.abs(a - this.floor) - Math.abs(b - this.floor) || a - b)[0];
    return near > this.floor ? 'up' : 'down';
  }

  step(): State | 'open' {
    if (this.calls.delete(this.floor)) {
      this.state = this.choose();
      return 'open';
    }
    this.state = this.choose();
    if (this.state === 'up') this.floor++;
    else if (this.state === 'down') this.floor--;
    return this.state;
  }
}

const lift = new Lift(3, 9);
for (const f of [5, 2, 8, 1]) lift.call(f);
console.log('floor 12:', lift.call(12) ? 'yes' : 'no');
const log: string[] = [];
let moved = 0;
for (let t = 0; t < 40; t++) {
  if (t === 4) lift.call(6);                         // somebody presses while the lift is moving
  const did = lift.step();
  if (did === 'idle') break;
  if (did === 'open') log.push(`${lift.floor}@${t}`);
  else moved++;
}
console.log('stops:', log.join(' '));
console.log('floors moved:', moved, 'and now', lift.state);
'''}
OWE = {'python': r'''
def equal(cents, people):
    """Share the last cents out one by one, so that the shares always add up."""
    share, rest = divmod(cents, len(people))
    return {p: share + (1 if i < rest else 0) for i, p in enumerate(people)}


class Group:
    def __init__(self, people):
        self._balance = {p: 0 for p in people}       # above zero: gets money. The sum is always 0

    def spend(self, payer, cents, shares):
        if cents <= 0 or sum(shares.values()) != cents or not {payer, *shares} <= self._balance.keys():
            return False
        self._balance[payer] += cents
        for person, share in shares.items():
            self._balance[person] -= share
        return True

    def balances(self):
        return dict(self._balance)

    def settle(self):
        left, plan = self.balances(), []
        while True:
            poor = min(left, key=lambda p: (left[p], p))
            rich = min(left, key=lambda p: (-left[p], p))
            cents = min(-left[poor], left[rich])
            if cents == 0:
                return plan
            left[poor] += cents
            left[rich] -= cents
            plan.append((poor, rich, cents))


trip = Group(["Ana", "Ben", "Cem", "Dia"])
everybody = ["Ana", "Ben", "Cem", "Dia"]
trip.spend("Ana", 10000, equal(10000, ["Ana", "Ben", "Cem"]))
trip.spend("Ben", 6000, equal(6000, everybody))
trip.spend("Cem", 2500, {"Ana": 1000, "Dia": 1500})
print("wrong sum:", "yes" if trip.spend("Dia", 900, {"Ana": 400, "Ben": 400}) else "no")
print("balances:", " ".join(f"{p} {c}" for p, c in trip.balances().items()))
print("sum:", sum(trip.balances().values()))
for poor, rich, cents in trip.settle():
    print(f"{poor} gives {rich} {cents}")
''', 'java': r'''
import java.util.*;

public class owe {
    record Payment(String from, String to, int cents) {}

    /** Share the last cents out one by one, so that the shares always add up. */
    static Map<String, Integer> equal(int cents, List<String> people) {
        Map<String, Integer> shares = new LinkedHashMap<>();
        int share = cents / people.size(), rest = cents % people.size();
        for (int i = 0; i < people.size(); i++) shares.put(people.get(i), share + (i < rest ? 1 : 0));
        return shares;
    }

    static class Group {
        private final Map<String, Integer> balance = new LinkedHashMap<>();   // above zero: gets money. The sum is always 0

        Group(List<String> people) { for (String p : people) balance.put(p, 0); }

        boolean spend(String payer, int cents, Map<String, Integer> shares) {
            int sum = shares.values().stream().mapToInt(Integer::intValue).sum();
            if (cents <= 0 || sum != cents || !balance.containsKey(payer) || !balance.keySet().containsAll(shares.keySet())) return false;
            balance.merge(payer, cents, Integer::sum);
            shares.forEach((person, share) -> balance.merge(person, -share, Integer::sum));
            return true;
        }

        Map<String, Integer> balances() { return new LinkedHashMap<>(balance); }

        List<Payment> settle() {
            Map<String, Integer> left = balances();
            List<Payment> plan = new ArrayList<>();
            while (true) {
                String poor = null, rich = null;
                for (String p : left.keySet()) {
                    if (poor == null || left.get(p) < left.get(poor)) poor = p;
                    if (rich == null || left.get(p) > left.get(rich)) rich = p;
                }
                int cents = Math.min(-left.get(poor), left.get(rich));
                if (cents == 0) return plan;
                left.merge(poor, cents, Integer::sum);
                left.merge(rich, -cents, Integer::sum);
                plan.add(new Payment(poor, rich, cents));
            }
        }
    }

    public static void main(String[] args) {
        List<String> everybody = List.of("Ana", "Ben", "Cem", "Dia");
        Group trip = new Group(everybody);
        trip.spend("Ana", 10000, equal(10000, List.of("Ana", "Ben", "Cem")));
        trip.spend("Ben", 6000, equal(6000, everybody));
        trip.spend("Cem", 2500, Map.of("Ana", 1000, "Dia", 1500));
        System.out.println("wrong sum: " + (trip.spend("Dia", 900, Map.of("Ana", 400, "Ben", 400)) ? "yes" : "no"));
        StringJoiner line = new StringJoiner(" ", "balances: ", "");
        trip.balances().forEach((p, c) -> line.add(p + " " + c));
        System.out.println(line);
        System.out.println("sum: " + trip.balances().values().stream().mapToInt(Integer::intValue).sum());
        for (Payment p : trip.settle()) System.out.println(p.from() + " gives " + p.to() + " " + p.cents());
    }
}
''', 'javascript': r'''
// Share the last cents out one by one, so that the shares always add up.
function equal(cents, people) {
  const share = Math.floor(cents / people.length), rest = cents % people.length;
  return Object.fromEntries(people.map((p, i) => [p, share + (i < rest ? 1 : 0)]));
}

class Group {
  #balance = new Map();       // above zero: gets money. The sum is always 0

  constructor(people) { for (const p of people) this.#balance.set(p, 0); }

  spend(payer, cents, shares) {
    const sum = Object.values(shares).reduce((a, b) => a + b, 0);
    if (cents <= 0 || sum !== cents || ![payer, ...Object.keys(shares)].every(p => this.#balance.has(p))) return false;
    this.#add(payer, cents);
    for (const [person, share] of Object.entries(shares)) this.#add(person, -share);
    return true;
  }

  #add(person, cents) { this.#balance.set(person, this.#balance.get(person) + cents); }

  balances() { return [...this.#balance]; }

  settle() {
    const left = new Map(this.#balance), plan = [];
    for (;;) {
      const order = [...left].sort((a, b) => a[1] - b[1] || (a[0] < b[0] ? -1 : 1));
      const [poor, low] = order[0], high = order[order.length - 1][1];
      const rich = order.find(x => x[1] === high)[0], cents = Math.min(-low, high);
      if (cents === 0) return plan;
      left.set(poor, low + cents);
      left.set(rich, high - cents);
      plan.push({ from: poor, to: rich, cents });
    }
  }
}

const everybody = ['Ana', 'Ben', 'Cem', 'Dia'];
const trip = new Group(everybody);
trip.spend('Ana', 10000, equal(10000, ['Ana', 'Ben', 'Cem']));
trip.spend('Ben', 6000, equal(6000, everybody));
trip.spend('Cem', 2500, { Ana: 1000, Dia: 1500 });
console.log('wrong sum:', trip.spend('Dia', 900, { Ana: 400, Ben: 400 }) ? 'yes' : 'no');
console.log('balances:', trip.balances().map(([p, c]) => `${p} ${c}`).join(' '));
console.log('sum:', trip.balances().reduce((s, x) => s + x[1], 0));
for (const p of trip.settle()) console.log(`${p.from} gives ${p.to} ${p.cents}`);
''', 'typescript': r'''
type Shares = Record<string, number>;
interface Payment { from: string; to: string; cents: number }

/** Share the last cents out one by one, so that the shares always add up. */
function equal(cents: number, people: string[]): Shares {
  const share = Math.floor(cents / people.length), rest = cents % people.length;
  return Object.fromEntries(people.map((p, i) => [p, share + (i < rest ? 1 : 0)]));
}

class Group {
  private balance = new Map<string, number>();       // above zero: gets money. The sum is always 0

  constructor(people: string[]) { for (const p of people) this.balance.set(p, 0); }

  spend(payer: string, cents: number, shares: Shares): boolean {
    const sum = Object.values(shares).reduce((a, b) => a + b, 0);
    if (cents <= 0 || sum !== cents || ![payer, ...Object.keys(shares)].every(p => this.balance.has(p))) return false;
    this.add(payer, cents);
    for (const [person, share] of Object.entries(shares)) this.add(person, -share);
    return true;
  }

  private add(person: string, cents: number): void { this.balance.set(person, this.balance.get(person)! + cents); }

  balances(): [string, number][] { return [...this.balance]; }

  settle(): Payment[] {
    const left = new Map(this.balance), plan: Payment[] = [];
    for (;;) {
      const order = [...left].sort((a, b) => a[1] - b[1] || (a[0] < b[0] ? -1 : 1));
      const [poor, low] = order[0], high = order[order.length - 1][1];
      const rich = order.find(x => x[1] === high)![0], cents = Math.min(-low, high);
      if (cents === 0) return plan;
      left.set(poor, low + cents);
      left.set(rich, high - cents);
      plan.push({ from: poor, to: rich, cents });
    }
  }
}

const everybody = ['Ana', 'Ben', 'Cem', 'Dia'];
const trip = new Group(everybody);
trip.spend('Ana', 10000, equal(10000, ['Ana', 'Ben', 'Cem']));
trip.spend('Ben', 6000, equal(6000, everybody));
trip.spend('Cem', 2500, { Ana: 1000, Dia: 1500 });
console.log('wrong sum:', trip.spend('Dia', 900, { Ana: 400, Ben: 400 }) ? 'yes' : 'no');
console.log('balances:', trip.balances().map(([p, c]) => `${p} ${c}`).join(' '));
console.log('sum:', trip.balances().reduce((s, x) => s + x[1], 0));
for (const p of trip.settle()) console.log(`${p.from} gives ${p.to} ${p.cents}`);
'''}
RACE = {'python': r'''
import threading
import time


class Lot:
    def __init__(self, free, guarded):
        self.free, self.inside = free, 0
        self.lock = threading.Lock() if guarded else None

    def enter(self):
        if self.lock is None:
            return self._look_then_take()
        with self.lock:                              # one at a time from here to the end of the block
            return self._look_then_take()

    def _look_then_take(self):
        if self.free <= 0:
            return False
        time.sleep(0.05)                             # printing the ticket. The others are not waiting
        self.free -= 1
        self.inside += 1
        return True


def rush(lot, cars):
    answers = []
    threads = [threading.Thread(target=lambda: answers.append(lot.enter())) for _ in range(cars)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return answers.count(True)


for guarded in (False, True):
    lot = Lot(1, guarded)
    print("with a lock:" if guarded else "without:", rush(lot, 8), "of 8 cars got the last spot")
''', 'java': r'''
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.ReentrantLock;

public class race {
    static class Lot {
        private int free;
        private final ReentrantLock lock;

        Lot(int free, boolean guarded) { this.free = free; this.lock = guarded ? new ReentrantLock() : null; }

        boolean enter() throws InterruptedException {
            if (lock == null) return lookThenTake();
            lock.lock();                             // one at a time until unlock
            try {
                return lookThenTake();
            } finally {
                lock.unlock();                       // also when something goes wrong inside
            }
        }

        private boolean lookThenTake() throws InterruptedException {
            if (free <= 0) return false;
            Thread.sleep(50);                        // printing the ticket. The others are not waiting
            free--;
            return true;
        }
    }

    static int rush(Lot lot, int cars) throws Exception {
        try (ExecutorService pool = Executors.newFixedThreadPool(cars)) {
            List<Callable<Boolean>> jobs = new ArrayList<>();
            CountDownLatch gate = new CountDownLatch(cars);
            for (int i = 0; i < cars; i++) jobs.add(() -> { gate.countDown(); gate.await(); return lot.enter(); });
            int yes = 0;
            for (Future<Boolean> f : pool.invokeAll(jobs)) if (f.get()) yes++;
            return yes;
        }
    }

    public static void main(String[] args) throws Exception {
        for (boolean guarded : new boolean[] {false, true})
            System.out.println((guarded ? "with a lock: " : "without: ") + rush(new Lot(1, guarded), 8) + " of 8 cars got the last spot");
    }
}
''', 'javascript': r'''
const pause = ms => new Promise(done => setTimeout(done, ms));

class Lot {
  #free;
  #guarded;
  #line = Promise.resolve();                 // the end of the waiting line

  constructor(free, guarded) { this.#free = free; this.#guarded = guarded; }

  enter() {
    if (!this.#guarded) return this.#lookThenTake();
    const mine = this.#line.then(() => this.#lookThenTake());   // begin when the one before me is done
    this.#line = mine.catch(() => {});                         // an error must not block the line
    return mine;
  }

  async #lookThenTake() {
    if (this.#free <= 0) return false;
    await pause(20);                                 // printing the ticket. At await the others go on
    this.#free--;
    return true;
  }
}

async function rush(lot, cars) {
  const answers = await Promise.all(Array.from({ length: cars }, () => lot.enter()));
  return answers.filter(Boolean).length;
}

async function main() {
  for (const guarded of [false, true])
    console.log(guarded ? 'with a lock:' : 'without:', await rush(new Lot(1, guarded), 8), 'of 8 cars got the last spot');
}
main();
''', 'typescript': r'''
const pause = (ms: number) => new Promise<void>(done => setTimeout(done, ms));

class Lot {
  private free: number;
  private guarded: boolean;
  private line: Promise<unknown> = Promise.resolve();    // the end of the waiting line

  constructor(free: number, guarded: boolean) { this.free = free; this.guarded = guarded; }

  enter(): Promise<boolean> {
    if (!this.guarded) return this.lookThenTake();
    const mine = this.line.then(() => this.lookThenTake());   // begin when the one before me is done
    this.line = mine.catch(() => {});                         // an error must not block the line
    return mine;
  }

  private async lookThenTake(): Promise<boolean> {
    if (this.free <= 0) return false;
    await pause(20);                                 // printing the ticket. At await the others go on
    this.free--;
    return true;
  }
}

async function rush(lot: Lot, cars: number): Promise<number> {
  const answers = await Promise.all(Array.from({ length: cars }, () => lot.enter()));
  return answers.filter(Boolean).length;
}

async function main(): Promise<void> {
  for (const guarded of [false, true])
    console.log(guarded ? 'with a lock:' : 'without:', await rush(new Lot(1, guarded), 8), 'of 8 cars got the last spot');
}
main();
'''}

SHEET = '''Low level design, one sheet of paper            task: ______________________

Wishes         three things a user does, as sentences
Not today      what we leave out, agreed aloud
Nouns          things with a life of their own (they get a class)
               values without a life (they become a field or a record)
Always true    the rules that hold after every action (invariants)
Doors          the public methods, with what they return when the answer is no
May change     what the next wish could be, and which promise hides it
Two at once    which look and take must not be separated
Tests          one normal case, one refusal, one strange order'''

CLASSES = '''ParkingLot                              Fee  <<interface>>
  - free spots, small ones first          + cents(minutes)
  - tickets, by number plate                    ^
  - fee  ------------------------------------>  |
  + enter(plate, kind, now): ticket or no   HourlyFee
  + leave(plate, now): cents or no

Ticket  (a record)                      Spot  (a record)
  plate, spot, since                      name, size'''

LIFTTABLE = '''state   calls above   calls below   next state     what the lift does in this step
------  ------------  ------------  -------------  -------------------------------
any     no            no            idle           stands still
up      yes           any           up             one floor up
up      no            yes           down           one floor down
down    any           yes           down           one floor down
down    yes           no            up             one floor up
idle    yes           yes           towards the nearest call
idle    only one side has calls     towards that side
any     the present floor is called                opens the door, then chooses as above'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('round', 'The other design round', f'''
<h3>The town and the clock</h3>
<p>One person plans a town. She decides where the roads go, where the hospital stands and how many people may live there. Another person builds a clock. He decides which wheel turns which other wheel, how the hands are held and what happens when somebody turns them backwards. Both call their work design. If you ask the town planner for a clock, she draws a road to it.</p>
<p>All the cases of this section so far were towns: servers, queues, databases and millions of users. The low level design round is the clock. It is one program on one machine, and the question is which classes it has, what each of them knows, and how they work together. Typical tasks are a parking lot, a lift, a vending machine, a chess game or an app that shares costs among friends. The mechanism is small enough to be written, so you usually write some of it. One thing the picture does not show. A clock is finished when it leaves the workshop. Your program will be changed, and the interviewer will change it before the hour is over.</p>
<h3>Why drawing boxes does not help here</h3>
<p>People who come from the large design round start with an API gateway for the parking lot. People who come from algorithm puzzles start with a function of ninety lines that prints the right answer. Both have answered a question that was not asked. The first one shows no code that could work. The second shows code that works and cannot be changed.</p>
<p>What this round wants to see lies in between. You find the few things that matter in a vague description and give each of them one job. You say what must always be true, and you write code that keeps it true. And when a new wish comes, it fits in and nothing falls over. The last chapter gave you the tools for it. This one gives you the order in which to take them out of the box.</p>
<h3>Seven steps on one sheet</h3>
<p><b>Ask for the wishes.</b> Write three sentences of the kind &ldquo;a driver enters and gets a spot&rdquo;. Agree on what is left out. Three minutes are enough.</p>
<p><b>Collect the nouns.</b> Driver, car, spot, floor, ticket, gate, price. Then be strict. A noun becomes a class only if it has a life, which means that something about it changes and there is a rule for the change. A number plate has no life. It is a text. A spot that is never changed is a small record. Beginners make a class of every noun and end up with a Driver who does nothing.</p>
<p><b>Write down what is always true.</b> No spot holds two cars. Each car inside has exactly one ticket. Free spots and used spots together are all spots. These sentences are the most valuable thing on the sheet, and hardly anybody writes them.</p>
<p><b>Name the doors.</b> The doors are the public methods. For the parking lot there are two, enter and leave. Decide for each what it returns when the answer is no.</p>
<p><b>Find what may change.</b> The price will change, that is certain. Kinds of vehicles may come. The rule for choosing a spot may change. Put a promise in front of the one or two most likely ones and leave the others alone.</p>
<p><b>Write the core.</b> Begin with the class that keeps the invariants, not with the menu or the printing. Say what you are doing while you write.</p>
<p><b>Shake it.</b> Go through one normal case and one strange one by hand. Then speak about two visitors at the same moment.</p>
{tmpl('one sheet for the round', SHEET)}
<h3>Where the minutes go</h3>
<p>Suppose you have 45 minutes. A plan that works well is 5 for the wishes, 8 for nouns, rules and doors, 20 for the code of the core, 5 for walking through it, and 7 for the new wish and for two visitors at once. It adds up to 45. This is a suggestion of this course and not a rule of any company. The most frequent failure is not a wrong class. It is that after 35 minutes there are nine beautiful empty classes and not one method that does something.</p>
<p>So keep a rule for yourself. When a third of the time is over, the first real method should be on the way. Interfaces, getters and constructors are quickly written and prove little. The method enter is where your design shows whether it is true.</p>
<h3>From a sentence to the nouns, by hand</h3>
<p>Take a task you will not find in the later lessons: a coat check in a theatre. A guest gives a coat and gets a number. After the play he gives the number and gets the coat. Each coat costs 2.00. After midnight the remaining coats go to an office.</p>
<p>The nouns are guest, coat, number, hook, theatre, price, midnight and office. Guest: we never need to know anything about him, whoever has the number gets the coat. No class. Coat: we only need to find it again. The hook is the place where it hangs, and that is all we store. Number: here is something interesting. A number is free, then in use, then free again. The rule is that a number in use belongs to exactly one coat. So there is one class, the CoatCheck, which holds the free hooks and the used ones. Price: a promise or, honestly, a constant. Midnight: a method close that returns all remaining numbers.</p>
<p>Eight nouns gave one class with three doors: give, fetch and close. If that seems too little to you, look at the invariant again. There is only one, and one class can keep it. The number of classes is not a grade.</p>
<h3>Speak in decisions</h3>
<p>The interviewer cannot look into your head, and silent typing leaves him to guess. Tell him the forks in the road. &ldquo;I could let each spot know its car, or let the lot keep a table from car to spot. When a car leaves, I have the plate and need the spot, so the table answers my question directly. I take the table.&rdquo; Three sentences, two ways, one reason. This is exactly what a good colleague does in a review.</p>
<p>Also say what you do not do. &ldquo;I return nothing if there is no spot, because a full lot is daily life. If somebody calls leave with a negative time, that is a bug in our own code, and I would raise an error.&rdquo; One sentence like this tells more about your experience than a further design pattern.</p>
{field('low level design outside of interviews', [
    ['A new part of the program is planned', 'Write the doors and the invariants first, half a page, and show them to somebody before the code'],
    ['A class has 40 public methods', 'Ask who calls which. Usually there are three classes inside'],
    ['Bugs come back in the same corner', 'Look for the sentence that should always be true, and for the code that changes the data without asking'],
    ['The design has to be explained to a new colleague', 'Walk one request through the classes with a pencil. If this takes more than ten minutes, the cut is wrong']])}
<h3>A wrong belief about this round</h3>
<p>Many prepare by learning thirty class diagrams by heart. In the interview they recognise &ldquo;parking lot&rdquo; and draw the diagram from memory, with a class ParkingAttendant that nobody has asked for. The moment the interviewer says that this lot is for bicycles and is free of charge, the memory is of no use. Learn the order of the questions. It fits the bicycles too.</p>
<p>If you remember one thing, let it be this: first the sentences that are always true, then the doors, then the code that keeps the sentences true. We will now do it three times, with a parking lot, a lift and a holiday budget.</p>
{see('system-design', 'sd-oop-patterns', 'Object oriented design and patterns', 'Classes, promises, SOLID and the patterns, from the beginning.')}
''', kw=['low level design', 'LLD', 'object oriented design interview', 'class diagram', 'invariant', 'nouns and verbs', 'machine coding'])

K.lesson('parking', 'The parking lot', f'''
<h3>What the man in the booth knows</h3>
<p>At the entrance of a small car park sits a man with a wooden board. On the board hang tags, one for each empty spot, the small ones on top. When a motorbike comes, he takes the first tag. For a car he goes past the small ones to the first tag that is large enough. He writes the number plate, the spot and the time on a slip and hangs it on a nail. When the car leaves, he finds the slip, calculates the price and hangs the tag back on the board.</p>
<p>He does not walk around and look for empty places. He does not know the names of the drivers. All he needs is the board and the nail. We will build this man. The board is a list of free spots sorted by size, the nail is a table from plate to ticket, and his two actions are the two doors of our class. He is better than our program in one way: if two cars arrive together, he simply looks at one of them first. Our program needs to be told to do that, and a later lesson does it.</p>
<h3>Five minutes of questions</h3>
<p>We ask which vehicles there are: motorbikes, cars and vans. We ask whether a small one may stand in a large spot. Yes, if nothing smaller is free. We ask how the price works. The first hour costs 3.00, each further hour that has begun costs 2.00, and a day never costs more than 20.00. We ask whether there are several gates. Yes, two. We write this down for later. We leave out reservations, payment by card and monthly customers.</p>
<p>Always true: a spot is either on the board or on exactly one slip. A plate has at most one slip. That is all. If both sentences hold, no two cars can be sent to the same place, and no place can get lost.</p>
<h3>Which spot to give</h3>
<p>Now comes the only real decision. Several free spots may fit. The simplest rule takes the first one that fits. The other rule takes the smallest one that fits. In the animation the spots stand in the order large, small, medium, medium. Let a bike, two cars and a van come and watch the van with each of the two rules.</p>
{viz('sdlldpark')}
<p>With the first rule the bike was sent to the large spot, simply because that one came first. The cars filled the medium ones. When the van came, the only free spot was the small one. With the second rule the bike took the small spot, and the van found the large one free. The number of spots was the same. The rule decided whether somebody had to go home.</p>
<p>In code the second rule costs almost nothing. We keep the free spots sorted by size. Then the first one that fits is also the smallest one that fits. The rule sits in the order of the list and not in an extra search.</p>
<h3>The classes, and why there are so few</h3>
{cfg('the classes of the parking lot', CLASSES, None, 'text')}
<p>There is no class for the vehicle. We know only its plate and its kind, and nothing about it changes. A family tree with Vehicle, Car and Van looks object oriented and would contain no behaviour. The kinds differ in one number, the size they need, so a small table is enough. Spot and Ticket are records, bundles of values that are never changed. The lot itself has a life, and it keeps both sentences. The price is hidden behind a promise, because it will change.</p>
<p>One more detail carries much weight. The time is a parameter. Neither enter nor leave looks at the clock. So we can park a car for 25 hours in a test that takes a microsecond.</p>
<h3>By hand</h3>
<p>The car C3 enters at minute 20 and leaves at minute 115. That is 95 minutes. One hour is full and the second one has begun, so two hours: 3.00 + 2.00 = 5.00. The van V9 comes at minute 120 and stays for 1,501 minutes. A day has 1,440, so one full day is 20.00. 61 minutes are left, which is two begun hours, 5.00. Together 25.00. We will look for both numbers in the output.</p>
<h3>The code in six languages</h3>
{four('park', 'A parking lot in six languages', PARK, {
    'python': {3: 'The kinds differ only in the size they need. A table is enough.', 24: 'Whole numbers for started hours: 61 minutes become 2.', 31: 'Sorted by size, so the first one that fits is the smallest one that fits.', 36: 'A plate has at most one slip. This line keeps the second sentence.', 40: 'The spot leaves the board and goes onto a slip in the same method.', 47: 'pop returns nothing for an unknown plate, so leaving twice does no harm.'},
    'java': {4: 'An enum with a field: the kinds and their sizes in one line.', 6: 'A record is a class whose values never change.', 32: 'Optional says in the type that the answer may be no.', 36: 'Removing while looping is safe here only because we leave the loop at once.'},
    'javascript': {4: 'No interface. The lot only needs an object with a method cents.', 24: 'The first spot that fits is the smallest one, because the list is sorted.', 26: 'splice takes the spot out of the list and returns it.'},
    'typescript': {1: 'A union of three words. The compiler refuses a fourth.', 27: 'The return type says that the answer may be null, so the caller must check it.', 31: 'splice takes the spot out of the list and returns it.'}})}
<p>The bike gets the small spot, and the cars C1 and C2 get the medium ones. C3 is a car and gets the large spot, because nothing smaller is left. So the van is sent away at minute 30. This is worth a remark in the interview: the rule is good and cannot see the future. C1 tries to enter a second time and hears no, since it has a slip already. That can be a camera that has read the same plate twice.</p>
<p>C3 pays 500 cents, as we calculated. Its second attempt to leave is refused, and nothing is added to the board. Then the van gets L1 and pays 2500 cents for its day and a bit. If you change the first line of the lot so that L1 is a medium spot, the van can never enter, and C3 still can.</p>
<h3>How fast, and does it matter</h3>
<p>A car that enters looks through the sorted list until it finds a fitting spot. With 500 spots that is at most 500 steps, a few microseconds. Sorting the list again after each departure is wasteful, and nobody will notice it at one car per second. Say so, and say what you would do if it mattered: keep one stack of free spots for each size. Then entering takes at most three looks and leaving takes one step, whatever the size of the lot.</p>
<p>If you start with the three stacks, you must explain them. If you start with the list and mention the stacks, you have shown both. A clear version first and the faster one in a sentence is nearly always the better order.</p>
<h3>What can go wrong with this design</h3>
<p>The board and the nail are in memory. When the program restarts, both are empty, while fifty cars stand in the lot. A real one writes each slip to a database before the gate opens. And the plate as a key relies on the camera. When it reads an O as a zero, the car cannot leave. So in real life the slip gets a number of its own, and the plate is only one way to find it.</p>
<p>It is often thought that a good answer needs floors, gates, attendants and display boards as classes. Each of them is a noun, and none of them adds a sentence that must be true. If the interviewer asks for floors, a floor can be a field of the spot, and the rule for choosing gets one more thing to compare. Add things when a wish needs them.</p>
<p>The parking lot teaches the core of the whole round. Two sentences that are always true, one class that guards them, and one promise at the place where the wind blows.</p>
''', kw=['parking lot', 'best fit', 'ticket', 'fee strategy', 'record', 'optional', 'entities'])

K.lesson('lift', 'The lift: a machine with states', f'''
<h3>The bus driver who listens to everybody</h3>
<p>Imagine a bus driver who drives to wherever somebody has called last. A lady at the north end rings, and he turns the bus. On the way a man in the south rings, and he turns again. All passengers were asked for their wish, and nobody arrives. The real driver has a line. He drives in one direction, stops where people stand, and turns round at the end. It feels less personal, and everybody gets home.</p>
<p>A lift is this bus on a vertical street. The calls are the ringing passengers, the floors are the stops, and the direction is the line. What the picture leaves out is that a bus drives to the end of the line even if it is empty, while a good lift turns round as soon as nobody waits in front of it.</p>
<h3>Three rules and a pencil</h3>
<p>The lift stands on floor 3. Somebody has pressed 5, then 2, then 8, then 1. If it follows the order of pressing, it goes 3 to 5, which is 2 floors, then to 2, which is 3, then to 8, which is 6, then to 1, which is 7. Together 18 floors. If it goes to the nearest first and then keeps its direction, it goes to 2 and 1, turns, and goes to 5 and 8. That is 1 + 1 + 4 + 3 = 9, half the way. Play both in the animation and look at the zigzag of the first one.</p>
{viz('sdlldlift')}
<p>With the first rule the line on the right went up and down through the whole house, and the person on floor 1 waited 18 floors. With the direction kept, the longest wait was 9. The third rule, always the nearest, seems clever and is often just as short. But it has a hidden defect. If people on the lower floors keep pressing, there is always somebody near, and the person at the top can wait for ever. The word for this is starvation. The rule with the direction cannot starve anyone. Everything that lies in front of the lift gets its turn before it turns round.</p>
<p>The same problem, with the same solution, once stood in every hard disk, whose arm had to move over the plate. That is why you find the rule in books under the names SCAN and LOOK. LOOK is the one that turns round when nobody waits ahead.</p>
<h3>The states on paper</h3>
<p>Now we use the state machine from the last chapter. The lift is idle, moving up or moving down. In each step of time it does exactly one thing: it opens the door, it moves one floor or it stands still. Which one it does follows from its state and from the calls that wait. We write that down as a table before we write any code.</p>
{cfg('what the lift does next', LIFTTABLE, None, 'text')}
<p>Read the second and third line. A lift that goes up keeps going up while there is any call above, no matter what is below. Only when nothing is above does it look down. These two lines are the whole LOOK rule. You can show this table to the interviewer and agree on it in one minute. Errors in a table are cheap.</p>
<h3>Always true, and the doors</h3>
<p>The floor lies between 0 and the top. The lift never moves while the door is open. A call that has been accepted is served at some time. The third sentence is of another kind than the first two. They say that something bad never happens. This one says that something good happens in the end. For it we need the argument with the direction, and not only a check in the code.</p>
<p>There are two doors: call a floor, and let one unit of time pass. The second one is the trick that makes the class easy to test. The lift does not sleep and does not look at a clock. Somebody outside says step. In the building it is a timer, in the test it is a loop.</p>
{four('lift', 'One lift with the LOOK rule', LIFT, {
    'python': {6: 'The state is one word. There are no fields such as is_moving or is_up that could contradict it.', 7: 'A set: pressing a button five times is one call.', 15: 'The table from above. The present direction wins while somebody waits there.', 28: 'Opening the door is a step of its own, so the lift cannot move with an open door.'},
    'java': {11: 'A TreeSet keeps the floors sorted and can answer: the next one above, the next one below.', 26: 'higher and lower return null when there is no such floor.'},
    'javascript': {6: 'The # hides the calls. Only call and step can change them.'},
    'typescript': {1: 'Three words, and the compiler knows that there are no others.', 29: 'delete returns true if the floor was in the set, so it asks and removes at once.'}})}
<h3>Following the output</h3>
<p>Floor 12 does not exist, so the call is refused. Then follow the stops, written as floor and time. At time 0 the lift is on 3 and moves down, because floor 2 is nearer than 5. At time 1 it opens on 2. At time 2 it moves to 1 and opens there at time 3. Now nothing is below, and it turns. At time 4 somebody presses 6. The lift was going to pass that floor anyway. It moves for four steps and opens on 5 at time 8, on 6 at time 10, and on 8 at time 13. It has moved 2 floors down and 7 up, 9 in all. The new call cost no extra floor, only one opening of the door.</p>
<p>Change the time of the new call from 4 to 12. Then the lift is already above 6, serves 8 first, turns and comes back. The person waits longer, and still nobody is passed over for ever, because after 8 nothing is left above.</p>
<h3>The questions that follow</h3>
<p>&ldquo;A person on floor 5 wants to go down, and your lift stops there while going up.&rdquo; True. In real buildings there is a button for up and one for down. So a call becomes a pair, floor and wish. While the lift goes up, it stops only for calls that also want up, and for those who are inside and have pressed that floor. The table gets one more column, and the class stays.</p>
<p>&ldquo;Now we have three lifts.&rdquo; Do not make the class Lift larger. Put a new one in front of it, the dispatcher. It gets the calls from the floors and gives each to one lift, for example to the one that would reach it first in its present direction. The rule for choosing is a strategy, and it needs one question that every lift can answer: how long would it take you. The single lift does not learn that it has colleagues.</p>
<p>&ldquo;What happens in a fire?&rdquo; One more state. In it all calls are ignored, the lift goes to the ground floor and opens the door. If you have yes and no fields all over the code, this wish is a nightmare. With a table it is a row.</p>
{story('One byte that counted to zero', '17 January 1987, analysed in July 1993', '<p>The Therac-25 was a machine for radiation treatment, controlled by software. Nancy Leveson and Clark Turner describe how a small variable called Class3 told the program whether the position of a heavy part still had to be checked. Zero meant that no check was needed. The program did not set the variable to a fixed value. It added one on each pass, and the variable was a single byte, so on every 256th pass it became zero although the part was not in place. On that day the operator pressed the button at such a moment, the check was skipped, and a patient received an overdose.</p>', 'https://web.mit.edu/6.033/2004/wwwdocs/papers/Therac_3.html')}
<p>A state that is hidden in a counter is hard to see and hard to check. A word such as &ldquo;not checked&rdquo; cannot overflow. Where people can be hurt, a design needs far more than good classes, and the report says that a lock made of hardware should not have been removed. But the small lesson is ours too. Name your states, and let nothing but a named step change them.</p>
<h3>What this costs</h3>
<p>The step by step lift runs even when nothing happens. A program with a hundred thousand lifts would sleep until the next event instead. For one building it is irrelevant, and the code is much easier to understand. Mention it and go on.</p>
<p>Some people think that the hard part of the lift is the class diagram with buttons, doors, displays and motors. It is not. The hard part is one method that decides what happens next. Find that method early, because half of all low level design tasks have one.</p>
''', kw=['elevator', 'lift', 'state machine', 'LOOK algorithm', 'SCAN', 'starvation', 'dispatcher', 'Therac-25'])

K.lesson('owe', 'Sharing costs among friends', f'''
<h3>The box of receipts</h3>
<p>Four friends come home from a week by the sea. On the table lies a box with receipts. Ana paid for the flat, but Dia came later and does not share it. Ben paid for a big dinner. Cem bought a present, and only two of them wanted it. Now somebody takes a sheet of paper, and after ten minutes there is a quarrel about one cent.</p>
<p>A program for this is a popular design task. It has three parts: write down an expense, show who stands where, and say who has to pay whom. The receipts are the expenses, the sheet is a balance for each person, and the last part is a small algorithm. The comparison with the box is good except in one point. In the box you can always look up what a receipt was for. If the program keeps only the balances, that knowledge is gone. We come back to that.</p>
<h3>Money is counted, not measured</h3>
<p>The first mistake happens in the first line. Somebody writes the amount as a decimal number of the ordinary kind. Computers store such numbers in base two, and 0.10 has no exact form there, just as one third has none in base ten. Add ten cents ten times, and the result is not exactly one. So we count whole cents in whole numbers. You know this from the chapter on payments.</p>
<p>The second mistake is division. 100.00 divided by three is 33.33 and a rest. Three times 33.33 are 99.99, and one cent has disappeared. The rule is: the shares must always add up to the amount. So calculate the whole part, 3333 cents, and the rest, 1 cent, and give the rest out one cent at a time. The shares are 3334, 3333 and 3333. Who gets the extra cent is not important. That nobody asks where it went is important.</p>
<h3>One number for each person</h3>
<p>Many first designs keep a table of who owes whom: Ben owes Ana, Cem owes Ana, Ana owes Cem. With four people there are twelve directed pairs, with thirty people 870. After a week everybody owes everybody.</p>
<p>But think about what Dia wants to know. She does not care to whom she owes. She wants to know how much. So one number for each person is enough, the balance: what he has paid minus what he has used. Above zero he gets money back, below zero he owes. And here is the sentence that is always true: the sum of all balances is zero. Each expense adds the amount to the payer and takes the same amount from those who share it. If the sum is ever not zero, there is a bug, and we know it at once.</p>
<h3>From balances to payments</h3>
<p>Now the payments. Take the person who owes the most and the one who gets the most. The first pays the second, as much as possible, so that at least one of the two is at zero. Repeat until all are at zero. Each payment finishes at least one person, and the last payment finishes two. So for four people there are never more than three payments, and for n people never more than n − 1.</p>
<p>Type your own numbers in the animation. The numbers are what each person has paid for all four. Start with the given ones and look at the bars.</p>
{viz('sdlldowe')}
<p>Together they spent 185.00, so everybody used 46.25. Ana has paid 100.00 and gets 53.75. Dia has paid nothing and owes 46.25. The first payment goes from Dia to Ana and finishes Dia. Now Ana is still to get 7.50 and Ben 13.75, so Ben is the one who gets the most, and Cem pays him first. Then Cem pays the last 7.50 to Ana. Three payments instead of a web of small debts.</p>
<h3>The design</h3>
<p>There is one class with a life, the group. Its door spend takes the payer, the amount and the shares. Notice that spend does not know how the shares were made. Equal shares, exact amounts or percentages are different ways to calculate a table of shares, and each is a small function. This is the strategy pattern in its lightest form. The group only checks that the shares add up to the amount.</p>
<p>A promise made of data can be simpler than one made of methods. If the task asks for a class SplitStrategy with three subclasses, you can write it. But say that a function returning the shares is enough, because the choice is over as soon as the expense is stored.</p>
{four('owe', 'A group that shares its costs', OWE, {
    'python': {3: 'divmod gives the whole part and the rest in one step.', 12: 'All checks stand before the first change. A wrong expense leaves everything as it was.', 14: 'The payer gets the full amount, and all who share it pay their part, the payer too if he took part.', 25: 'Names decide when two people have the same balance, so the result is the same on each run.'},
    'java': {4: 'A payment is a record. It has no methods and no life.', 15: 'LinkedHashMap keeps the order in which the people were added.', 27: 'A copy. Whoever gets the balances cannot change ours.'},
    'javascript': {3: 'Whole numbers up to 9,007,199,254,740,991 are exact in JavaScript. Cents stay far below.'},
    'typescript': {1: 'Shares is only a table from name to cents.'}})}
<h3>The output line by line</h3>
<p>The three expenses are the flat for 100.00, shared by three, the dinner for 60.00, shared by all, and the present for 25.00, of which Ana takes 10.00 and Dia 15.00. The fourth expense was 9.00 with shares of 4.00 and 4.00, and it is refused, because one euro is missing.</p>
<p>Check Ana by hand. She paid 10000. Her shares are 3334 for the flat, 1500 for the dinner and 1000 for the present, 5834 in all. 10000 − 5834 = 4166. Yes. Dia paid nothing and used 1500 + 1500 = 3000. The sum of all four is 4166 + 1167 − 2333 − 3000 = 0.</p>
<p>Then come the payments. Dia owes the most and gives her 3000 to Ana, who is then still to get 1166. Ben is to get 1167, one cent more, so Cem pays Ben first and then Ana. You see how one lost cent would have made this ugly. The last person would be left with a cent that nobody wants to pay.</p>
<h3>Is it the smallest number of payments?</h3>
<p>This question comes nearly always, and the honest answer is: not in every case. Suppose the balances are +5, +4, −4, −3 and −2. The method lets the 4 pay to the 5, then the 3 to the 4, then the 2 to one of the rests and the last cent to the other, four payments. But 4 and 4 cancel out each other, and 5 is 3 plus 2, so three payments would do. To find the true minimum you must search for groups of people whose balances add up to zero, and the number of possible groups doubles with each further person. For a dinner with six it can be tried. For a large group it cannot.</p>
<p>So say: the simple method never needs more than n − 1 payments, it is quick, and it is sometimes a payment or two above the best. For friends this is fine. That is an engineering answer: a bound, a price and a decision.</p>
<h3>What a real product needs in addition</h3>
<p>Our group forgets the expenses. A real one stores each of them, never changes it, and calculates the balances from the list. If somebody made a typing mistake, you add a correction, and the history stays readable. This is the ledger from the chapter on payments, only with friends instead of accounts. Then a balance is something you can calculate again at any time, and a wrong one can be explained.</p>
<p>And different currencies come. Do not add them up. Keep a balance for each person and currency, or fix the rate at the moment of the expense and store it. A rate that is looked up later changes old debts, and people do not like that at all.</p>
<p>A common belief is that this task is about the clever algorithm at the end. Usually more is lost at the beginning, by decimal numbers and by shares that do not add up. Say the sentence with the sum of zero aloud, and check it in the tests.</p>
{see('system-design', 'sd-case-money', 'Payments, wallet and stock exchange', 'Double entry, corrections instead of changes, and why money is stored in whole cents.')}
''', kw=['splitwise', 'expense sharing', 'balances', 'settle debts', 'rounding', 'cents', 'greedy', 'ledger'])

K.lesson('both', 'Two visitors at the same moment', f'''
<h3>Two gates, one last spot</h3>
<p>Our car park has a gate in the north and one in the south, each with a man and a telephone. One spot is left. A car arrives in the north. The man calls the office and asks whether there is a spot. Yes, one. While he writes the ticket, a car arrives in the south. The other man calls and gets the same answer. Both tickets are correct, both barriers open, and two drivers meet in front of one spot.</p>
<p>The office is the memory that both share, the phone call is a read, and writing the ticket takes some time. In a program the two men are threads. A thread is one line of work inside a program, and several of them can run at the same time and share the same memory. If the result depends on who happens to be quicker, we call it a race condition. The two men could shout to each other across the yard. Threads know nothing of each other unless we build it in.</p>
<h3>Look and take must stay together</h3>
<p>The dangerous place always has the same shape: look, then act on what you saw. Between the two, what you saw may become false. Our method enter does it, because it looks for a free spot and then takes it. The method pay of a lunch card does it too. Even a harmless line such as free = free − 1 is three steps for the machine: read the number, calculate, write it back.</p>
<p>So the two must not be separated. The usual tool is a lock, also called a mutex. A lock can be held by one thread at a time. Whoever wants it while another holds it, waits. If every thread takes the lock before it looks and gives it back after it has taken the spot, then nobody can come in between. In our picture there is one telephone receiver, and only the man who holds it may look and write.</p>
<p>The next program lets eight cars arrive at the last spot at the same moment, first without a lock, then with one. Printing the ticket takes 20 or 50 thousandths of a second, so that the gap is wide enough to see. The languages differ here more than elsewhere, so look at two of them.</p>
{four('race', 'Eight cars and the last spot', RACE, {
    'python': {8: 'With guarded false there is no lock at all.', 13: 'with takes the lock and gives it back at the end of the block, also after an error.', 19: 'In this pause the others are allowed to run. Without the lock they all have seen free = 1.'},
    'java': {8: 'A ReentrantLock can be held by one thread at a time.', 15: 'try and finally: the lock is given back whatever happens inside.', 33: 'The gate holds all eight until everybody is there.'},
    'javascript': {6: 'The waiting line is a chain of promises.', 12: 'My turn begins when the one before me has finished.', 19: 'At every await other work may run. This is where the race comes from.'},
    'typescript': {6: 'A promise stands for the end of the line.', 12: 'Begin when the one before is done, and put myself at the end.', 19: 'At every await other work may run.'}})}
<p>Without a lock, 8 of 8 cars got the last spot, in every language. With it, 1 of 8. This surprises many who write JavaScript, because their program has only one thread. But one thread is no protection when the look and the take stand on two sides of an await. At the await the function steps aside and others run. The rule for JavaScript is therefore: if there is no await between look and take, nobody can come in between. If there is one, you need a line, as in the program. And if several servers run the same code, no lock inside one of them helps. Then the look and the take must happen together in the database, as we did with the seats in the booking case.</p>
<h3>How large should the locked part be?</h3>
<p>With one lock for the whole lot, the eight cars stand in a line. If each needs 20 milliseconds, the last one waits 160. If printing the ticket does not need the board, print it after the lock has been given back. Then the locked part is a few microseconds long, and nobody waits noticeably. The rule is: do as little as possible while you hold a lock, and never wait for a network, a disk or a person.</p>
<p>One lock for each floor would allow more at once. It also makes everything harder, for example the question how many spots are free in all. Start with one lock. Count how often per second it is needed. A lot with 500 spots has perhaps one car each second, and a lock that is held for ten microseconds is then busy for a hundred thousandth of the time. More locks would be a solution without a problem.</p>
<h3>Two locks, and nobody moves</h3>
<p>As soon as there are two locks, a new danger appears. Imagine two boxes with money, one in the north and one in the south. Asha moves money from north to south, Ben from south to north. Each takes the box from which the money comes, and then reaches for the other. Let them take turns, a b a b.</p>
{viz('sdlldlock')}
<p>Asha held the north box and waited for the south one. Ben held the south box and waited for the north one. Neither had done anything wrong, and neither could go on. This is a deadlock. In the third example Asha was quick and finished before Ben began, and all was well. That is the evil thing about it. In the test it works, and on a busy Friday it stands still.</p>
<p>The cure is a rule for everybody: if you need several locks, take them in one fixed order, for example by name. Then the second person already waits at the first box, holding nothing. A circle cannot arise, because in a circle somebody would have to reach backwards.</p>
{real('dead', DEAD, {12: 'With the rule, both begin with the box whose name comes first.', 14: 'A short pause, so that the other one can take his first box.', 15: 'A lock with a time limit. Without it the program would stand here for ever.', 19: 'Both numbers change while both locks are held.'},
       why='It starts threads that run into each other on purpose.')}
<p>When each used his own order, at least one of them gave up after half a second. We gave the lock a time limit only so that the program can end and tell us about it. With one order for all, both moves were done, and the boxes hold 800 and 1200: 1000 − 300 + 100 and 1000 + 300 − 100. The sum is still 2000. In production a time limit is a good alarm and a bad cure, because the work was not done.</p>
<h3>How to speak about it in the round</h3>
<p>You do not need to write concurrent code from the first minute. Say early that you first build it for one visitor and then look at two. When the core works, point with the finger: here I look, and here I take, so these lines belong under one lock, and the lock belongs to the lot, because the lot owns the board. That is an answer in three parts, where, what and who, and it is what a reviewer would want to hear.</p>
<p>Do not say that you would use a concurrent map from the library and that this solves it. Such a map protects each single call. Looking and then taking are two calls, and between them the door is open. Libraries offer calls that do both in one step, such as putIfAbsent in Java, and those are a real answer.</p>
{table(['Language', 'The usual tool', 'The usual surprise'], [
    ['Python', 'threading.Lock with the word with', 'Threads can change places between any two steps, also in versions with a global lock'],
    ['Java', 'synchronized or ReentrantLock', 'A concurrent map does not protect two calls in a row'],
    ['JavaScript, TypeScript', 'No await between look and take, or a line of promises', 'One thread is not enough protection'],
    ['Go', 'sync.Mutex, or one goroutine that owns the data and gets its orders through a channel', 'A map that two goroutines write at once can end the whole program'],
    ['Rust', 'Mutex inside an Arc', 'The compiler refuses shared data without a lock, but it cannot see that look and take belong under one lock'],
    ['Several servers', 'A condition or a lock in the database', 'A lock in memory is invisible to the other server']])}
<p>To choose in words: ask how many can touch the data. One function without a pause needs nothing. Several threads in one program need a lock that belongs to the data. Several programs need the database.</p>
<p>Some people believe that such errors are too rare to care about. With our pause it happened to eight of eight. In real life the gap is a few microseconds, and it needs a busy day. Then it happens at the worst moment, leaves no error message, and nobody can repeat it. That is why we find it by looking at the shape of the code, and not by waiting for it.</p>
''', kw=['race condition', 'lock', 'mutex', 'thread safety', 'deadlock', 'lock ordering', 'async await race', 'check then act'])

K.lesson('shake', 'The new wish, the test and the good answer', f'''
<h3>The guest who changes the order</h3>
<p>A cook in a good restaurant has prepared a dish, and the waiter comes back: without nuts, please. One cook has mixed the nuts into everything and must start again. Another has put them on top at the end, and she simply leaves them out. Neither knew that this guest would come. But the second one has learned that the last layer is where wishes arrive.</p>
<p>In the interview this guest always comes. After about thirty minutes the interviewer says: and now the first ten minutes should be free. It is not a trap. He wants to see where in your design the wish lands, and whether you know it before you touch the keyboard. In one respect you are better off than the cook. You may say aloud that a wish is a bad fit for your design, and what it would cost.</p>
<h3>Three wishes for the price</h3>
<p>Our lot asks a fee object for the price. The wishes come one after the other. The first ten minutes are free. People who live in the street pay half. On Sundays nobody pays more than 4.00. The clumsy way is to open HourlyFee three times and to add three ifs and three parameters. The other way uses the decorator from the last chapter. Each wish is a small wrapper around a fee that is itself a fee.</p>
{run('fees')}
<p>Look at the columns. After 8 minutes the plain rule takes 300 cents, and all others nothing. After 60 minutes it is 300, after 61 minutes 500, since the second hour has begun. A resident pays 150 and 250. After 300 minutes, five hours, the plain price is 300 + 4 × 200 = 1100, the resident pays 550, and on a Sunday the limit cuts it to 400. The class ParkingLot has not been opened. In the interview you can say before writing: this wish touches only the fee, and I will put it around the old one.</p>
<p>And the order matters again. With AtMost inside and Resident outside, the limit would be 4.00 before the halving, and the resident would pay 2.00. Which one is right is a question for the customer. Ask it. It is a real question, and asking it shows that you have seen the difference.</p>
<h3>When the wish does not fit</h3>
<p>Now the interviewer says: customers want to reserve a spot for tomorrow. This one does not land in the fee. Until now a spot is free or used. With reservations it is free from nine to eleven and used afterwards. The question &ldquo;is it free&rdquo; becomes &ldquo;is it free from when to when&rdquo;. The invariant changes, and with it the heart of the class.</p>
<p>The weak answer is to add a field reserved and to hope. The good answer names it: this changes what free means, so it changes the board. I would replace the list of free spots by a calendar for each spot, and enter becomes a reservation that begins now and has no end yet. The doors can stay as they are. Then sketch the one method that changes most. Nobody expects you to finish it in five minutes. A person who says that a wish is large has understood his own design.</p>
<h3>Testing without a screen</h3>
<p>Leave five minutes for tests, and say which ones you would write. One normal case: a car enters and leaves, and the price is right. One refusal: the lot is full. One strange order: leaving twice, entering twice. And the borders: exactly 60 minutes, and 61.</p>
<p>Beyond this there is a stronger tool, and it uses the sentences that are always true. Let a random generator send cars in and out, thousands of times, and check the sentences after each step. You do not need to know the right answer to each step. You only need to know what may never be wrong. The next program does it with the good lot and with one in which a single check is missing. Find the missing line before you look at the output.</p>
{run('invariant')}
<p>The good lot survived 1,000 random steps. The forgetful one lost a spot after a few steps, in this run in step 11. It lets a plate enter that is already inside. The old slip is replaced by a new one, and the old spot is on no slip and on no board. Nobody gets an error. The car park simply becomes smaller by one each time a camera reads a plate twice, and after some months the owner wonders. Change the seed, and the fault comes in another step, but it comes. This is a property test. The chapter on testing distributed systems shows the same idea for whole databases.</p>
<h3>One question, three answers</h3>
<p>Listen to three people who are asked the same thing: how does your design handle two gates?</p>
<p>The first says: &ldquo;I would use a microservice for each gate and Kafka between them.&rdquo; The words are large, and the question was small. It is not said who prevents the double ticket. This is a weak answer, and it would be weak in the large round as well.</p>
<p>The second says: &ldquo;I make the method enter synchronized.&rdquo; That is correct and short. It leaves open why, and an interviewer will ask what happens with leave. If the answer is &ldquo;that one too&rdquo;, with the reason that both change the same board, it is a solid answer.</p>
<p>The third says: &ldquo;Both gates share the board, and enter looks and then takes. So enter and leave need the same lock, and it belongs to the lot. Printing the ticket stays outside of it. If the two gates run as two programs, the lock does not help. Then the board is a table, and I take the spot with a condition in the update.&rdquo; She has named the place, the owner, the size and the limit of her solution. It took twenty seconds longer.</p>
{versus('What makes the difference', ['', 'Weak', 'Solid', 'Strong'], [
    ['Classes', 'one for each noun', 'one for each job', 'and says why some nouns got none'],
    ['Rules', 'hidden in ifs', 'kept by the class that owns the data', 'spoken aloud first, then tested'],
    ['New wish', 'a new parameter and a flag', 'a new class behind an old promise', 'says before writing where it lands, or that it does not fit'],
    ['Two at once', 'a buzzword', 'a lock around the method', 'names the look and the take, and the limit of the lock'],
    ['Code', 'many empty classes', 'the core works', 'and was walked through with a strange case']],
    'The strong column has no additional knowledge about patterns. It has reasons.')}
<p>In words: the difference between solid and strong is rarely a better class. It is that the reason is said before somebody has to ask for it. This table is the opinion of this course. We know of no company that has published how it scores this round.</p>
<h3>Practising it</h3>
<p>Take a task, set a clock to 45 minutes, and write in an editor without help from a machine. Stop when it rings. Then play the interviewer and give yourself one new wish. Count the old classes that you had to open. Do the same task again after a week in another way, and compare.</p>
<p>Good tasks for this are a vending machine, whose heart is a state machine with coins, a library with loans and waiting lists, whose heart is a rule about who comes next, a game of tic tac toe for a board of any size, a cache that throws out the oldest entry, and a meeting room calendar, whose heart is the question whether two times overlap. For each one find the heart first. It is one sentence or one method. The rest is furniture.</p>
{ladder(
    '<p>Find the few things that matter, say what must always be true, and let one part of the program look after it.</p>',
    '<p>Three wishes, strict nouns, invariants, two or three doors, one promise at the point of change, then the core in code. Money in whole cents, time as a parameter, no as a return value.</p>',
    '<p>Model life cycles as tables, prove that nothing starves, keep look and take under one lock that belongs to the data, and order several locks. Test invariants with random steps.</p>',
    '<p>Recognise which wishes change the invariant and therefore the heart of the design. State bounds instead of claiming optimality, and know where the single process ends and the database must decide.</p>')}
{grow('Write the coat check from the first lesson with its three doors, and test the invariant.', 'Extend the lift by buttons for up and down, and prove with a random test that everybody is served.', 'Design the parking lot with reservations, write down the new invariant, and list which old tests must change.')}
{setup('Running the six languages', [
    ('Python', '<code>python3 park.py</code> with version 3.12 or newer.'),
    ('Java', '<code>java park.java</code> with a JDK 21 or newer. A single file needs no project.'),
    ('JavaScript and TypeScript', '<code>node park.js</code> and <code>node park.ts</code> with Node.js 22.18 or newer, which removes the types by itself.'),
    ('Go and Rust', '<code>go run park.go</code> with Go 1.25 or newer, and <code>rustc --edition 2024 park.rs</code> with Rust 1.85 or newer, which makes a program called park.'),
    ('Windows, macOS, Linux', 'The chapter on patterns lists the install commands for each system. Check with <code>python3 --version</code>, <code>java -version</code> and <code>node --version</code>.')])}
{lab('Three lifts and one dispatcher', 'Download the lift program in your language. Add a method that tells how many steps the lift would need to reach a floor in its present state. Write a class Dispatcher with three lifts that gives each call to the quickest one. Then send 200 random calls, one every third step, and compare the average waiting time with a dispatcher that simply takes turns. Do not change the class Lift beyond the one new method. Write two sentences on what surprised you.')}
{see('system-design', 'sd-testing-systems', 'Testing distributed systems', 'Property tests and simulations for whole systems, built on the same idea of sentences that are always true.')}
''', kw=['extensibility', 'property test', 'decorator fee', 'follow up questions', 'vending machine', 'interview answer levels', 'invariant test'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The round</b>: wishes, strict nouns, sentences that are always true, doors, one promise where change comes, then the core in code.',
    '<b>Parking lot</b>: a board of free spots and a table of slips. The smallest spot that fits keeps the large ones free.',
    '<b>Lift</b>: three states and a table. Keep the direction while somebody waits there, and nobody starves.',
    '<b>Shared costs</b>: whole cents, shares that add up, one balance for each person, and a sum that is always zero.',
    '<b>Two at once</b>: look and take belong under one lock that belongs to the data. Several locks are taken in one order.',
    '<b>The new wish</b>: say where it lands before you write, and say so when it changes the heart of the design.'],
    'Next: Staff level design, where the hard part is no longer the program but the people and years around it.')}
{files('Two tasks: settle the debts of a group, and find out which floors a lift visits.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What do you write down first in a low level design round?', ['All classes with their getters', 'What the users want to do, and what must always be true', 'The database tables', 'The names of the patterns'], 1, 'The sheet of paper.', 'Doors and rules decide which classes are needed. Getters and pattern names can be written without understanding the task, which makes them tempting and nearly worthless at this point.')
K.quiz('e', 'Which noun of the parking lot deserves a class with behaviour?', ['The number plate', 'The driver', 'The lot, because it keeps the rules about free and used spots', 'The colour of the car'], 2, 'Which one has a life and a rule?', 'The lot changes with every car and guards two sentences that must be true. The driver never appears in a rule. The plate is a text.')
K.quiz('e', 'Why are amounts of money stored in whole cents?', ['It uses less space', 'Ordinary decimal numbers in the computer cannot hold 0.10 exactly, and small errors add up', 'The law says so', 'Division then has no rest'], 1, 'One third in base ten.', 'Whole numbers are exact. Division still has a rest, and we must give it out cent by cent. That is a second rule and not the reason for the first.')
K.quiz('e', 'A lift goes up and somebody presses a lower floor. What does the LOOK rule do?', ['It turns round at once', 'It serves the calls above first and turns when none is left', 'It ignores the call', 'It goes to the nearest floor'], 1, 'The bus and its line.', 'The direction is kept while somebody waits ahead. Turning at once would make it possible that the people above wait for ever. The call is not ignored, it comes after the turn.')
K.quiz('m', 'A parking lot is full for the van, although a small spot is free. Earlier a bike was sent to the large spot. What helps?', ['A larger board', 'Give each vehicle the smallest free spot that fits', 'A lock', 'Check the plate twice'], 1, 'The two rules in the animation.', 'With the free spots sorted by size, the first one that fits is the smallest one. A lock protects against two cars at once and does nothing for a wasteful rule.')
K.quiz('m', '100.00 is shared by three people. Which shares are right?', ['33.33, 33.33, 33.33', '33.34, 33.33, 33.33', '33.34, 33.34, 33.34', '33.333 each'], 1, 'The shares must add up.', '33.34 + 33.33 + 33.33 = 100.00. The first option loses a cent, the third one invents two, and the last one is no amount that anybody can pay.')
K.quiz('m', 'Why do enter and leave receive the time as a parameter?', ['To save memory', 'So that a test can park a car for 25 hours without waiting', 'Because clocks are slow', 'Because the interface requires two parameters'], 1, 'The time comes from outside.', 'A class that looks at the clock itself can only be tested in real time or with tricks. The clock is quick enough, so speed is not the reason.')
K.quiz('m', 'In JavaScript there is one thread. Can two requests still take the same last spot?', ['No, never', 'Yes, if there is an await between looking and taking', 'Only in old browsers', 'Only with more than 1,000 requests'], 1, 'What happens at an await?', 'At the await the function steps aside, and others look while the spot still counts as free. In our program all eight got it. Without an await between the two lines it cannot happen within one program.')
K.quiz('h', 'Two threads need the locks of accounts A and B, in opposite order. How do you prevent the deadlock?', ['Use faster locks', 'Always take the locks in one fixed order, for example by account number', 'Use a third lock for the third account', 'Do nothing, since it is rare'], 1, 'In a circle somebody reaches backwards.', 'With one order the second thread waits at the first lock and holds nothing. A faster lock makes the gap smaller and does not close it. Rare is exactly what makes a deadlock expensive.')
K.quiz('h', 'You use a map that is safe for threads. The code asks whether a plate is in the map and then puts it in. Is this safe?', ['Yes, since the map is safe', 'No, another thread can put the same plate in between the two calls', 'Yes, if the map is small', 'No, maps are never safe'], 1, 'Each call is safe. And between them?', 'The map protects single calls. Look and take are two calls. A call such as putIfAbsent does both in one step, or a lock goes around both.')
K.quiz('h', 'The interviewer wants reservations for tomorrow. What is the best first sentence?', ['I add a field reserved to the spot', 'This changes what free means, so it changes the board and the rule that I guard. Let me show which method changes most', 'That is out of scope', 'I need a new microservice'], 1, 'Where does the wish land?', 'Free is now a question about a span of time, so the invariant changes. A yes or no field cannot say when. Refusing the wish or making the system larger avoids the question.')
K.quiz('x', 'Your settle method needs four payments, and somebody finds a solution with three. What do you answer?', ['My method is wrong and must be replaced', 'It never needs more than n − 1 payments and is quick. The true minimum means searching for groups that add up to zero, which doubles with each person. For a few friends I could try it', 'Three is impossible', 'I sort the balances differently'], 1, 'A bound, a price and a decision.', 'The simple method gives a promise about the worst case and not the best result. Sorting in another way changes which cases are bad, but does not remove them. Whether the search is worth it depends on the size of the group.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The first hour costs 3.00 and each further hour that has begun costs 2.00. What does a stay of 3 hours and 1 minute cost?', '9.00', 'How many hours have begun?', ['3 hours and 1 minute means that the 4th hour has begun.', 'One first hour and three further ones.', eq('3.00 + 3 × 2.00 = 9.00')], check=9)
K.calc('e', 'A lift stands on floor 4. The calls are 7, 1 and 5, served in this order. How many floors does it travel?', '13', 'Add the distances one by one.', ['4 to 7 is 3 floors, 7 to 1 is 6.', '1 to 5 is 4.', eq('3 + 6 + 4 = 13')], check=13)
K.calc('m', 'The same lift and calls, but with the LOOK rule. It goes to the nearest call first and then keeps its direction. How many floors?', '9', 'The nearest is 5, so it goes up.', ['4 to 5 is 1, 5 to 7 is 2.', 'Nothing is above, so it turns: 7 to 1 is 6.', eq('1 + 2 + 6 = 9')], check=9)
K.calc('m', 'Ana paid 90.00 for three people and Ben paid 30.00 for the same three. Cem paid nothing. All is shared equally. How much does Cem pay to Ana with the simple method?', '40', 'First the balances.', ['Together 120.00, so each uses 40.00.', 'Ana gets 50.00, Ben owes 10.00, Cem owes 40.00.', eq('Cem owes the most and pays Ana 40.00, then Ben pays 10.00')], check=40)
K.calc('m', 'A group of 30 friends settles with the simple method. How many payments are there at most?', '29', 'Each payment brings at least one person to zero.', ['Every payment finishes one person.', 'The last payment finishes two, because the sum is zero.', eq('30 − 1 = 29')], check=29)
K.calc('h', 'A lock is held for 20 ms because the ticket is printed inside. 12 cars arrive at once. After how many ms does the last one have its ticket?', '240', 'They stand in a line.', ['One car after the other, 20 ms each.', 'The 12th waits for 11 others and then for its own.', eq('12 × 20 = 240 ms. Print outside of the lock, and the line nearly disappears')], check=240)
K.calc('h', 'A counter shows 2 free spots. 5 threads look at it in the same instant without a lock, and after a pause each subtracts one. What does the counter show at the end, if every subtraction itself is correct?', '-3', 'All five have seen that something is free.', ['Each of the 5 threads sees 2 free spots and says yes.', 'Each subtracts one.', eq('2 − 5 = −3. A counter below zero is a sure sign of look and take without a lock')], check=-3)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('settle', 'm', 'Settle the debts of a group',
         '<p>Write <code>settle(expenses)</code>. Each expense is a triple: who paid, how many cents, and the list of people who share it equally. The first people in the list take the cents that are left over, one each. Return the payments as a list of lists <code>[from, to, cents]</code>. In each round the person who owes the most pays the person who gets the most, as much as possible. If two people are equal, take the one whose name comes first in the alphabet.</p>',
         '''
def settle(expenses):
    # your code here
    return []
''', [('settle([("Ana", 9000, ["Ana", "Ben", "Cem"])])', [['Ben', 'Ana', 3000], ['Cem', 'Ana', 3000]]),
      ('settle([("Ana", 1000, ["Ana", "Ben", "Cem"]), ("Ben", 100, ["Cem"])])', [['Cem', 'Ana', 433], ['Ben', 'Ana', 233]]),
      ('settle([("Ana", 500, ["Ben"]), ("Ben", 500, ["Ana"])])', []),
      ('settle([("Ana", 500, ["Ben"]), ("Ben", 500, ["Cem"])])', [['Cem', 'Ana', 500]])],
         '''
def settle(expenses):
    balance = {}
    for payer, cents, people in expenses:
        balance[payer] = balance.get(payer, 0) + cents
        share, rest = divmod(cents, len(people))
        for i, person in enumerate(people):
            balance[person] = balance.get(person, 0) - share - (1 if i < rest else 0)
    plan = []
    while balance:
        poor = min(balance, key=lambda p: (balance[p], p))
        rich = min(balance, key=lambda p: (-balance[p], p))
        cents = min(-balance[poor], balance[rich])
        if cents <= 0:
            break
        balance[poor] += cents
        balance[rich] -= cents
        plan.append([poor, rich, cents])
    return plan
''', 'Work out one number for each person first. The payments come afterwards.', '<p>In the last test Ben owes Ana and Cem owes Ben. In the balances Ben is at zero and disappears, so Cem pays Ana directly. With a table of single debts you would have had to discover this chain. In the second test the shares are 334, 333 and 333, and Cem owes 100 more for what Ben bought him.</p>')
K.assign('liftway', 'm', 'Which floors does the lift visit?',
         '<p>Write <code>visits(floor, calls)</code>. The lift stands on floor. calls is a list of floors that are all waiting already. A call for the floor on which the lift stands is served first. Then the lift goes in the direction of the nearest call, and if two are equally near, down. It keeps its direction while calls are ahead, and turns when none is left. Return a pair: the list of floors in the order in which they are served, each once, and the number of floors travelled.</p>',
         '''
def visits(floor, calls):
    # your code here
    return [], 0
''', [('visits(3, [5, 2, 8, 1])', [[2, 1, 5, 8], 9]), ('visits(4, [7, 1, 5])', [[5, 7, 1], 9]), ('visits(5, [6, 4, 5, 6])', [[5, 4, 6], 3]), ('visits(2, [])', [[], 0])],
         '''
def visits(floor, calls):
    waiting = set(calls)
    order, way = [], 0
    if floor in waiting:
        waiting.remove(floor)
        order.append(floor)
    if not waiting:
        return order, 0
    below = sorted((f for f in waiting if f < floor), reverse=True)
    above = sorted(f for f in waiting if f > floor)
    down_first = bool(below) and (not above or floor - below[0] <= above[0] - floor)
    at = floor
    for f in (below + above if down_first else above + below):
        way += abs(f - at)
        at = f
        order.append(f)
    return order, way
''', 'With all calls known, the lift turns at most once. So there is a part above and a part below.', '<p>Because no new calls arrive, the whole trip is one part in the first direction and one part in the other. The lower part is visited from high to low and the upper one from low to high. The class in the lesson must work step by step, since there somebody may press a button on the way.</p>')

K.must('Always true', 'Write the sentences that hold after every action. One class owns the data and keeps them.')
K.must('Strict nouns', 'A noun gets a class only if something about it changes and a rule says how.')
K.must('Parameters', 'Time, chance and price come from outside, so that tests and wishes find a place to land.')
K.must('State table', 'One word for the state and a table for the next step. Keep the direction, and nobody starves.')
K.must('Look and take', 'Both under one lock that belongs to the data. Several locks always in the same order.')
K.must('Honest bounds', 'Say what your method guarantees, what it costs and where it stops, instead of calling it optimal.')

T = K.topic(
    slug='sd-lld', topic='sd-lld', step=(3, 'The other rounds and the levels', 'sd-i3', 'Low level design, staff level work and full mock interviews.', 'Advanced to staff'),
    title='The low level design round', short='Low level design', badge='8.14', minutes=170,
    lead='One program instead of a thousand servers. You learn a fixed order of steps for the object oriented design interview and use it on a parking lot, a lift and an app that shares costs among friends. All three run in Python, Java, JavaScript, TypeScript, Go and Rust. Then eight cars drive to the last spot at the same moment, two polite people block each other, and an interviewer changes his mind.',
    desc='low level design interview, LLD, object oriented design interview, machine coding round, design parking lot, design elevator, design lift, design Splitwise, expense sharing, state machine, LOOK algorithm, thread safety, race condition, mutex, deadlock, lock ordering, invariant, property test, extensibility, Java, Python, JavaScript, TypeScript',
    summary='A method for the low level design round, with a parking lot, a lift and shared costs in six languages, thread safety and strong answers to new wishes.',
    keywords=['low level design', 'parking lot', 'elevator', 'splitwise', 'state machine', 'thread safety', 'deadlock', 'object oriented design'],
    recap='<p>Say what is always true, let one class guard it, put a promise where change arrives, and keep looking and taking together.</p>',
    added='2026-12-25')
