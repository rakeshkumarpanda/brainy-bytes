//== starter
static List<Integer> shrink(List<Integer> numbers, Predicate<List<Integer>> fails) {
    // fails.test(list) asks whether the program under test is wrong for this list.
    // Careful: remove(i) takes a place away, and the list of the caller cannot be changed.
    return numbers;
}
//== solution
static List<Integer> shrink(List<Integer> numbers, Predicate<List<Integer>> fails) {
    List<Integer> now = numbers;
    int i = 0;
    while (i < now.size()) {
        List<Integer> shorter = new ArrayList<>(now);
        shorter.remove(i);
        if (fails.test(shorter)) now = shorter;
        else i++;
    }
    return now;
}
//== tests
shrink(List.of(17, 4, 23, 9, 4, 12), l -> l.size() != new HashSet<>(l).size())
shrink(List.of(1, 30, 2, 40), l -> l.stream().anyMatch(x -> x > 20))
shrink(List.of(5, 6), l -> l.stream().mapToInt(x -> x).sum() == 11)
shrink(List.of(1, 2, 3), l -> true)
