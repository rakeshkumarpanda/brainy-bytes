// 3.1 Database basics for design
// Assignment: A left join with a lookup table. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-leftjoin.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Customer(int id, String name) {}
record Order(int id, int customerId) {}
// One line of the result. orderId is null for a customer without orders. The tests print a line with toString.
record Line(String name, Integer orderId) {
    public String toString() {
        return "(" + name + ", " + orderId + ")";
    }
}

static List<Line> leftJoin(List<Customer> customers, List<Order> orders) {
    Map<Integer, List<Integer>> byCustomer = new HashMap<>();
    for (Order order : orders) {
        byCustomer.computeIfAbsent(order.customerId(), id -> new ArrayList<>()).add(order.id());
    }
    List<Line> result = new ArrayList<>();
    for (Customer customer : customers) {
        List<Integer> own = byCustomer.get(customer.id());
        if (own == null) {
            result.add(new Line(customer.name(), null));
        } else {
            for (Integer orderId : own) result.add(new Line(customer.name(), orderId));
        }
    }
    return result;
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("leftJoin(List.of(new Customer(1, \"Asha\"), new Customer(2, \"Bilal\"), new Customer(3, \"Chen\")), List.of(new Order(100, 1), new Order(101, 1), new Order(102, 2)))", "[(Asha, 100), (Asha, 101), (Bilal, 102), (Chen, null)]", () -> leftJoin(List.of(new Customer(1, "Asha"), new Customer(2, "Bilal"), new Customer(3, "Chen")), List.of(new Order(100, 1), new Order(101, 1), new Order(102, 2))));
        check("leftJoin(List.of(new Customer(5, \"Dina\")), List.of())", "[(Dina, null)]", () -> leftJoin(List.of(new Customer(5, "Dina")), List.of()));
        check("leftJoin(List.of(new Customer(1, \"A\"), new Customer(2, \"B\")), List.of(new Order(9, 2), new Order(8, 7), new Order(7, 2)))", "[(A, null), (B, 9), (B, 7)]", () -> leftJoin(List.of(new Customer(1, "A"), new Customer(2, "B")), List.of(new Order(9, 2), new Order(8, 7), new Order(7, 2))));
        check("leftJoin(List.of(), List.of(new Order(1, 1)))", "[]", () -> leftJoin(List.of(), List.of(new Order(1, 1))));
    }
}
