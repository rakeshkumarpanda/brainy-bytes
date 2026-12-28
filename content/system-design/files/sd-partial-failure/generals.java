// 4.1 The trouble with distributed systems
// Program "generals" in Java, from the Brainy Bytes System Design subject.
// Run it with java generals.java (Java 21 or newer).

// Two generals talk through messengers who may be caught. Can any fixed number of letters make both sure?
import java.util.ArrayList;
import java.util.List;

public class Main {
    // How many letters each general has received.
    record Got(int a, int b) {}

    // Letter 1 goes from A to B, letter 2 back, and so on. The first caught letter ends the exchange.
    static Got play(int letters, int caught) {
        int a = 0, b = 0;
        for (int n = 1; n <= letters; n++) {
            if (n == caught) break;
            if (n % 2 == 1) b++;
            else a++;
        }
        return new Got(a, b);
    }

    // The rule: attack if you have received every letter that you were waiting for.
    static boolean attacksA(int letters, Got got) {
        return got.a() == letters / 2;
    }

    static boolean attacksB(int letters, Got got) {
        return got.b() == (letters + 1) / 2;
    }

    public static void main(String[] args) {
        for (int letters : new int[] {1, 2, 3, 4, 7}) {
            List<String> bad = new ArrayList<>();
            for (int caught = 1; caught <= letters; caught++) {
                Got got = play(letters, caught);
                boolean a = attacksA(letters, got), b = attacksB(letters, got);
                if (a != b) bad.add("letter " + caught + " caught: " + (a ? "A" : "B") + " attacks alone");
            }
            System.out.println(letters + " letters -> " + String.join(", ", bad));
        }
    }
}
