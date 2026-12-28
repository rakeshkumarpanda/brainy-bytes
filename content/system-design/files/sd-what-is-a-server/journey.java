// 1.1 What happens when you open a link
// Program "journey" in Java, from the Brainy Bytes System Design subject.
// Run it with java journey.java (Java 21 or newer).

// One request, hop by hop. Change the numbers and see where the time goes.
import java.util.ArrayList;
import java.util.List;

public class Main {
    record Hop(String name, double ms, boolean network) {}

    public static void main(String[] args) {
        double rtt = 40;                 // ms for one round trip between you and the server
        boolean dnsCached = false;       // does the browser already know the address
        boolean reuse = false;           // is a connection to the server already open
        boolean cacheHit = false;        // is the answer already in the cache

        List<Hop> hops = new ArrayList<>();
        if (!dnsCached) {
            hops.add(new Hop("DNS lookup", rtt + 20, true));
        }
        if (!reuse) {
            hops.add(new Hop("TCP connect", rtt, true));
            hops.add(new Hop("TLS 1.3 handshake", rtt, true));
        }
        hops.add(new Hop("request travels out", rtt / 2, true));
        hops.add(new Hop("load balancer and app code", 6, false));
        hops.add(new Hop("cache lookup", 1, false));
        if (!cacheHit) {
            hops.add(new Hop("database query", 10, false));
        }
        hops.add(new Hop("response travels back", rtt / 2, true));

        double total = 0, network = 0;
        for (Hop hop : hops) {
            total += hop.ms();
            if (hop.network()) network += hop.ms();
            System.out.printf("%-28s %5.0f ms   running total %5.0f ms%n", hop.name(), hop.ms(), total);
        }
        System.out.printf("network share %.0f%% of %.0f ms%n", 100 * network / total, total);
    }
}
