//@note TypeScript has no heap like heapq in Python. For four sites a short array does the same: sort it before each look, and the site that may be asked first stands at the front. With thousands of sites take a package with a heap.
// Twelve pages on four sites. One fetch takes 1 second, and a site may be asked again only after 10 seconds.
const pages: Record<string, number> = { big: 6, news: 3, blog: 2, shop: 1 };
const FETCH = 1, GAP = 10;

// One line for all: take the next address, and wait if its site needs a rest.
let now = 0;
const rested: Record<string, number> = {};
for (const [site, count] of Object.entries(pages)) {
  for (let i = 0; i < count; i++) {
    now = Math.max(now, rested[site] ?? 0);
    rested[site] = now + GAP;
    now += FETCH;
  }
}
console.log("one line for all:     ", now, "seconds");

// One line for each site, and a sorted array that knows which site may be asked first.
type Turn = { ready: number; site: string };
const left = { ...pages };
const turns: Turn[] = Object.keys(pages).map((site) => ({ ready: 0, site }));
const order: string[] = [];
now = 0;
while (turns.length > 0) {
  turns.sort((a, b) => a.ready - b.ready || (a.site < b.site ? -1 : 1));
  const { ready, site } = turns.shift()!;
  now = Math.max(now, ready);
  order.push(site);
  left[site]--;
  if (left[site] > 0) turns.push({ ready: now + GAP, site });
  now += FETCH;
}
console.log("one line for each site:", now, "seconds");
console.log("order:", order.join(" "));
