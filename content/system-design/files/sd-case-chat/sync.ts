// 8.3 Chat and presence
// Program "sync" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node sync.ts (Node.js 22.18 or newer).

// A phone comes back after three weeks. What does it load?
type Chat = { name: string; server: number; phone: number };      // the last number on the server and on the phone

const PAGE = 30;
const chats: Chat[] = [];
for (let n = 1; n <= 40; n++) {
  const last = 120 + 35 * n;
  const missed = n <= 20 ? 0 : n <= 30 ? 3 : 400;
  chats.push({ name: `chat${n}`, server: last, phone: last - missed });
}

const changed = chats.filter((c) => c.server > c.phone);
const everything = changed.reduce((sum, c) => sum + c.server - c.phone, 0);
const first = changed.reduce((sum, c) => sum + Math.min(PAGE, c.server - c.phone), 0);
console.log(`${chats.length} chats, ${changed.length} of them have news`);
console.log(`everything that was missed: ${everything.toLocaleString("en-US")} messages`);
console.log(`last page of each changed chat: ${first} messages`);
const { name, server, phone } = chats[39];
console.log(`${name}: phone has up to ${phone}, server has up to ${server}`);
console.log(`  load ${server - PAGE + 1} to ${server} now, and remember the hole ${phone + 1} to ${server - PAGE}`);
