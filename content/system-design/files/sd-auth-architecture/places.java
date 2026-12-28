// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "places" in Java, from the Brainy Bytes System Design subject.
// Run it with java places.java (Java 21 or newer).

// One request passes a gateway and a service. Which check catches which mistake?
import java.util.List;
import java.util.Map;

public class Main {
    record Order(String owner, int sum) {}
    record Request(String text, String session, String method, int number) {}

    static final Map<Integer, Order> orders = Map.of(1, new Order("asha", 40), 2, new Order("ben", 900));
    static final Map<String, String> sessions = Map.of("s-asha", "asha", "s-ben", "ben");

    static String service(String user, String method, int number, boolean checksOwner) {
        Order order = orders.get(number);
        if (order == null || checksOwner && !order.owner().equals(user)) {
            return "404";                                       // the same answer for foreign and for missing orders
        }
        return "200 sum " + order.sum();
    }

    static String gateway(String session, String method, int number, boolean checksOwner) {
        String user = sessions.get(session);
        if (user == null) return "401";                         // we do not know you
        if (method.equals("DELETE")) return "403";              // we know you, and customers may not do this
        return service(user, method, number, checksOwner);
    }

    public static void main(String[] args) {
        var requests = List.of(new Request("no login", "", "GET", 1), new Request("asha deletes", "s-asha", "DELETE", 1),
                new Request("asha, her own", "s-asha", "GET", 1), new Request("asha, the order of ben", "s-asha", "GET", 2),
                new Request("asha, no such order", "s-asha", "GET", 9));
        for (Request r : requests) {
            System.out.printf("%-23s gateway only: %-12s with the owner check: %s%n", r.text(),
                    gateway(r.session(), r.method(), r.number(), false), gateway(r.session(), r.method(), r.number(), true));
        }
        System.out.println("somebody inside calls the service directly: " + service("nobody", "GET", 2, false) + " | " + service("nobody", "GET", 2, true));
    }
}
