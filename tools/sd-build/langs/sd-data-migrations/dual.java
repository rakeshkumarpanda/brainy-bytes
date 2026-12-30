//@note Python makes all orders of the four steps with itertools.permutations and throws out the impossible ones. Here a small method calls itself and builds only the possible ones: the next step is always the next one of A or the next one of B.
// Two customers change the same price. The program writes to the old store and then to the new one.
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    record Step(String who, String where) {}
    record Store(String older, String newer) {}

    static Store play(List<Step> order) {
        String older = null, newer = null;
        for (var step : order) {
            if (step.where().equals("old")) older = step.who();
            else newer = step.who();
        }
        return new Store(older, newer);
    }

    /** All ways to mix the steps of two customers. Each of them keeps his own order. */
    static void mix(List<Step> begun, List<Step> a, List<Step> b, List<List<Step>> all) {
        if (a.isEmpty() && b.isEmpty()) {
            all.add(begun);
            return;
        }
        if (!a.isEmpty()) mix(with(begun, a.getFirst()), a.subList(1, a.size()), b, all);
        if (!b.isEmpty()) mix(with(begun, b.getFirst()), a, b.subList(1, b.size()), all);
    }

    static List<Step> with(List<Step> begun, Step next) {
        var longer = new ArrayList<>(begun);
        longer.add(next);
        return longer;
    }

    public static void main(String[] args) {
        List<List<Step>> orders = new ArrayList<>();
        mix(List.of(), List.of(new Step("A", "old"), new Step("A", "new")),
                List.of(new Step("B", "old"), new Step("B", "new")), orders);
        int apart = 0;
        for (var order : orders) {
            var end = play(order);
            boolean same = end.older().equals(end.newer());
            if (!same) apart++;
            String steps = order.stream().map(s -> s.who() + " " + s.where()).collect(Collectors.joining(", "));
            System.out.println(steps + " -> old " + end.older() + ", new " + end.newer() + (same ? "" : "   DIFFERENT"));
        }
        System.out.println(apart + " of " + orders.size() + " orders end apart, and nobody got an error");

        var crash = play(List.of(new Step("A", "old")));             // the program dies between its two writes
        System.out.println("crash after the first write: {old: " + crash.older() + ", new: " + crash.newer() + "}");

        var log = List.of("A", "B");                                 // the old store writes its diary in its own order
        String copy = null;
        for (String who : log) copy = who;
        System.out.println("copied from the diary: old " + log.getLast() + ", new " + copy);
    }
}
