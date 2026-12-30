// 2.5 Queues and async work
// Program "backoff" in Java, from the Brainy Bytes System Design subject.
// Run it with java backoff.java (Java 21 or newer).

// How long to wait before the next try: fixed, doubled, and doubled with full jitter.
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

public class Main {
    static final int BASE = 2, CAP = 60;              // seconds

    static int doubled(int attempt) {
        return Math.min(CAP, BASE * (1 << attempt));      // 1 << n is 2 to the power of n
    }

    public static void main(String[] args) {
        Random random = new Random(29);
        System.out.println("try   doubled wait   three messages with full jitter");
        for (int attempt = 0; attempt < 7; attempt++) {
            List<String> waits = new ArrayList<>();
            for (int message = 0; message < 3; message++) {
                waits.add(String.format("%.1f", random.nextDouble() * doubled(attempt)));
            }
            System.out.printf("%3d   %6d s        %s%n", attempt + 1, doubled(attempt), waits);
        }
    }
}
