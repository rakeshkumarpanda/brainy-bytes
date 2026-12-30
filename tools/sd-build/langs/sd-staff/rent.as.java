//== starter
static int wins(double build, double care, double fee, double growth, int months) {
    // your code here
    return -1;
}
//== solution
static int wins(double build, double care, double fee, double growth, int months) {
    double built = build, rented = 0;
    for (int month = 1; month <= months; month++) {
        built += care;
        rented += fee * Math.pow(1 + growth / 100, (month - 1) / 12);
        if (built < rented) return month;
    }
    return 0;
}
//== tests
wins(120000, 2000, 7000, 0, 60)
wins(162000, 4500, 4000, 50, 60)
wins(162000, 4500, 4000, 0, 60)
wins(1000, 0, 2000, 10, 12)
