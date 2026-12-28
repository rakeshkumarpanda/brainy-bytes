// 8.13 Object oriented design and patterns
// Program "ports" in Java, from the Brainy Bytes System Design subject.
// Run it with java ports.java (Java 21 or newer).

// The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.
import java.util.ArrayList;
import java.util.List;

public class Main {
    interface Clock {
        int hour();
    }

    interface Sender {
        void send(String to, String text);
    }

    record Guest(String name, int cents) {}

    static class Reminder {
        private final Clock clock;
        private final Sender sender;

        Reminder(Clock clock, Sender sender) {
            this.clock = clock;
            this.sender = sender;
        }

        String run(List<Guest> guests) {
            int hour = clock.hour();
            if (hour < 9 || hour >= 20) return "too late for messages";
            for (Guest g : guests) {
                if (g.cents() < 300) sender.send(g.name(), "Your card has %.2f left".formatted(g.cents() / 100.0));
            }
            return "done";
        }
    }

    record FixedClock(int hour) implements Clock {}           // for tests: the hour is what we say

    static class Notebook implements Sender {                 // for tests: writes down instead of sending
        final List<String> sent = new ArrayList<>();

        public void send(String to, String text) {
            sent.add("(" + to + ", " + text + ")");
        }
    }

    public static void main(String[] args) {
        var guests = List.of(new Guest("Mira", 550), new Guest("Tom", 120));
        for (int hour : new int[] {12, 23}) {
            var book = new Notebook();
            String result = new Reminder(new FixedClock(hour), book).run(guests);
            System.out.println(hour + ":00  " + result + ", " + book.sent.size() + " sent " + String.join(" ", book.sent));
        }
    }
}
