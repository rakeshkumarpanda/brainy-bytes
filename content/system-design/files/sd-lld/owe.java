// Program "owe" in Java, from the Brainy Bytes System Design subject.

import java.util.*;

public class owe {
    record Payment(String from, String to, int cents) {}

    /** Share the last cents out one by one, so that the shares always add up. */
    static Map<String, Integer> equal(int cents, List<String> people) {
        Map<String, Integer> shares = new LinkedHashMap<>();
        int share = cents / people.size(), rest = cents % people.size();
        for (int i = 0; i < people.size(); i++) shares.put(people.get(i), share + (i < rest ? 1 : 0));
        return shares;
    }

    static class Group {
        private final Map<String, Integer> balance = new LinkedHashMap<>();   // above zero: gets money. The sum is always 0

        Group(List<String> people) { for (String p : people) balance.put(p, 0); }

        boolean spend(String payer, int cents, Map<String, Integer> shares) {
            int sum = shares.values().stream().mapToInt(Integer::intValue).sum();
            if (cents <= 0 || sum != cents || !balance.containsKey(payer) || !balance.keySet().containsAll(shares.keySet())) return false;
            balance.merge(payer, cents, Integer::sum);
            shares.forEach((person, share) -> balance.merge(person, -share, Integer::sum));
            return true;
        }

        Map<String, Integer> balances() { return new LinkedHashMap<>(balance); }

        List<Payment> settle() {
            Map<String, Integer> left = balances();
            List<Payment> plan = new ArrayList<>();
            while (true) {
                String poor = null, rich = null;
                for (String p : left.keySet()) {
                    if (poor == null || left.get(p) < left.get(poor)) poor = p;
                    if (rich == null || left.get(p) > left.get(rich)) rich = p;
                }
                int cents = Math.min(-left.get(poor), left.get(rich));
                if (cents == 0) return plan;
                left.merge(poor, cents, Integer::sum);
                left.merge(rich, -cents, Integer::sum);
                plan.add(new Payment(poor, rich, cents));
            }
        }
    }

    public static void main(String[] args) {
        List<String> everybody = List.of("Ana", "Ben", "Cem", "Dia");
        Group trip = new Group(everybody);
        trip.spend("Ana", 10000, equal(10000, List.of("Ana", "Ben", "Cem")));
        trip.spend("Ben", 6000, equal(6000, everybody));
        trip.spend("Cem", 2500, Map.of("Ana", 1000, "Dia", 1500));
        System.out.println("wrong sum: " + (trip.spend("Dia", 900, Map.of("Ana", 400, "Ben", 400)) ? "yes" : "no"));
        StringJoiner line = new StringJoiner(" ", "balances: ", "");
        trip.balances().forEach((p, c) -> line.add(p + " " + c));
        System.out.println(line);
        System.out.println("sum: " + trip.balances().values().stream().mapToInt(Integer::intValue).sum());
        for (Payment p : trip.settle()) System.out.println(p.from() + " gives " + p.to() + " " + p.cents());
    }
}
