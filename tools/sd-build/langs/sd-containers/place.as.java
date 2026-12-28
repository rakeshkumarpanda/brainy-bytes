//== starter
/** Use null for a pod without a place. */
static List<Integer> place(List<Integer> nodes, List<Integer> pods) {
    // your code here
    return List.of();
}
//== solution
/** Use null for a pod without a place. */
static List<Integer> place(List<Integer> nodes, List<Integer> pods) {
    var free = new ArrayList<>(nodes);
    var result = new ArrayList<Integer>();
    for (int need : pods) {
        int best = free.isEmpty() ? -1 : free.indexOf(Collections.max(free));     // the first of equal machines
        if (best == -1 || free.get(best) < need) {
            result.add(null);
        } else {
            free.set(best, free.get(best) - need);
            result.add(best);
        }
    }
    return result;
}
//== tests
place(List.of(4000, 4000), List.of(1000, 1000, 3000, 3000))
place(List.of(4000, 4000, 4000), List.of(1000, 1500, 1000, 1000, 1500, 1000, 3000))
place(List.of(), List.of(100))
place(List.of(500), List.of(500, 1))
