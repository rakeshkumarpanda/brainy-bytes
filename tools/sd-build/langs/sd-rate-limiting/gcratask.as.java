//== starter
static List<Integer> gcra(int[] times, int step, int size) {
    // your code here
    return List.of(-1);
}
//== solution
static List<Integer> gcra(int[] times, int step, int size) {
    int due = 0;
    int tolerance = (size - 1) * step;
    List<Integer> waits = new ArrayList<>();
    for (int now : times) {
        int start = Math.max(due, now);
        int ahead = start - now;
        if (ahead <= tolerance) {
            due = start + step;
            waits.add(0);
        } else {
            waits.add(ahead - tolerance);
        }
    }
    return waits;
}
//== tests
gcra(new int[] {0, 0, 0, 0, 0, 1000, 2000}, 2000, 4)
gcra(new int[] {0, 100, 200}, 200, 1)
gcra(new int[] {0, 0, 0}, 200, 2)
gcra(new int[] {}, 200, 2)
gcra(new int[] {5000, 5000, 9000}, 1000, 1)
