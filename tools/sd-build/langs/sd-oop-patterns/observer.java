//@note A listener is a Consumer, a function that takes the order and returns nothing. A lambda in Java has no name of its own, so the bus stores the name beside it.
//@varies The error of a division by zero is called ArithmeticException in Java.
// The sale announces an event. Whoever is interested has put his name on the list.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

public class Main {
    record Order(int dishes, int cents, int guests, String to) {}
    record Listener(String name, Consumer<Order> action) {}

    static class Bus {
        private final Map<String, List<Listener>> listeners = new HashMap<>();
        final List<String> problems = new ArrayList<>();

        void on(String event, String name, Consumer<Order> action) {
            listeners.computeIfAbsent(event, e -> new ArrayList<>()).add(new Listener(name, action));
        }

        void announce(String event, Order data) {
            for (Listener listener : List.copyOf(listeners.getOrDefault(event, List.of()))) {
                try {
                    listener.action().accept(data);
                } catch (RuntimeException e) {
                    problems.add("(" + listener.name() + ", " + e.getClass().getSimpleName() + ")");
                }
            }
        }
    }

    static void stock(Order order) { System.out.println("  stock: minus " + order.dishes()); }

    static void points(Order order) { System.out.println("  points: plus " + order.cents() / order.guests()); }

    static void mail(Order order) { System.out.println("  mail to " + order.to()); }

    public static void main(String[] args) {
        var bus = new Bus();
        bus.on("sold", "stock", Main::stock);
        bus.on("sold", "points", Main::points);
        bus.on("sold", "mail", Main::mail);

        for (Order order : List.of(new Order(2, 900, 2, "mira"), new Order(1, 650, 0, "tom"))) {
            System.out.println("sold for " + order.cents());
            bus.announce("sold", order);
        }
        System.out.println("problems to look at: " + bus.problems);
    }
}
