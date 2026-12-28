//== starter
static int workers(int waiting, double jobSeconds, double maxWait, int now, int lowest, int highest) {
    // your code here
    return now;
}
//== solution
static int workers(int waiting, double jobSeconds, double maxWait, int now, int lowest, int highest) {
    int wanted = (int) Math.ceil(waiting * jobSeconds / maxWait);
    if (wanted < now) wanted = now - 1;
    return Math.max(lowest, Math.min(highest, wanted));
}
//== tests
workers(1500, 0.1, 10, 10, 2, 50)
workers(0, 0.1, 10, 10, 2, 50)
workers(90000, 0.1, 10, 10, 2, 50)
workers(0, 0.1, 10, 2, 2, 50)
workers(101, 1, 10, 3, 2, 50)
