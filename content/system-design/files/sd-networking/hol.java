// 1.2 Networking that changes designs
// Program "hol" in Java, from the Brainy Bytes System Design subject.
// Run it with java hol.java (Java 21 or newer).

// One lost packet. Packets of three files are mixed on the wire: h1 c1 j1 h2 c2 j2 ...
// Packet h1 is lost, and its second copy arrives some moments later. When can each file be read?
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static final int DELAY = 10;
    static final List<String> WIRE = List.of("h1", "c1", "j1", "h2", "c2", "j2", "h3", "c3", "j3");
    static final Map<String, Integer> ARRIVE = new HashMap<>();

    static int readyTcp(String file) {
        // TCP hands bytes over strictly in order, so a packet waits for every earlier packet
        int soFar = 0, ready = 0;
        for (String packet : WIRE) {
            soFar = Math.max(soFar, ARRIVE.get(packet));
            if (packet.startsWith(file)) ready = soFar;
        }
        return ready;
    }

    static int readyQuic(String file) {
        // QUIC keeps each stream in order on its own
        int ready = 0;
        for (String packet : WIRE) {
            if (packet.startsWith(file)) ready = Math.max(ready, ARRIVE.get(packet));
        }
        return ready;
    }

    public static void main(String[] args) {
        for (int i = 0; i < WIRE.size(); i++) ARRIVE.put(WIRE.get(i), i + 1);
        ARRIVE.put("h1", 1 + DELAY);                        // lost, sent again

        for (String name : List.of("HTML", "CSS", "JS")) {
            String file = name.substring(0, 1).toLowerCase();
            System.out.printf("%-4s HTTP/2 over TCP ready at %d,  HTTP/3 over QUIC ready at %d%n", name, readyTcp(file), readyQuic(file));
        }
    }
}
