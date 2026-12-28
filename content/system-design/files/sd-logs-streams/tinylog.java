// 5.1 Logs, Kafka and brokers
// Program "tinylog" in Java, from the Brainy Bytes System Design subject.
// Run it with java tinylog.java (Java 21 or newer).

// A model of a log broker in plain Java. It is not Kafka, but the rules are the same.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static class Log {
        final List<String> events = new ArrayList<>();
        int first = 0;                                     // the offset of the oldest event that is still kept
        final Map<String, Integer> places = new HashMap<>();      // reader -> next offset

        int write(String event) {
            events.add(event);
            return first + events.size() - 1;
        }

        String read(String reader) {
            int most = 3;
            int place = Math.max(places.getOrDefault(reader, 0), first);
            int from = place - first;
            List<String> batch = events.subList(from, Math.min(from + most, events.size()));
            places.put(reader, place + batch.size());
            return "(" + place + ", " + batch + ")";
        }

        void keepOnly(int count) {
            while (events.size() > count) {
                events.remove(0);
                first++;
            }
        }
    }

    public static void main(String[] args) {
        Log log = new Log();
        for (int n = 1; n < 8; n++) log.write("order " + n);
        System.out.println("invoices   " + log.read("invoices"));
        System.out.println("invoices   " + log.read("invoices"));
        System.out.println("statistics " + log.read("statistics"));
        log.keepOnly(4);
        System.out.println("after the clean-up the log starts at offset " + log.first);
        System.out.println("invoices   " + log.read("invoices"));
        System.out.println("newcomer   " + log.read("newcomer"));
        System.out.println("written at " + log.write("order 8"));
    }
}
