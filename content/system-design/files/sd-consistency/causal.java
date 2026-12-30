// 4.3 Consistency: what readers may expect
// Program "causal" in Java, from the Brainy Bytes System Design subject.
// Run it with java causal.java (Java 21 or newer).

// A copy that shows a message only when everything that its writer had seen is there too.
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    record Message(String name, List<String> needs) {}

    static class Copy {
        final boolean careful;
        final List<String> shown = new ArrayList<>();
        final List<Message> waiting = new ArrayList<>();

        Copy(boolean careful) {
            this.careful = careful;
        }

        void receive(Message message) {
            waiting.add(message);
            boolean moved = true;
            while (moved) {                            // one arrival may set free several others
                moved = false;
                for (Message m : List.copyOf(waiting)) {
                    if (!careful || shown.containsAll(m.needs())) {
                        waiting.remove(m);
                        shown.add(m.name());
                        moved = true;
                    }
                }
            }
        }
    }

    public static void main(String[] args) {
        Message lost = new Message("A: I lost my ring", List.of());
        Message found = new Message("A: I found it", List.of("A: I lost my ring"));
        Message nice = new Message("B: how wonderful", List.of("A: I lost my ring", "A: I found it"));
        Message cat = new Message("C: my cat sleeps", List.of());

        List<Message> arrivals = List.of(lost, nice, cat, found);     // the order in which the messages reach Tokyo
        for (boolean careful : new boolean[] {false, true}) {
            Copy tokyo = new Copy(careful);
            System.out.println(careful ? "causal copy:" : "simple copy:");
            for (Message message : arrivals) {
                tokyo.receive(message);
                String seen = tokyo.shown.stream().map(s -> s.substring(3)).collect(Collectors.joining(" | "));
                System.out.printf("   %-15s arrives, readers see: %s%n", message.name().substring(3), seen);
            }
        }
    }
}
