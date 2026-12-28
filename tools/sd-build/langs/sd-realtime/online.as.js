//== starter

function online(signs, now, patience) {
  // your code here
  return [["?", 0]];
}
//== solution

function online(signs, now, patience) {
  const last = new Map();         // person -> device -> last sign
  for (const [second, person, device] of signs) {
    if (second > now) continue;
    const devices = last.get(person) ?? new Map();
    devices.set(device, Math.max(second, devices.get(device) ?? second));
    last.set(person, devices);
  }
  const result = [];
  for (const person of [...last.keys()].sort()) {
    const there = [...last.get(person).values()].filter((second) => now - second < patience).length;
    if (there > 0) result.push([person, there]);
  }
  return result;
}
//== tests
online([[0, "asha", "phone"], [5, "asha", "laptop"], [5, "ben", "phone"]], 10, 25)
online([[0, "asha", "phone"], [20, "asha", "laptop"], [5, "ben", "phone"]], 30, 25)
online([[20, "ben", "phone"], [0, "ben", "phone"]], 30, 25)
online([[50, "ben", "phone"]], 30, 25)
online([], 30, 25)
