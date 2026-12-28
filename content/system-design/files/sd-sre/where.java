// 7.2 SLOs, incidents and postmortems
// Program "where" in Java, from the Brainy Bytes System Design subject.
// Run it with java where.java (Java 21 or newer).

// One minute of a shop, seen from two places. The app server crashed for a part of it.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Main {
    enum Result { OK, SLOW, ERROR, REFUSED }          // REFUSED: nobody was there to answer

    static boolean isUp(Result r) {
        return r != Result.ERROR && r != Result.REFUSED;
    }

    static String share(long good, int total) {
        return String.format("%.2f percent of %d", 100.0 * good / total, total);
    }

    public static void main(String[] args) {
        List<Result> requests = new ArrayList<>();
        requests.addAll(Collections.nCopies(940, Result.OK));
        requests.addAll(Collections.nCopies(20, Result.SLOW));
        requests.addAll(Collections.nCopies(10, Result.ERROR));
        requests.addAll(Collections.nCopies(30, Result.REFUSED));

        // a dead program writes no log
        List<Result> seenByApp = requests.stream().filter(r -> r != Result.REFUSED).toList();
        List<Result> seenByBalancer = requests;       // it saw everybody who came to the door

        System.out.println("availability, app log      : "
                + share(seenByApp.stream().filter(Main::isUp).count(), seenByApp.size()));
        System.out.println("availability, load balancer: "
                + share(seenByBalancer.stream().filter(Main::isUp).count(), seenByBalancer.size()));
        System.out.println("good means answered AND quick: "
                + share(Collections.frequency(requests, Result.OK), requests.size()));
    }
}
