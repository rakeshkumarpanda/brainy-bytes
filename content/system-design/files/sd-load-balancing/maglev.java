// 2.1 Load balancers, proxies and gateways
// Program "maglev" in Java, from the Brainy Bytes System Design subject.
// Run it with java maglev.java (Java 21 or newer).

// The Maglev lookup table, with the small example of the paper: 3 backends, 7 slots.
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final int M = 7;

    record Backend(String name, int offset, int skip) {
        int slot(int wish) {
            return (offset + wish * skip) % M;
        }
    }

    static String[] build(List<Backend> backends) {
        String[] table = new String[M];
        int[] next = new int[backends.size()];              // how far each backend is in its wish list
        int filled = 0;
        while (true) {
            for (int i = 0; i < next.length; i++) {         // they take turns
                Backend b = backends.get(i);
                while (table[b.slot(next[i])] != null) {    // already taken, go to the next wish
                    next[i]++;
                }
                table[b.slot(next[i])] = b.name();
                next[i]++;
                filled++;
                if (filled == M) return table;
            }
        }
    }

    static void show(String title, String[] cells) {
        StringBuilder line = new StringBuilder(title);
        for (String cell : cells) line.append(String.format(" %3s", cell));
        System.out.println(line);
    }

    public static void main(String[] args) {
        Backend b0 = new Backend("B0", 3, 4), b1 = new Backend("B1", 0, 2), b2 = new Backend("B2", 3, 1);
        String[] numbers = new String[M];
        for (int i = 0; i < M; i++) numbers[i] = String.valueOf(i);

        for (Backend b : List.of(b0, b1, b2)) {
            List<Integer> wishes = new ArrayList<>();
            for (int j = 0; j < M; j++) wishes.add(b.slot(j));
            System.out.println(b.name() + " wants the slots " + wishes);
        }
        String[] full = build(List.of(b0, b1, b2));
        String[] less = build(List.of(b0, b2));
        show("slot        ", numbers);
        show("all three   ", full);
        show("without B1  ", less);
        int changed = 0;
        for (int i = 0; i < M; i++) {
            if (!full[i].equals(less[i]) && !full[i].equals("B1")) changed++;
        }
        System.out.println("changed although B1 was not there: " + changed);
    }
}
