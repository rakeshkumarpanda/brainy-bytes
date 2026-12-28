//== starter
function place(nodes: number[], pods: number[]): (number | null)[] {
  // your code here. null stands for a pod without a place
  return [];
}
//== solution
function place(nodes: number[], pods: number[]): (number | null)[] {
  const free = [...nodes];
  return pods.map(need => {
    const best = free.indexOf(Math.max(...free));      // the first of equal machines, or -1 if there is none
    if (best === -1 || free[best] < need) return null;
    free[best] -= need;
    return best;
  });
}
//== tests
place([4000, 4000], [1000, 1000, 3000, 3000])
place([4000, 4000, 4000], [1000, 1500, 1000, 1000, 1500, 1000, 3000])
place([], [100])
place([500], [500, 1])
