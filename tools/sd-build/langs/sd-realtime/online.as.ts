//== starter
type Sign = [second: number, person: string, device: string];

function online(signs: Sign[], now: number, patience: number): [string, number][] {
  // your code here
  return [["?", 0]];
}
//== solution
type Sign = [second: number, person: string, device: string];

function online(signs: Sign[], now: number, patience: number): [string, number][] {
  const last = new Map<string, Map<string, number>>();         // person -> device -> last sign
  for (const [second, person, device] of signs) {
    if (second > now) continue;
    const devices = last.get(person) ?? new Map<string, number>();
    devices.set(device, Math.max(second, devices.get(device) ?? second));
    last.set(person, devices);
  }
  const result: [string, number][] = [];
  for (const person of [...last.keys()].sort()) {
    const there = [...last.get(person)!.values()].filter((second) => now - second < patience).length;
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
