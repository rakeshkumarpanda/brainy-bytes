// 8.9 Design a web crawler and a job scheduler
// Program "clean" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node clean.ts (Node.js 22.18 or newer).

// Six spellings, and how many pages are really behind them.
const NOISE = ["utm_source", "utm_medium", "sessionid", "ref"];        // parts that never change the page

function clean(link: string, page = "https://shop.example/tea/"): string {
  const url = new URL(link, page);                          // a relative link becomes a full address
  for (const name of NOISE) url.searchParams.delete(name);
  url.searchParams.sort();
  url.hash = "";                                            // the part after # is dropped
  return url.href;
}

const links = ["green?size=2&colour=red", "https://SHOP.example/tea/green?colour=red&size=2",
  "https://shop.example:443/tea/green?size=2&colour=red&utm_source=mail", "green?size=2&colour=red#price",
  "../coffee", "http://shop.example/coffee"];
const seen = new Set<string>();
for (const link of links) {
  const address = clean(link);
  console.log(seen.has(address) ? "seen" : "new ", address);
  seen.add(address);
}
console.log(links.length, "links,", seen.size, "addresses");
