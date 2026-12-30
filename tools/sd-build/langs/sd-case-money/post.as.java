//== starter
record Result(Map<String, Integer> now, List<Integer> refused) {
    // writes the accounts always in the same order
    @Override public String toString() {
        List<String> parts = new ArrayList<>();
        for (String name : List.of("bank", "asha", "shop", "fees")) {
            if (now.containsKey(name)) parts.add(name + ": " + now.get(name));
        }
        return "({" + String.join(", ", parts) + "}, " + refused + ")";
    }
}

static Result post(Map<String, Integer> accounts, List<Map<String, Integer>> transfers) {
    // your code here
    return new Result(new HashMap<>(accounts), List.of());
}
//== solution
record Result(Map<String, Integer> now, List<Integer> refused) {
    // writes the accounts always in the same order
    @Override public String toString() {
        List<String> parts = new ArrayList<>();
        for (String name : List.of("bank", "asha", "shop", "fees")) {
            if (now.containsKey(name)) parts.add(name + ": " + now.get(name));
        }
        return "({" + String.join(", ", parts) + "}, " + refused + ")";
    }
}

static Result post(Map<String, Integer> accounts, List<Map<String, Integer>> transfers) {
    Map<String, Integer> now = new HashMap<>(accounts);
    List<Integer> refused = new ArrayList<>();
    int place = 0;
    for (var lines : transfers) {
        place++;
        Map<String, Integer> after = new HashMap<>();
        int sum = 0;
        boolean below = false;
        for (String name : lines.keySet()) {
            int balance = now.get(name) + lines.get(name);
            after.put(name, balance);
            sum += lines.get(name);
            below |= balance < 0 && !name.equals("bank");
        }
        if (sum != 0 || below) refused.add(place);
        else now.putAll(after);
    }
    return new Result(now, refused);
}
//== tests
post(Map.of("bank", 0, "asha", 0), List.of(Map.of("bank", -500, "asha", 500)))
post(Map.of("asha", 100, "shop", 0, "fees", 0), List.of(Map.of("asha", -100, "shop", 98, "fees", 2), Map.of("asha", -1, "shop", 1)))
post(Map.of("asha", 100, "shop", 0), List.of(Map.of("asha", -50, "shop", 49), Map.of("asha", -60, "shop", 60)))
