//== starter
/** Returns null if there is no such number. Java has no default values, so the tests always pass minimum. */
static Integer crossing(double costPerMillion, double containerMonth, int atOnce, double seconds, int minimum) {
    // your code here
    return null;
}
//== solution
/** Returns null if there is no such number. Java has no default values, so the tests always pass minimum. */
static Integer crossing(double costPerMillion, double containerMonth, int atOnce, double seconds, int minimum) {
    for (int rate = 1; rate <= 10_000; rate++) {
        double function = rate * 3600.0 * 730 / 1e6 * costPerMillion;
        int count = Math.max(minimum, (int) Math.ceil(rate * seconds / atOnce));
        if (count * containerMonth < function) return rate;
    }
    return null;
}
//== tests
crossing(1.87, 36.04, 20, 0.1, 2)
crossing(16.87, 36.04, 20, 1.0, 2)
crossing(1.87, 36.04, 20, 0.1, 6)
crossing(0.10, 36.04, 1, 0.1, 2)
