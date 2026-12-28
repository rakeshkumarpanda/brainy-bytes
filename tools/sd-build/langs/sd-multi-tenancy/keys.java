//@note One request follows the other here, so a static variable can hold the tenant. A real server works on many requests at the same time, and there a ThreadLocal, or ScopedValue since Java 25, does the work of ContextVar.
// The database is right, and still a customer sees foreign numbers. Three places that forgot the tenant.
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Order(String tenant, int number, int sum) {
        @Override public String toString() { return "(" + tenant + ", " + number + ", " + sum + ")"; }
    }
    record Job(String name, int order, String tenant) {}

    static final List<Order> orders = List.of(new Order("north", 1, 40), new Order("south", 1, 900), new Order("south", 2, 70));
    static String tenant = "";                                  // set once at the entrance of each request
    static final Map<String, Integer> cache = new HashMap<>();

    static int total(String key) {
        if (!cache.containsKey(key)) {
            int sum = 0;
            for (Order o : orders) if (o.tenant().equals(tenant)) sum += o.sum();
            cache.put(key, sum);
        }
        return cache.get(key);
    }

    static Order order(int number) {                            // the lookup forgets the tenant
        for (Order o : orders) if (o.number() == number) return o;
        return null;
    }

    static Order orderSafe(int number) {
        for (Order o : orders) if (o.tenant().equals(tenant) && o.number() == number) return o;
        return null;
    }

    public static void main(String[] args) {
        for (String name : List.of("north", "south")) {
            tenant = name;
            System.out.println(name + ": key 'total' gives " + total("total") + ", key with tenant gives " + total(name + ":total"));
        }
        System.out.println("south asks for order 1: " + order(1) + " | with the tenant: " + orderSafe(1));

        Job careless = new Job("send invoice", 1, null);        // which order 1?
        Job careful = new Job("send invoice", 1, "south");
        tenant = "nobody";                                      // the worker runs later, outside of any request
        tenant = careful.tenant();
        System.out.println("the worker with the tenant in the job: " + orderSafe(careful.order()));
        System.out.println("the worker without it: does not know whose order " + careless.order() + " is meant");
    }
}
