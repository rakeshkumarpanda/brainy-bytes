// 6.8 Monolith to microservices and back
// Program "boundaries" in Java, from the Brainy Bytes System Design subject.
// Run it with java boundaries.java (Java 21 or newer).

// A guard for a modular monolith. It reads the imports and compares them with what the teams have agreed.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static final Map<String, List<String>> MAY_USE = Map.of(
        "orders", List.of("catalogue"), "catalogue", List.of(),
        "payment", List.of("orders"), "reports", List.of("orders"));

    static List<String> imports(String source) {
        return source.lines()
            .filter(line -> line.startsWith("from ") || line.startsWith("import "))
            .map(line -> line.split(" ")[1])
            .toList();
    }

    static List<String> check(Map<String, String> program) {
        var found = new ArrayList<String>();
        for (var file : program.entrySet()) {
            String path = file.getKey();
            String me = path.split("/")[0];
            for (String target : imports(file.getValue())) {
                String other = target.split("\\.")[0];
                if (other.equals(me) || !MAY_USE.containsKey(other)) continue;     // own module, or a library
                if (!target.equals(other + ".api")) {
                    found.add(path + ": " + target + " is private, use " + other + ".api");
                }
                if (!MAY_USE.get(me).contains(other)) {
                    found.add(path + ": " + me + " may not use " + other);
                }
            }
        }
        return found;
    }

    public static void main(String[] args) {
        var program = new LinkedHashMap<String, String>();
        program.put("orders/api.py",       "from catalogue.api import price\nfrom orders.rules import check");
        program.put("orders/rules.py",     "import datetime");
        program.put("catalogue/api.py",    "from catalogue.tables import Book");
        program.put("catalogue/tables.py", "import json");
        program.put("payment/api.py",      "from orders.api import total");
        program.put("reports/monthly.py",  "from payment.tables import Card\nfrom orders.api import total");

        check(program).forEach(System.out::println);
        program.put("orders/rules.py", "from payment.api import paid");            // somebody is in a hurry
        System.out.println("--- after the next commit");
        check(program).forEach(System.out::println);
    }
}
