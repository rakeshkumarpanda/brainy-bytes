//== starter
type Click = [id: string, happened: number, arrived: number];
type Counts = Record<number, number>;                // minute -> clicks

function sums(clicks: Click[], wait: number): [live: Counts, late: Counts] {
  // your code here
  return [{ 99: 0 }, {}];
}
//== solution
type Click = [id: string, happened: number, arrived: number];
type Counts = Record<number, number>;                // minute -> clicks

function sums(clicks: Click[], wait: number): [live: Counts, late: Counts] {
  const live: Counts = {}, late: Counts = {}, seen = new Set<string>();
  for (const [id, happened, arrived] of clicks) {
    if (seen.has(id)) continue;
    seen.add(id);
    const minute = Math.floor(happened / 60);
    const box = arrived <= (minute + 1) * 60 + wait ? live : late;
    box[minute] = (box[minute] ?? 0) + 1;
  }
  return [live, late];
}
//== tests
sums([["a", 5, 7], ["b", 50, 66], ["b", 50, 68], ["c", 62, 63], ["d", 58, 95]], 10)
sums([["a", 59, 70], ["b", 59, 71]], 10)
sums([["a", 1, 200], ["a", 1, 201]], 0)
sums([], 10)
