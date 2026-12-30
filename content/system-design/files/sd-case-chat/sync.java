// 8.3 Chat and presence
// Program "sync" in Java, from the Brainy Bytes System Design subject.
// Run it with java sync.java (Java 21 or newer).

// A phone comes back after three weeks. What does it load?
import java.util.ArrayList;
import java.util.List;

public class Main {
    record Chat(String name, int server, int phone) {       // the last number on the server and on the phone
        int missed() {
            return server - phone;
        }
    }

    public static void main(String[] args) {
        final int PAGE = 30;
        List<Chat> chats = new ArrayList<>();
        for (int n = 1; n <= 40; n++) {
            int last = 120 + 35 * n;
            int missed = n <= 20 ? 0 : n <= 30 ? 3 : 400;
            chats.add(new Chat("chat" + n, last, last - missed));
        }

        List<Chat> changed = chats.stream().filter(c -> c.missed() > 0).toList();
        int everything = changed.stream().mapToInt(Chat::missed).sum();
        int first = changed.stream().mapToInt(c -> Math.min(PAGE, c.missed())).sum();
        System.out.println(chats.size() + " chats, " + changed.size() + " of them have news");
        System.out.printf("everything that was missed: %,d messages%n", everything);
        System.out.println("last page of each changed chat: " + first + " messages");
        Chat c = chats.get(39);
        System.out.printf("%s: phone has up to %d, server has up to %d%n", c.name(), c.phone(), c.server());
        System.out.printf("  load %d to %d now, and remember the hole %d to %d%n", c.server() - PAGE + 1, c.server(), c.phone() + 1, c.server() - PAGE);
    }
}
