// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "top" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node top.js (Node.js 22 or newer).

// Three servers counted songs. Each one sends only its own best three. Who is number one of all?
const servers = [{ ant: 90, bee: 85, cat: 80, owl: 79 },
  { dog: 95, elk: 88, fox: 84, owl: 78 },
  { gnu: 92, hen: 86, jay: 81, owl: 77 }];

const top3 = (counts) => Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 3);

function merge(lists) {
  const total = {};
  for (const [song, n] of lists.flat()) total[song] = (total[song] ?? 0) + n;
  return top3(total);
}

console.log("each sends its best 3:", merge(servers.map(top3)));
console.log("each sends everything:", merge(servers.map((counts) => Object.entries(counts))));

const homes = [{}, {}, {}];            // now each song belongs to one server, chosen by its name
for (const [song, n] of servers.flatMap((counts) => Object.entries(counts))) {
  const sum = [...song].reduce((sum, letter) => sum + letter.charCodeAt(0), 0);
  const home = homes[sum % 3];
  home[song] = (home[song] ?? 0) + n;
}
console.log("divided by song first:", merge(homes.map(top3)));
