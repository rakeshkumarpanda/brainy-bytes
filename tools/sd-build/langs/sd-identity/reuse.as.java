//== starter
static List<String> replay(List<List<String>> events) {
    // your code here. An event is List.of("login", token) or List.of("refresh", old, fresh)
    return List.of("?");
}
//== solution
static List<String> replay(List<List<String>> events) {
    Map<String, String> family = new HashMap<>();         // token -> the login it goes back to
    Set<String> used = new HashSet<>(), dead = new HashSet<>();
    List<String> out = new ArrayList<>();
    for (List<String> event : events) {
        String old = event.get(1);
        if (event.get(0).equals("login")) {
            family.put(old, old);
        } else if (!family.containsKey(old)) {
            out.add("unknown");
        } else if (dead.contains(family.get(old))) {
            out.add("dead");
        } else if (used.contains(old)) {
            dead.add(family.get(old));
            out.add("reuse");
        } else {
            used.add(old);
            family.put(event.get(2), family.get(old));
            out.add("ok");
        }
    }
    return out;
}
//== tests
replay(List.of(List.of("login", "a"), List.of("refresh", "a", "b"), List.of("refresh", "b", "c")))
replay(List.of(List.of("login", "a"), List.of("refresh", "a", "b"), List.of("refresh", "a", "x"), List.of("refresh", "b", "c")))
replay(List.of(List.of("login", "a"), List.of("login", "k"), List.of("refresh", "a", "b"), List.of("refresh", "a", "x"), List.of("refresh", "k", "l"), List.of("refresh", "x", "y")))
replay(List.of(List.of("refresh", "z", "q")))
replay(List.of())
