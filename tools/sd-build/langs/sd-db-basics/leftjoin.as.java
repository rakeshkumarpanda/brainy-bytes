//== starter
record Customer(int id, String name) {}
record Order(int id, int customerId) {}
// One line of the result. orderId is null for a customer without orders. The tests print a line with toString.
record Line(String name, Integer orderId) {
    public String toString() {
        return "(" + name + ", " + orderId + ")";
    }
}

static List<Line> leftJoin(List<Customer> customers, List<Order> orders) {
    // your code here
    return List.of();
}
//== solution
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
//== tests
leftJoin(List.of(new Customer(1, "Asha"), new Customer(2, "Bilal"), new Customer(3, "Chen")), List.of(new Order(100, 1), new Order(101, 1), new Order(102, 2)))
leftJoin(List.of(new Customer(5, "Dina")), List.of())
leftJoin(List.of(new Customer(1, "A"), new Customer(2, "B")), List.of(new Order(9, 2), new Order(8, 7), new Order(7, 2)))
leftJoin(List.of(), List.of(new Order(1, 1)))
