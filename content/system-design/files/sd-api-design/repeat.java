// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "repeat" in Java, from the Brainy Bytes System Design subject.
// Run it with java repeat.java (Java 21 or newer).

// The answer got lost, so the client sends the same request a second time. What does the shop look like then?
import java.util.Map;
import java.util.TreeMap;

public class Main {
    record Order(int cups) {}

    static class Shop {
        int next = 7;
        final Map<Integer, Order> orders = new TreeMap<>(Map.of(7, new Order(2)));

        void handle(String method, int order, int cups) {
            switch (method) {
                case "PUT" -> orders.put(order, new Order(cups));          // this is how order 7 shall look
                case "DELETE" -> orders.remove(order);                     // order 7 shall not exist
                case "PATCH" -> orders.put(order, new Order(orders.get(order).cups() + cups));     // change a part, here: add to the amount
                case "POST" -> orders.put(++next, new Order(cups));        // make a new one, the server picks the number
                default -> throw new IllegalArgumentException(method);
            }
        }
    }

    static String show(Map<Integer, Order> orders) {
        var parts = orders.entrySet().stream().map(e -> e.getKey() + ": {cups: " + e.getValue().cups() + "}").toList();
        return "{" + String.join(", ", parts) + "}";
    }

    record Request(String method, int cups) {}

    public static void main(String[] args) {
        Request[] requests = {new Request("PUT", 5), new Request("DELETE", 0), new Request("PATCH", 1), new Request("POST", 1)};
        for (Request request : requests) {
            Shop shop = new Shop();
            shop.handle(request.method(), 7, request.cups());
            Map<Integer, Order> once = new TreeMap<>(shop.orders);
            shop.handle(request.method(), 7, request.cups());
            Map<Integer, Order> twice = shop.orders;
            System.out.printf("%-6s once %s%n", request.method(), show(once));
            System.out.printf("       twice %s   %s%n", show(twice), once.equals(twice) ? "the same" : "NOT the same");
        }
    }
}
