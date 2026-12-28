//== starter
record Result(String state, int refused) {
    @Override public String toString() { return "(" + state + ", " + refused + ")"; }
}

static Result trip(List<String> messages) {
    String state = "asked";
    int refused = 0;
    // your code here
    return new Result(state, refused);
}
//== solution
record Result(String state, int refused) {
    @Override public String toString() { return "(" + state + ", " + refused + ")"; }
}

static final Map<String, Map<String, String>> STEPS = Map.of(
        "asked", Map.of("offer", "offered", "cancel", "cancelled"),
        "offered", Map.of("accept", "accepted", "decline", "asked", "timeout", "asked", "cancel", "cancelled"),
        "accepted", Map.of("arrive", "waiting", "cancel", "cancelled"),
        "waiting", Map.of("start", "driving", "cancel", "cancelled"),
        "driving", Map.of("finish", "finished"));

static Result trip(List<String> messages) {
    String state = "asked";
    int refused = 0;
    for (String message : messages) {
        String next = STEPS.getOrDefault(state, Map.of()).get(message);
        if (next == null) refused++;
        else state = next;
    }
    return new Result(state, refused);
}
//== tests
trip(List.of("offer", "accept", "arrive", "start", "finish"))
trip(List.of("offer", "cancel", "accept"))
trip(List.of("offer", "timeout", "accept", "offer", "accept", "accept"))
trip(List.of("offer", "accept", "arrive", "start", "cancel"))
