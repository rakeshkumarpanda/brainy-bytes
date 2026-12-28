//== starter
type Hit = [page: number, score: number];

function search(pages: string[], question: string, k1 = 1.2, b = 0.75): Hit[] {
  // your code here. Math.round(score * 1000) / 1000 leaves 3 digits
  return [[-1, 0]];
}
//== solution
type Hit = [page: number, score: number];

function search(pages: string[], question: string, k1 = 1.2, b = 0.75): Hit[] {
  const texts = pages.map((page) => page.split(" "));
  const average = texts.reduce((sum, t) => sum + t.length, 0) / texts.length;
  const scores = texts.map(() => 0);
  for (const word of new Set(question.split(" "))) {    // a Set, so every word counts once
    const n = texts.filter((t) => t.includes(word)).length;
    const idf = Math.log(1 + (texts.length - n + 0.5) / (n + 0.5));
    texts.forEach((t, i) => {
      const f = t.filter((w) => w === word).length;
      if (f > 0) scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * t.length / average));
    });
  }
  return scores
    .map((score, i): Hit => [i, Math.round(score * 1000) / 1000])
    .filter(([, score]) => score > 0)
    .sort((x, y) => y[1] - x[1] || x[0] - y[0]);
}
//== tests
search(["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot")
search(["a b", "a b"], "b b")
search(["a a a", "a b c"], "a", 0, 0.75)
search(["x y"], "z")
search([], "red")
