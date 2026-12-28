//== starter
static List<List<Integer>> plan(int size, int wanted, List<Integer> done) {
    // your code here. One missing part is List.of(number, start, length)
    return List.of(List.of(0, 0, 0));
}
//== solution
static List<List<Integer>> plan(int size, int wanted, List<Integer> done) {
    int smallest = (size + 9_999) / 10_000;                 // rounded up
    int part = Math.max(Math.max(wanted, 5), smallest);
    Set<Integer> have = new HashSet<>(done);
    List<List<Integer>> missing = new ArrayList<>();
    int number = 1;
    for (int start = 0; start < size; start += part) {
        if (!have.contains(number)) missing.add(List.of(number, start, Math.min(part, size - start)));
        number++;
    }
    return missing;
}
//== tests
plan(22, 10, List.of())
plan(22, 10, List.of(1, 3))
plan(12, 1, List.of())
plan(200000, 5, IntStream.rangeClosed(2, 10000).boxed().toList())
plan(10, 5, List.of(1, 2))
