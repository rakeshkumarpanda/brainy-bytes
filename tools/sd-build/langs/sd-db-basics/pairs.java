//@note The phone book is a HashMap. It finds a name by its number at once, as a dictionary does in Python. Two records compare by their content, so the two results can be compared with equals.
// Two ways to join. The nested loop compares every pair. The hash join builds a small phone book first.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Customer(int id, String name) {}

    record Order(int id, int customerId) {}

    record Line(int orderId, String name) {
        @Override
        public String toString() {
            return "(" + orderId + ", " + name + ")";
        }
    }

    public static void main(String[] args) {
        var customers = List.of(new Customer(1, "Asha"), new Customer(2, "Bilal"), new Customer(3, "Chen"), new Customer(4, "Dina"));
        var orders = List.of(new Order(101, 1), new Order(102, 1), new Order(103, 2), new Order(104, 4), new Order(105, 2), new Order(106, 1));

        int looks = 0;
        List<Line> nested = new ArrayList<>();
        for (Order order : orders) {
            for (Customer customer : customers) {
                looks++;
                if (customer.id() == order.customerId()) nested.add(new Line(order.id(), customer.name()));
            }
        }
        System.out.println("nested loop: " + nested);
        System.out.println("  comparisons: " + looks);

        Map<Integer, String> phoneBook = new HashMap<>();       // customer id -> name
        for (Customer customer : customers) phoneBook.put(customer.id(), customer.name());
        List<Line> hashed = new ArrayList<>();
        for (Order order : orders) hashed.add(new Line(order.id(), phoneBook.get(order.customerId())));
        System.out.println("hash join gives the same result: " + hashed.equals(nested));
        System.out.println("  rows touched: " + (customers.size() + orders.size()));

        long bigC = 10_000, bigO = 200_000;
        System.out.printf("with %,d customers and %,d orders: %,d comparisons against %,d rows touched%n",
                bigC, bigO, bigC * bigO, bigC + bigO);
    }
}
