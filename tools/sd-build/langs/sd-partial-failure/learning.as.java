//== starter
static long suspectAfter(List<Integer> gaps, double k, double floor) {
    // your code here
    return 0;
}

static List<Integer> alarms(List<Integer> arrivals, double k, double floor, int window) {
    // your code here
    return List.of();
}
//== solution
static long suspectAfter(List<Integer> gaps, double k, double floor) {
    double sum = 0, squares = 0;
    for (int g : gaps) sum += g;
    double mean = sum / gaps.size();
    for (int g : gaps) squares += (g - mean) * (g - mean);
    double spread = Math.sqrt(squares / gaps.size());
    return Math.round(mean + k * Math.max(spread, floor));
}

static List<Integer> alarms(List<Integer> arrivals, double k, double floor, int window) {
    List<Integer> gaps = new ArrayList<>(), found = new ArrayList<>();
    for (int i = 1; i < arrivals.size(); i++) {
        int gap = arrivals.get(i) - arrivals.get(i - 1);
        List<Integer> last = gaps.subList(Math.max(0, gaps.size() - window), gaps.size());
        if (gaps.size() >= 3 && gap > suspectAfter(last, k, floor)) found.add(arrivals.get(i));
        gaps.add(gap);
    }
    return found;
}
//== tests
suspectAfter(List.of(1000, 1000, 1000), 4, 50)
suspectAfter(List.of(900, 1100, 900, 1100), 3, 50)
suspectAfter(List.of(500), 2, 0)
alarms(List.of(0, 100, 200, 300, 400, 600, 700), 3, 10, 10)
alarms(List.of(0, 100, 200, 300, 600, 900, 1200), 3, 10, 3)
alarms(List.of(0, 100, 500), 1, 1, 5)
