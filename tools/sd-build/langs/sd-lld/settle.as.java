//== starter
record Expense(String payer, int cents, List<String> people) {}

static List<List<Object>> settle(List<Expense> expenses) {
    // your code here. A payment is List.of(from, to, cents)
    return List.of(List.of("", "", 0));
}
//== solution
record Expense(String payer, int cents, List<String> people) {}

static List<List<Object>> settle(List<Expense> expenses) {
    Map<String, Integer> balance = new TreeMap<>();       // a TreeMap goes through the names in the order of the alphabet
    for (Expense e : expenses) {
        balance.merge(e.payer(), e.cents(), Integer::sum);
        int share = e.cents() / e.people().size(), rest = e.cents() % e.people().size();
        for (int i = 0; i < e.people().size(); i++) {
            balance.merge(e.people().get(i), -share - (i < rest ? 1 : 0), Integer::sum);
        }
    }
    List<List<Object>> plan = new ArrayList<>();
    while (true) {
        String poor = null, rich = null;
        for (String p : balance.keySet()) {
            if (poor == null || balance.get(p) < balance.get(poor)) poor = p;
            if (rich == null || balance.get(p) > balance.get(rich)) rich = p;
        }
        if (poor == null || balance.get(rich) == 0) return plan;
        int cents = Math.min(-balance.get(poor), balance.get(rich));
        balance.merge(poor, cents, Integer::sum);
        balance.merge(rich, -cents, Integer::sum);
        plan.add(List.of(poor, rich, cents));
    }
}
//== tests
settle(List.of(new Expense("Ana", 9000, List.of("Ana", "Ben", "Cem"))))
settle(List.of(new Expense("Ana", 1000, List.of("Ana", "Ben", "Cem")), new Expense("Ben", 100, List.of("Cem"))))
settle(List.of(new Expense("Ana", 500, List.of("Ben")), new Expense("Ben", 500, List.of("Ana"))))
settle(List.of(new Expense("Ana", 500, List.of("Ben")), new Expense("Ben", 500, List.of("Cem"))))
