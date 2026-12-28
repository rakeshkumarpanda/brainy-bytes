// 8.2 News feed and notifications
// Program "rank" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node rank.ts (Node.js 22.18 or newer).

// From candidates to a page: a score for each post, and never two posts of one author in a row.
type Post = { author: string; hours: number; closeness: number; likes: number };

const candidates: Post[] = [                              // closeness goes from 0 to 1
  { author: "asha", hours: 1, closeness: 0.9, likes: 12 },
  { author: "asha", hours: 2, closeness: 0.9, likes: 40 },
  { author: "asha", hours: 3, closeness: 0.9, likes: 5 },
  { author: "star", hours: 1, closeness: 0.2, likes: 9000 },
  { author: "star", hours: 6, closeness: 0.2, likes: 20000 },
  { author: "carl", hours: 20, closeness: 0.8, likes: 3 },
  { author: "dev", hours: 4, closeness: 0.5, likes: 30 },
];

function score(post: Post): number {
  const interest = post.closeness + 0.1 * String(post.likes).length;     // digits: 10 times the likes count only a little more
  return interest / (post.hours + 2) ** 0.8;                             // an old post sinks
}

const ranked = candidates.toSorted((a, b) => score(b) - score(a));
for (const p of ranked) {
  const age = String(p.hours).padStart(2);
  console.log(`${score(p).toFixed(3)}  ${p.author.padEnd(4)} ${age} h old, ${p.likes.toLocaleString("en-US")} likes`);
}

const page: Post[] = [];
const rest = [...ranked];
while (rest.length > 0) {
  const other = rest.findIndex((p) => p.author !== page.at(-1)?.author);     // -1 if only one author is left
  page.push(...rest.splice(Math.max(other, 0), 1));                          // takes one post out of rest
}
console.log("by score:    ", ranked.map((p) => p.author).join(" "));
console.log("on the page: ", page.map((p) => p.author).join(" "));
