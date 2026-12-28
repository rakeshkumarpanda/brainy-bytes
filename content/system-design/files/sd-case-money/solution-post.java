// 8.7 Design payments, a wallet and a stock exchange
// Assignment: A ledger that says no. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-post.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(Map<String, Integer> now, List<Integer> refused) {
    // writes the accounts always in the same order
    @Override public String toString() {
        List<String> parts = new ArrayList<>();
        for (String name : List.of("bank", "asha", "shop", "fees")) {
            if (now.containsKey(name)) parts.add(name + ": " + now.get(name));
        }
        return "({" + String.join(", ", parts) + "}, " + refused + ")";
    }
}

static Result post(Map<String, Integer> accounts, List<Map<String, Integer>> transfers) {
    Map<String, Integer> now = new HashMap<>(accounts);
    List<Integer> refused = new ArrayList<>();
    int place = 0;
    for (var lines : transfers) {
        place++;
        Map<String, Integer> after = new HashMap<>();
        int sum = 0;
        boolean below = false;
        for (String name : lines.keySet()) {
            int balance = now.get(name) + lines.get(name);
            after.put(name, balance);
            sum += lines.get(name);
            below |= balance < 0 && !name.equals("bank");
        }
        if (sum != 0 || below) refused.add(place);
        else now.putAll(after);
    }
    return new Result(now, refused);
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
        check("post(Map.of(\"bank\", 0, \"asha\", 0), List.of(Map.of(\"bank\", -500, \"asha\", 500)))", "({bank: -500, asha: 500}, [])", () -> post(Map.of("bank", 0, "asha", 0), List.of(Map.of("bank", -500, "asha", 500))));
        check("post(Map.of(\"asha\", 100, \"shop\", 0, \"fees\", 0), List.of(Map.of(\"asha\", -100, \"shop\", 98, \"fees\", 2), Map.of(\"asha\", -1, \"shop\", 1)))", "({asha: 0, shop: 98, fees: 2}, [2])", () -> post(Map.of("asha", 100, "shop", 0, "fees", 0), List.of(Map.of("asha", -100, "shop", 98, "fees", 2), Map.of("asha", -1, "shop", 1))));
        check("post(Map.of(\"asha\", 100, \"shop\", 0), List.of(Map.of(\"asha\", -50, \"shop\", 49), Map.of(\"asha\", -60, \"shop\", 60)))", "({asha: 40, shop: 60}, [1])", () -> post(Map.of("asha", 100, "shop", 0), List.of(Map.of("asha", -50, "shop", 49), Map.of("asha", -60, "shop", 60))));
    }
}
