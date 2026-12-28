//== starter
static Map<String, List<Integer>> rebalance(Map<String, List<Integer>> old, List<String> members, int partitions) {
    // your code here
    Map<String, List<Integer>> plan = new TreeMap<>();
    for (String m : members) plan.put(m, new ArrayList<>());
    return plan;
}

/** Writes {a=[0, 1]} as {a: [0, 1]}. */
static String show(Map<String, List<Integer>> plan) {
    return plan.toString().replace("=", ": ");
}
//== solution
static Map<String, List<Integer>> rebalance(Map<String, List<Integer>> old, List<String> members, int partitions) {
    int base = partitions / members.size(), extra = partitions % members.size();
    List<Integer> free = new ArrayList<>();
    for (int p = 0; p < partitions; p++) free.add(p);
    Map<String, List<Integer>> plan = new TreeMap<>();
    for (int i = 0; i < members.size(); i++) {               // first everybody keeps what fits
        List<Integer> mine = new ArrayList<>(old.getOrDefault(members.get(i), List.of()));
        Collections.sort(mine);
        int count = base + (i < extra ? 1 : 0);
        while (mine.size() > count) mine.remove(mine.size() - 1);
        free.removeAll(mine);
        plan.put(members.get(i), mine);
    }
    for (int i = 0; i < members.size(); i++) {               // and then the free ones are dealt out
        List<Integer> mine = plan.get(members.get(i));
        int count = base + (i < extra ? 1 : 0);
        while (mine.size() < count) mine.add(free.remove(0));
        Collections.sort(mine);
    }
    return plan;
}

/** Writes {a=[0, 1]} as {a: [0, 1]}. */
static String show(Map<String, List<Integer>> plan) {
    return plan.toString().replace("=", ": ");
}
//== tests
show(rebalance(Map.of(), List.of("a"), 4))
show(rebalance(Map.of("a", List.of(0, 1, 2, 3)), List.of("a", "b"), 4))
show(rebalance(Map.of("a", List.of(0, 1), "b", List.of(2, 3)), List.of("b"), 4))
show(rebalance(Map.of("a", List.of(0, 1), "b", List.of(2, 3)), List.of("a", "b", "c"), 4))
show(rebalance(Map.of("a", List.of(0), "b", List.of(1)), List.of("a", "b", "c"), 2))
show(rebalance(Map.of("a", List.of(0, 3), "b", List.of(1, 4), "c", List.of(2, 5)), List.of("a", "c"), 6))
