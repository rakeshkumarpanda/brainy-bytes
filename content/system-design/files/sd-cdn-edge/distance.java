// 2.3 CDNs and the edge
// Program "distance" in Java, from the Brainy Bytes System Design subject.
// Run it with java distance.java (Java 21 or newer).

// The least time that light in a glass fibre needs, there and back. Nothing can beat these numbers.
import java.util.List;

public class Main {
    record Place(String name, int km) {}

    public static void main(String[] args) {
        double kmPerMs = 200;                // light in glass travels about 200,000 km in a second
        int roundTrips = 3;                  // TCP, TLS 1.3 and the request itself

        for (Place place : List.of(new Place("same city", 50), new Place("next country", 800),
                new Place("across an ocean", 6000), new Place("other side of the world", 17000))) {
            double rtt = 2 * place.km() / kmPerMs;
            System.out.printf("%-24s %,6d km   round trip %6.1f ms   first byte %6.1f ms%n", place.name(), place.km(), rtt, rtt * roundTrips);
        }
    }
}
