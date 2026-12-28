//== starter
static final int NEVER = Integer.MAX_VALUE;      // stands in crashes for a worker that never crashes

static int deliveries(int job, int timeout, int[] crashes) {
    // your code here
    return 0;
}
//== solution
static final int NEVER = Integer.MAX_VALUE;      // stands in crashes for a worker that never crashes

static int deliveries(int job, int timeout, int[] crashes) {
    int firstAck = NEVER;
    int count = 0;
    while (count * timeout < firstAck) {
        int start = count * timeout;
        int crash = count < crashes.length ? crashes[count] : NEVER;
        count++;
        if (crash >= job) firstAck = Math.min(firstAck, start + job);
    }
    return count;
}
//== tests
deliveries(4, 6, new int[] {})
deliveries(4, 6, new int[] {2})
deliveries(9, 6, new int[] {})
deliveries(6, 6, new int[] {NEVER})
deliveries(4, 6, new int[] {1, 3, 0})
deliveries(13, 6, new int[] {})
