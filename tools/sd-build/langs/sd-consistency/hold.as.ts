//== starter
type Seen = Record<string, number>;
type Message = [writer: string, number: number, seen: Seen];

function deliver(messages: Message[]): [writer: string, number: number][] {
  // your code here
  return messages.map(([writer, number]) => [writer, number]);
}
//== solution
type Seen = Record<string, number>;
type Message = [writer: string, number: number, seen: Seen];

function deliver(messages: Message[]): [writer: string, number: number][] {
  const shown = new Map<string, number>();                    // writer -> the last number that was shown
  const out: [string, number][] = [];
  const waiting: Message[] = [];
  const count = (writer: string): number => shown.get(writer) ?? 0;
  const free = ([writer, number, seen]: Message): boolean =>
    number === count(writer) + 1 && Object.entries(seen).every(([w, n]) => count(w) >= n);

  for (const message of messages) {
    waiting.push(message);
    let at = waiting.findIndex(free);
    while (at >= 0) {
      const [writer, number] = waiting.splice(at, 1)[0];
      shown.set(writer, number);
      out.push([writer, number]);
      at = waiting.findIndex(free);                           // one message can set free several others
    }
  }
  return out;
}
//== tests
deliver([["asha", 1, {}], ["bilal", 1, { asha: 2 }], ["asha", 2, {}]])
deliver([["asha", 2, {}], ["chen", 1, {}], ["asha", 1, {}]])
deliver([["asha", 1, {}], ["asha", 1, {}], ["asha", 2, {}]])
deliver([["c", 1, { b: 1 }], ["b", 1, { a: 1 }], ["a", 1, {}]])
deliver([["a", 2, {}], ["b", 1, { a: 2 }]])
