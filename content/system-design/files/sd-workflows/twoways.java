// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "twoways" in Java, from the Brainy Bytes System Design subject.
// Run it with java twoways.java (Java 21 or newer).

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;

public class Main {
    static class Bus {
        final Map<String, List<Runnable>> listeners = new HashMap<>();
        final List<String> log = new ArrayList<>();

        void on(String event, Runnable listener) {
            listeners.computeIfAbsent(event, name -> new ArrayList<>()).add(listener);
        }

        void send(String event) {
            log.add(event);
            for (Runnable listener : listeners.getOrDefault(event, List.of())) listener.run();
        }
    }

    /** Choreography: each team listens for one event and says another. Nobody knows the whole. */
    static String dance(Supplier<String> kitchen) {
        Bus bus = new Bus();
        bus.on("order placed", () -> bus.send("paid"));                  // payment team
        bus.on("paid", () -> bus.send(kitchen.get()));                   // kitchen team
        bus.on("cooked", () -> bus.send("delivered"));                   // courier team
        bus.on("kitchen closed", () -> bus.send("money returned"));      // payment team again
        bus.send("order placed");
        return String.join(" > ", bus.log);
    }

    /** Orchestration: one program knows the way, calls the others and looks at each answer. */
    static String conductor(Supplier<String> kitchen) {
        String answer = kitchen.get();
        String next = switch (answer) {
            case "cooked" -> "delivered";
            case "kitchen closed" -> "money returned";
            default -> "STOP, I do not know the answer '" + answer + "'";
        };
        return String.join(" > ", "order placed", "paid", answer, next);
    }

    public static void main(String[] args) {
        Map<String, Supplier<String>> days = new LinkedHashMap<>();
        days.put("a good day", () -> "cooked");
        days.put("no gas", () -> "kitchen closed");
        days.put("the kitchen renames its event", () -> "meal ready");
        days.forEach((name, kitchen) -> {
            System.out.println(name);
            System.out.println("  dance:     " + dance(kitchen));
            System.out.println("  conductor: " + conductor(kitchen));
        });
    }
}
