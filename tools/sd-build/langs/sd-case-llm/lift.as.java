//== starter
// how many blocks the prompt and the answer need
record Request(int prompt, int answer) {}

static List<Integer> serve(List<Request> requests, int blocks) {
    // your code here
    return List.of(-1);
}
//== solution
// how many blocks the prompt and the answer need
record Request(int prompt, int answer) {}

static List<Integer> serve(List<Request> requests, int blocks) {
    int[] ready = new int[requests.size()];
    Map<Integer, Integer> running = new TreeMap<>();      // number of the request -> blocks it holds
    int next = 0, step = 0;
    while (next < requests.size() || !running.isEmpty()) {
        step++;
        int free = blocks - running.size();               // every running request takes one more block now
        for (int held : running.values()) free -= held;
        while (next < requests.size() && requests.get(next).prompt() + 1 <= free) {
            running.put(next, requests.get(next).prompt());
            free -= requests.get(next).prompt() + 1;
            next++;
        }
        for (int i : List.copyOf(running.keySet())) {
            int held = running.get(i) + 1;
            running.put(i, held);
            if (held == requests.get(i).prompt() + requests.get(i).answer()) {
                ready[i] = step;
                running.remove(i);
            }
        }
    }
    List<Integer> steps = new ArrayList<>();
    for (int s : ready) steps.add(s);
    return steps;
}
//== tests
serve(List.of(new Request(2, 1), new Request(2, 2), new Request(2, 1)), 6)
serve(List.of(new Request(4, 2), new Request(4, 1), new Request(1, 1)), 6)
serve(List.of(new Request(1, 1), new Request(1, 1), new Request(1, 1)), 100)
serve(List.of(), 5)
