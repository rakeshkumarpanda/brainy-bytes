// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "storm" in Java, from the Brainy Bytes System Design subject.
// Run it with java storm.java (Java 21 or newer).

// A gateway with 60,000 open lines stops. How many clients knock in each second?
import java.util.Arrays;
import java.util.Random;

public class Main {
    static final int CLIENTS = 60_000;
    static final Random random = new Random(7);

    static int worstSecond(int spread) {                // each client waits a random time before it comes back
        int[] seconds = new int[spread];
        for (int i = 0; i < CLIENTS; i++) {
            seconds[(int) (random.nextDouble() * spread)]++;
        }
        return Arrays.stream(seconds).max().getAsInt();
    }

    public static void main(String[] args) {
        System.out.printf("all at once:       %,d in the first second%n", CLIENTS);
        for (int spread : new int[] {5, 30, 120}) {
            System.out.printf("spread over %3d s: %,6d in the worst second, on average %,d%n", spread, worstSecond(spread), CLIENTS / spread);
        }
        int logins = 2_000;                             // what the login service can take in a second
        System.out.println("time the login service needs in any case: " + CLIENTS / logins + " s");
    }
}
