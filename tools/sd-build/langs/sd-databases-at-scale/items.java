//@note A TreeMap keeps its keys sorted, so it is a ready partition. The method tailMap jumps to the first sort key with the prefix, and takeWhile stops at the first one without it. That is the work of bisect in the Python version.
//@varies The random numbers of Java are others than those of Python, so the number of open orders and of orders in March is another one. The read units are the same, because every order has the same size.
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;

public class Main {
    record Item(String sk, Map<String, String> data) {}

    /** Items live in partitions by pk and are sorted by sk inside a partition. */
    static class Table {
        final Map<String, TreeMap<String, Item>> parts = new HashMap<>();

        void put(String pk, String sk, Map<String, String> data) {
            parts.computeIfAbsent(pk, k -> new TreeMap<>()).put(sk, new Item(sk, data));
        }

        List<Item> query(String pk, String prefix, boolean newest, int limit) {
            var part = parts.getOrDefault(pk, new TreeMap<>()).tailMap(prefix, true);
            List<Item> found = new ArrayList<>(part.values().stream().takeWhile(item -> item.sk().startsWith(prefix)).toList());
            if (newest) Collections.reverse(found);
            return found.stream().limit(limit).toList();
        }

        List<Item> query(String pk, String prefix) {
            return query(pk, prefix, false, Integer.MAX_VALUE);
        }
    }

    static int size(List<Item> items) {
        int bytes = 0;
        for (Item item : items) {
            bytes += item.sk().length();
            for (var entry : item.data().entrySet()) bytes += entry.getKey().length() + entry.getValue().length();
        }
        return bytes;
    }

    static int units(List<Item> items) {            // strongly consistent: 4 KB for each unit, rounded up for the whole answer
        return Math.ceilDiv(size(items), 4096);
    }

    static void show(String what, List<Item> items) {
        System.out.printf("%-24s %3d items %6d bytes %d read units%n", what, items.size(), size(items), units(items));
    }

    public static void main(String[] args) {
        Random random = new Random(5);
        String[] states = {"paid", "paid", "paid", "open"};
        String text = "x".repeat(350);
        Table shop = new Table();
        for (int c = 0; c < 2000; c++) {
            shop.put("CUSTOMER#" + c, "PROFILE", Map.of("name", "customer " + c, "city", "Pune"));
            for (int n = 0; n < 30; n++) {
                String sk = String.format("ORDER#2026-%02d-%02d#%04d", 1 + random.nextInt(12), 1 + random.nextInt(28), n);
                shop.put("CUSTOMER#" + c, sk, Map.of("status", states[random.nextInt(4)], "text", text));
            }
        }

        show("the profile", shop.query("CUSTOMER#42", "PROFILE"));
        show("the ten newest orders", shop.query("CUSTOMER#42", "ORDER#", true, 10));
        show("orders of March", shop.query("CUSTOMER#42", "ORDER#2026-03"));
        show("profile and all orders", shop.query("CUSTOMER#42", ""));

        // a question that nobody planned for: all open orders of the whole shop
        List<Item> seen = new ArrayList<>();
        for (var part : shop.parts.values()) seen.addAll(part.values());
        long open = seen.stream().filter(item -> "open".equals(item.data().get("status"))).count();
        System.out.printf("all open orders: %,d found, %,d items read, %,d read units%n", open, seen.size(), units(seen));

        // the same question with one more item for each open order, in partitions of its own, one for each month
        for (String pk : List.copyOf(shop.parts.keySet())) {
            for (Item item : shop.query(pk, "ORDER#")) {
                if (item.data().get("status").equals("open")) {
                    shop.put("OPEN#" + item.sk().substring(6, 13), item.sk().substring(14) + pk, Map.of("customer", pk));
                }
            }
        }
        List<Item> june = shop.query("OPEN#2026-06", "");
        System.out.println("open orders of June: " + june.size() + " items, " + units(june) + " read units");
    }
}
