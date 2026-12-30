//== starter
static int retries(String results, int most, double ratio) {
    // your code here
    return -1;
}
//== solution
static int retries(String results, int most, double ratio) {
    double tokens = most;
    int allowed = 0;
    for (char r : results.toCharArray()) {
        if (r == 's') {
            tokens = Math.min(most, tokens + ratio);
        } else {
            tokens = Math.max(0, tokens - 1);
            if (tokens > most / 2.0) allowed++;
        }
    }
    return allowed;
}
//== tests
retries("ssfss", 10, 0.1)
retries("ffffffff", 10, 0.1)
retries("sfsfsfsf", 4, 1)
retries("ffss".repeat(3), 4, 0.5)
retries("", 10, 0.1)
