//== starter
static List<Object> visits(int floor, List<Integer> calls) {
    // your code here. Return List.of(order, way)
    return List.of(List.of(), -1);
}
//== solution
static List<Object> visits(int floor, List<Integer> calls) {
    TreeSet<Integer> below = new TreeSet<>(), above = new TreeSet<>();
    List<Integer> order = new ArrayList<>();
    for (int f : calls) {
        if (f < floor) below.add(f);
        else if (f > floor) above.add(f);
    }
    if (calls.contains(floor)) order.add(floor);
    List<Integer> down = new ArrayList<>(below.descendingSet()), up = new ArrayList<>(above);
    boolean downFirst = !down.isEmpty() && (up.isEmpty() || floor - down.get(0) <= up.get(0) - floor);
    order.addAll(downFirst ? down : up);
    order.addAll(downFirst ? up : down);
    int way = 0, at = floor;
    for (int f : order) {
        way += Math.abs(f - at);
        at = f;
    }
    return List.of(order, way);
}
//== tests
visits(3, List.of(5, 2, 8, 1))
visits(4, List.of(7, 1, 5))
visits(5, List.of(6, 4, 5, 6))
visits(2, List.of())
