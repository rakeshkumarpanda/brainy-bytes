//== starter
static String decide(List<String> states, String log) {
    // your code here. log is null if the log is lost
    return "wait";
}
//== solution
static String decide(List<String> states, String log) {
    boolean yes = "commit".equals(log) || states.contains("committed");       // written this way round, log may be null
    boolean no = "abort".equals(log) || "".equals(log) || states.contains("aborted") || states.contains("working");
    if (yes && no) return "broken";
    return yes ? "commit" : no ? "abort" : "wait";
}
//== tests
decide(List.of("yes", "yes"), "commit")
decide(List.of("yes", "yes"), "")
decide(List.of("yes", "yes"), null)
decide(List.of("yes", "committed"), null)
decide(List.of("yes", "working"), null)
decide(List.of("yes", "aborted"), null)
decide(List.of("committed", "aborted"), null)
decide(List.of("committed", "yes"), "")
decide(List.of("working", "yes"), "commit")
