// 8.7 Design payments, a wallet and a stock exchange
// Program "replay" in Java, from the Brainy Bytes System Design subject.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" replay.java (Java 21 or newer).

// The same orders in the same sequence give the same exchange. In another sequence they give another one.
import com.google.gson.Gson;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.TreeMap;

public class Main {
    record Order(String who, int shares) {}

    static class State {
        TreeMap<String, Integer> money = new TreeMap<>();
        int stock = 10;
    }

    static final Gson GSON = new Gson();

    static String engine(List<Order> log) {
        return engine(log, GSON.toJson(new State()));
    }

    static String engine(List<Order> log, String start) {
        State state = GSON.fromJson(start, State.class);         // begin empty, or from a saved snapshot
        for (Order order : log) {                                // one after the other: no clock, no dice, no threads
            int n = Math.min(order.shares(), state.stock);
            state.stock -= n;
            state.money.merge(order.who(), -n * 100, Integer::sum);
        }
        return GSON.toJson(state).replace(":", ": ").replace(",", ", ");
    }

    static String mark(String state) throws NoSuchAlgorithmException {
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(state.getBytes(StandardCharsets.UTF_8));
        return HexFormat.of().formatHex(hash, 0, 4);
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        var log = List.of(new Order("Asha", 6), new Order("Bela", 6), new Order("Chen", 2));   // the sequencer has given them the numbers 1, 2 and 3
        String first = engine(log), second = engine(log);
        System.out.println("first copy  " + mark(first) + " " + first);
        System.out.println("second copy " + mark(second) + " " + second);
        String other = engine(List.of(log.get(1), log.get(0), log.get(2)));
        System.out.println("other order " + mark(other) + " " + other);

        String snapshot = engine(log.subList(0, 2));             // saved after order 2, then the machine died
        String again = engine(log.subList(2, 3), snapshot);      // a new machine loads it and replays the rest
        System.out.println("after the crash " + mark(again) + " the same as before: " + again.equals(first));
    }
}
