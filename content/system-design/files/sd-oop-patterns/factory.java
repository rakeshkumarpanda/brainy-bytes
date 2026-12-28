// 8.13 Object oriented design and patterns
// Program "factory" in Java, from the Brainy Bytes System Design subject.
// Run it with java factory.java (Java 21 or newer).

// Three ways to send a lunch, chosen by a word from the settings file. The checkout knows only cost().
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Supplier;

public class Main {
    interface Delivery {
        int cost(int km, int grams);
    }

    record Dish(int price, int grams) {}

    static class Bike implements Delivery {
        public int cost(int km, int grams) { return 200 + 50 * km; }
    }

    static class Van implements Delivery {
        private final int base;

        Van(int base) { this.base = base; }

        public int cost(int km, int grams) { return base + 10 * km; }
    }

    static class Free implements Delivery {
        public int cost(int km, int grams) { return 0; }
    }

    static final Map<String, Supplier<Delivery>> MAKERS = new TreeMap<>(Map.of(
            "bike", () -> new Bike(), "van", () -> new Van(600), "city-van", () -> new Van(450), "free", () -> new Free()));

    static Delivery makeDelivery(String name) {
        if (!MAKERS.containsKey(name)) {
            throw new IllegalArgumentException("unknown delivery '" + name + "', known are " + String.join(", ", MAKERS.keySet()));
        }
        return MAKERS.get(name).get();
    }

    static int checkout(List<Dish> basket, Delivery delivery, int km) {
        int price = 0, grams = 0;
        for (Dish dish : basket) {
            price += dish.price();
            grams += dish.grams();
        }
        return price + delivery.cost(km, grams);
    }

    public static void main(String[] args) {
        var basket = List.of(new Dish(650, 500), new Dish(250, 200));
        for (String name : List.of("bike", "van", "city-van", "free")) {
            Delivery way = makeDelivery(name);
            System.out.printf("%-9s", name);
            for (int km : new int[] {2, 10}) System.out.printf(" %2d km %5d", km, checkout(basket, way, km));
            System.out.println();
        }
        try {
            makeDelivery("drone");
        } catch (IllegalArgumentException e) {
            System.out.println("refused: " + e.getMessage());
        }
    }
}
