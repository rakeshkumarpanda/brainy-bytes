//== starter
// The number of bits and the number of hash functions. The tests print it with toString.
record Plan(long m, long k) {
    public String toString() {
        return "(" + m + ", " + k + ")";
    }
}

static Plan plan(long keys, double error) {
    // your code here
    return new Plan(0, 0);
}

static double alarms(long m, long k, long keys) {
    // your code here
    return 0;
}

static long tooFull(long m, long k, long keys, double limit) {
    // your code here
    return 0;
}
//== solution
// The number of bits and the number of hash functions. The tests print it with toString.
record Plan(long m, long k) {
    public String toString() {
        return "(" + m + ", " + k + ")";
    }
}

static Plan plan(long keys, double error) {
    double ln2 = Math.log(2);
    long m = (long) Math.ceil(-keys * Math.log(error) / (ln2 * ln2));
    return new Plan(m, Math.max(1, Math.round((double) m / keys * ln2)));
}

static double alarms(long m, long k, long keys) {
    double share = Math.pow(1 - Math.exp(-(double) k * keys / m), k);
    return Math.round(share * 10_000) / 10_000.0;
}

static long tooFull(long m, long k, long keys, double limit) {
    long n = keys;
    while (alarms(m, k, n) <= limit) n += keys;
    return n;
}
//== tests
plan(1000, 0.01)
plan(1000, 0.9).k()
alarms(10000, 7, 1000)
alarms(16, 2, 3)
tooFull(9586, 7, 1000, 0.1)
tooFull(9586, 7, 1000, 0.5)
