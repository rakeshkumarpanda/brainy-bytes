//== starter
record Point(int place, String machine) {}

static int place(String text) {             // the check number CRC-32, then the remainder by 1000
    int crc = ~0;
    for (char letter : text.toCharArray()) {
        crc ^= letter;
        for (int bit = 0; bit < 8; bit++) crc = (crc & 1) == 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
    }
    return (int) ((~crc & 0xffffffffL) % 1000);
}

static List<Point> build(Map<String, Integer> weights) {
    // your code here
    return List.of();
}

static List<String> owners(List<Point> ring, String key, int copies) {
    // your code here
    return List.of();
}
//== solution
record Point(int place, String machine) {}

static int place(String text) {             // the check number CRC-32, then the remainder by 1000
    int crc = ~0;
    for (char letter : text.toCharArray()) {
        crc ^= letter;
        for (int bit = 0; bit < 8; bit++) crc = (crc & 1) == 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
    }
    return (int) ((~crc & 0xffffffffL) % 1000);
}

static List<Point> build(Map<String, Integer> weights) {
    List<Point> ring = new ArrayList<>();
    weights.forEach((machine, n) -> {
        for (int i = 0; i < n; i++) ring.add(new Point(place(machine + "-" + i), machine));
    });
    ring.sort(Comparator.comparing(Point::place).thenComparing(Point::machine));
    return ring;
}

static List<String> owners(List<Point> ring, String key, int copies) {
    int start = 0;
    while (start < ring.size() && ring.get(start).place() < place(key)) start++;
    List<String> found = new ArrayList<>();
    for (int step = 0; step < ring.size() && found.size() < copies; step++) {
        String machine = ring.get((start + step) % ring.size()).machine();     // the remainder jumps over the top
        if (!found.contains(machine)) found.add(machine);
    }
    return found;
}
//== tests
build(Map.of("a", 3, "b", 5)).size()
build(Map.of("a", 2, "b", 1)).equals(build(Map.of("a", 2, "b", 1)).stream().sorted(Comparator.comparing(Point::place).thenComparing(Point::machine)).toList())
owners(List.of(new Point(100, "a"), new Point(400, "b"), new Point(900, "c")), "x", 1).equals(List.of(place("x") <= 100 || place("x") > 900 ? "a" : place("x") <= 400 ? "b" : "c"))
owners(build(Map.of("a", 4, "b", 4, "c", 4)), "user", 3).stream().sorted().toList()
owners(build(Map.of("a", 4, "b", 4)), "user", 3).stream().sorted().toList()
owners(List.of(new Point(place("k"), "here"), new Point(999, "last")), "k", 1)
