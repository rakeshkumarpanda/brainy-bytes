//== starter
static List<Integer> handled(int total, int every, int... crashes) {
    int[] times = new int[total];
    // your code here
    return Arrays.stream(times).boxed().toList();
}
//== solution
static List<Integer> handled(int total, int every, int... crashes) {
    int[] times = new int[total];
    int saved = 0;
    for (int run = 0; run <= crashes.length; run++) {
        int crash = run < crashes.length ? crashes[run] : -1;      // -1: the last run never crashes
        int place = saved;
        for (int done = 1; place < total; done++) {
            times[place]++;
            place++;
            if (done == crash) break;                              // the work is done, and the place is not saved yet
            if (done % every == 0) saved = place;
            if (place == total) return Arrays.stream(times).boxed().toList();
        }
    }
    return Arrays.stream(times).boxed().toList();
}
//== tests
handled(5, 2)
handled(5, 2, 3)
handled(6, 3, 2, 2)
handled(6, 1, 2)
handled(4, 10, 4, 4)
handled(3, 2, 9)
