//== starter
function suspectAfter(gaps: number[], k: number, floor: number): number {
  // your code here
  return 0;
}

function alarms(arrivals: number[], k: number, floor: number, window: number): number[] {
  // your code here
  return [];
}
//== solution
function average(values: number[]): number {
  return values.reduce((a, b) => a + b, 0) / values.length;
}

function suspectAfter(gaps: number[], k: number, floor: number): number {
  const mean = average(gaps);
  const spread = Math.sqrt(average(gaps.map(g => (g - mean) ** 2)));
  return Math.round(mean + k * Math.max(spread, floor));
}

function alarms(arrivals: number[], k: number, floor: number, window: number): number[] {
  const gaps: number[] = [], found: number[] = [];
  for (let i = 1; i < arrivals.length; i++) {
    const gap = arrivals[i] - arrivals[i - 1];
    if (gaps.length >= 3 && gap > suspectAfter(gaps.slice(-window), k, floor)) found.push(arrivals[i]);
    gaps.push(gap);
  }
  return found;
}
//== tests
suspectAfter([1000, 1000, 1000], 4, 50)
suspectAfter([900, 1100, 900, 1100], 3, 50)
suspectAfter([500], 2, 0)
alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10)
alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3)
alarms([0, 100, 500], 1, 1, 5)
