// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: Who has a green dot?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-online.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Sign(int second, String person, String device) {}
// One line of the result. The tests print it with toString.
record Count(String person, int devices) {
    public String toString() {
        return "(" + person + ", " + devices + ")";
    }
}

record Device(String person, String device) {}

static List<Count> online(List<Sign> signs, int now, int patience) {
    Map<Device, Integer> last = new HashMap<>();
    for (Sign sign : signs) {
        if (sign.second() <= now) last.merge(new Device(sign.person(), sign.device()), sign.second(), Math::max);
    }
    Map<String, Integer> count = new TreeMap<>();               // sorted by the name
    for (Device device : last.keySet()) {
        if (now - last.get(device) < patience) count.merge(device.person(), 1, Integer::sum);
    }
    List<Count> result = new ArrayList<>();
    count.forEach((person, devices) -> result.add(new Count(person, devices)));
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
        check("online(List.of(new Sign(0, \"asha\", \"phone\"), new Sign(5, \"asha\", \"laptop\"), new Sign(5, \"ben\", \"phone\")), 10, 25)", "[(asha, 2), (ben, 1)]", () -> online(List.of(new Sign(0, "asha", "phone"), new Sign(5, "asha", "laptop"), new Sign(5, "ben", "phone")), 10, 25));
        check("online(List.of(new Sign(0, \"asha\", \"phone\"), new Sign(20, \"asha\", \"laptop\"), new Sign(5, \"ben\", \"phone\")), 30, 25)", "[(asha, 1)]", () -> online(List.of(new Sign(0, "asha", "phone"), new Sign(20, "asha", "laptop"), new Sign(5, "ben", "phone")), 30, 25));
        check("online(List.of(new Sign(20, \"ben\", \"phone\"), new Sign(0, \"ben\", \"phone\")), 30, 25)", "[(ben, 1)]", () -> online(List.of(new Sign(20, "ben", "phone"), new Sign(0, "ben", "phone")), 30, 25));
        check("online(List.of(new Sign(50, \"ben\", \"phone\")), 30, 25)", "[]", () -> online(List.of(new Sign(50, "ben", "phone")), 30, 25));
        check("online(List.of(), 30, 25)", "[]", () -> online(List.of(), 30, 25));
    }
}
