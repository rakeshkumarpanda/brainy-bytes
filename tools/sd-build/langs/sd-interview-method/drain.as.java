//== starter
static Double drain(int burstRate, int burstSeconds, int normalRate, int workerRate) {
    // your code here. Return null when the queue never gets empty
    return -1.0;
}
//== solution
static Double drain(int burstRate, int burstSeconds, int normalRate, int workerRate) {
    int backlog = Math.max(0, (burstRate - workerRate) * burstSeconds);
    if (backlog == 0) return 0.0;
    int spare = workerRate - normalRate;                 // what is left to empty the queue
    if (spare <= 0) return null;
    return Math.round(10.0 * backlog / spare) / 10.0;
}
//== tests
drain(20000, 60, 4000, 6000)
drain(20000, 60, 4000, 4000)
drain(3000, 60, 1000, 5000)
drain(20000, 60, 4000, 10000)
