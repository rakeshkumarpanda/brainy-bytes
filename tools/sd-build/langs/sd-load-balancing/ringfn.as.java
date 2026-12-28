//== starter
record Point(int at, String server) {}

static String owner(List<Point> ring, int position) {
    // your code here
    return "?";
}
//== solution
record Point(int at, String server) {}

static String owner(List<Point> ring, int position) {
    if (ring.isEmpty()) return null;
    TreeMap<Integer, String> sorted = new TreeMap<>();              // a map that keeps its keys in order
    for (Point p : ring) sorted.put(p.at(), p.server());
    Integer next = sorted.ceilingKey(position);                     // the first point that is equal or larger
    return sorted.get(next != null ? next : sorted.firstKey());     // none: over the top of the ring
}
//== tests
owner(List.of(new Point(50, "A"), new Point(150, "B"), new Point(300, "C")), 60)
owner(List.of(new Point(300, "C"), new Point(50, "A"), new Point(150, "B")), 150)
owner(List.of(new Point(50, "A"), new Point(150, "B"), new Point(300, "C")), 310)
owner(List.of(), 5)
