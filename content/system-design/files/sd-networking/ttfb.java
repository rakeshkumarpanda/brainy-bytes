// 1.2 Networking that changes designs
// Program "ttfb" in Java, from the Brainy Bytes System Design subject.
// Run it with java ttfb.java (Java 21 or newer).

// Round trips before the first byte, for four protocol stacks.
// Change rtt to your own: 10 ms in one city, 80 ms across a continent, 200 ms across the world.
import java.util.List;

public class Main {
    record Stack(String name, int handshakeTrips) {}

    public static void main(String[] args) {
        int rtt = 100;            // ms
        int serverMs = 20;        // time the server spends on the request

        var stacks = List.of(
                new Stack("HTTP/2, TCP + TLS 1.2", 3),      // TCP 1, TLS 1.2 2
                new Stack("HTTP/2, TCP + TLS 1.3", 2),      // TCP 1, TLS 1.3 1
                new Stack("HTTP/3, QUIC new", 1),           // transport and TLS 1.3 together
                new Stack("HTTP/3, QUIC 0-RTT", 0));        // the request rides in the first flight
        for (Stack stack : stacks) {
            int trips = stack.handshakeTrips() + 1;         // plus the request and its reply
            System.out.printf("%-24s %d round trips -> first byte after %d ms%n", stack.name(), trips, trips * rtt + serverMs);
        }
    }
}
