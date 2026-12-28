//== starter
static int requestTime(int rtt, boolean dnsCached, boolean reuse, boolean cacheHit) {
    // your code here. Whole milliseconds are enough, every rtt in the tests is an even number
    return 0;
}
//== solution
static int requestTime(int rtt, boolean dnsCached, boolean reuse, boolean cacheHit) {
    int total = 0;
    if (!dnsCached) total += rtt + 20;
    if (!reuse) total += 2 * rtt;
    total += rtt / 2 + 6 + 1;
    if (!cacheHit) total += 10;
    total += rtt / 2;
    return total;
}
//== tests
requestTime(40, false, false, false)
requestTime(40, true, true, true)
requestTime(100, true, false, true)
requestTime(10, false, true, false)
