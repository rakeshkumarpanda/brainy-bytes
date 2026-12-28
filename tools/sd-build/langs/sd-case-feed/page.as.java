//== starter
// before and bookmark are null where the task says None
record Page(List<Integer> posts, Integer bookmark) {
    @Override public String toString() { return "(" + posts + ", " + bookmark + ")"; }
}

static Page page(List<List<Integer>> lists, int size, Integer before) {
    // your code here
    return new Page(List.of(), null);
}
//== solution
// before and bookmark are null where the task says None
record Page(List<Integer> posts, Integer bookmark) {
    @Override public String toString() { return "(" + posts + ", " + bookmark + ")"; }
}

static Page page(List<List<Integer>> lists, int size, Integer before) {
    PriorityQueue<Integer> queue = new PriorityQueue<>(Comparator.reverseOrder());      // the largest number first
    for (List<Integer> list : lists) queue.addAll(list);
    List<Integer> out = new ArrayList<>();
    Integer last = null;
    while (!queue.isEmpty()) {
        int n = queue.poll();
        if (before != null && n >= before) continue;
        if (last != null && n == last) continue;
        if (out.size() == size) return new Page(out, last);
        out.add(n);
        last = n;
    }
    return new Page(out, null);
}
//== tests
page(List.of(List.of(98, 91, 80), List.of(95, 90), List.of(99, 70)), 4, null)
page(List.of(List.of(98, 91, 80), List.of(95, 90), List.of(99, 70)), 4, 91)
page(List.of(List.of(5, 4, 3), List.of(5, 4)), 2, null)
page(List.of(List.of(5, 4), List.of(5, 4)), 2, null)
page(List.of(), 3, null)
