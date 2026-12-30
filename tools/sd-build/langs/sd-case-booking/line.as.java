//== starter
record Answer(boolean chance, int minutes) {
    @Override public String toString() { return "(" + chance + ", " + minutes + ")"; }
}

static Answer line(int tickets, double basket, double share, int number, int perMinute) {
    // your code here
    return new Answer(true, 0);
}
//== solution
record Answer(boolean chance, int minutes) {
    @Override public String toString() { return "(" + chance + ", " + minutes + ")"; }
}

static Answer line(int tickets, double basket, double share, int number, int perMinute) {
    double last = tickets / basket / share;
    if (number > last) return new Answer(false, 0);
    return new Answer(true, Math.ceilDiv(number, perMinute));
}
//== tests
line(60000, 2.5, 0.6, 5120, 3000)
line(60000, 2.5, 0.6, 40001, 3000)
line(100, 1, 0.5, 200, 50)
line(100, 1, 0.5, 201, 50)
