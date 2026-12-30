//== starter
static List<Integer> add(List<Integer> regs, String bits, int b) {
    // your code here
    return regs;
}

static List<Integer> merge(List<Integer> x, List<Integer> y) {
    // your code here
    return x;
}

static double estimate(List<Integer> regs, double alpha) {
    // your code here
    return 0;
}
//== solution
static List<Integer> add(List<Integer> regs, String bits, int b) {
    int i = Integer.parseInt(bits.substring(0, b), 2);
    String rest = bits.substring(b) + "1";    // the 1 at the end stands for the case that there is none
    List<Integer> out = new ArrayList<>(regs);
    out.set(i, Math.max(out.get(i), rest.indexOf('1') + 1));
    return out;
}

static List<Integer> merge(List<Integer> x, List<Integer> y) {
    List<Integer> out = new ArrayList<>();
    for (int i = 0; i < x.size(); i++) out.add(Math.max(x.get(i), y.get(i)));
    return out;
}

static double estimate(List<Integer> regs, double alpha) {
    int m = regs.size(), empty = Collections.frequency(regs, 0);
    double sum = 0;
    for (int r : regs) sum += Math.pow(2, -r);
    double e = alpha * m * m / sum;
    if (e <= 2.5 * m && empty > 0) e = m * Math.log((double) m / empty);
    return Math.round(e * 10) / 10.0;
}
//== tests
add(List.of(0, 0, 0, 0), "10001", 2)
add(List.of(0, 0, 5, 0), "10001", 2)
add(List.of(0, 0), "0000", 1)
merge(List.of(1, 4, 0), List.of(2, 3, 0))
estimate(List.of(1, 0, 0, 2), 0.7)
estimate(List.of(3, 2, 4, 2), 0.5)
estimate(List.of(4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3), 0.673)
