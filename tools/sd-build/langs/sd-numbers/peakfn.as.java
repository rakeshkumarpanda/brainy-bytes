//== starter
static long peakQps(long dau, long actionsEach, double peakFactor) {
    // your code here. The actions of a day do not fit into an int, so the types are long
    return 0;
}
//== solution
static long peakQps(long dau, long actionsEach, double peakFactor) {
    long perDay = dau * actionsEach;
    return Math.round(perDay / 86_400.0 * peakFactor);
}
//== tests
peakQps(50_000_000, 2, 3)
peakQps(86_400, 1, 1)
peakQps(1_000_000, 10, 2)
peakQps(200_000_000, 40, 3)
