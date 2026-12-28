//== starter
record Request(int level, int cost) {}      // level is the class of the task, because class is a word of Java itself

static List<Integer> shed(List<Request> requests, int capacity) {
    // your code here. The method sort of a List keeps the order of equal elements
    return List.of(-1);
}
//== solution
record Request(int level, int cost) {}      // level is the class of the task, because class is a word of Java itself

static List<Integer> shed(List<Request> requests, int capacity) {
    List<Integer> order = new ArrayList<>();
    for (int i = 0; i < requests.size(); i++) order.add(i);
    order.sort(Comparator.comparingInt(i -> requests.get(i).level()));
    List<Integer> taken = new ArrayList<>();
    for (int i : order) {
        int cost = requests.get(i).cost();
        if (cost <= capacity) {
            capacity -= cost;
            taken.add(i);
        }
    }
    Collections.sort(taken);
    return taken;
}
//== tests
shed(List.of(new Request(1, 1), new Request(0, 1), new Request(2, 1), new Request(0, 1)), 3)
shed(List.of(new Request(2, 5), new Request(1, 5), new Request(0, 5)), 10)
shed(List.of(new Request(0, 8), new Request(0, 5), new Request(1, 2)), 10)
shed(List.of(new Request(0, 1)), 0)
shed(List.of(), 5)
