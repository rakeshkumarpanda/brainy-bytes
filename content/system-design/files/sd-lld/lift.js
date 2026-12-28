// Program "lift" in JavaScript, from the Brainy Bytes System Design subject.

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
