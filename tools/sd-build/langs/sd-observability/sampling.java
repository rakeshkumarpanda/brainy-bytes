//@varies The random numbers are others than those of Python, so the counts differ a little. The conclusions are the same, the head rule loses nearly all failures and the tail rule keeps every one.
// 200,000 made up requests. 0.1 percent fail and 0.5 percent are slow. Which ones do we still have tomorrow?
import java.math.BigInteger;
import java.util.List;
import java.util.Random;
import java.util.function.Predicate;
import java.util.stream.Stream;

public class Main {
    enum Kind { FAILED, SLOW, NORMAL }
    record Request(Kind kind, BigInteger traceId) {}

    static boolean oneOfHundred(BigInteger traceId) {
        return traceId.mod(BigInteger.valueOf(100)).signum() == 0;
    }

    //@ Everybody who sees this id comes to the same decision.
    static boolean head(Request r) {
        return oneOfHundred(r.traceId());                                 // decided from the id alone
    }

    //@ It may look at the kind, because it waits for the end.
    static boolean tail(Request r) {
        return r.kind() != Kind.NORMAL || oneOfHundred(r.traceId());      // everything strange, and 1 of 100 of the rest
    }

    static long count(List<Request> requests, Kind kind) {
        return requests.stream().filter(r -> r.kind() == kind).count();
    }

    static List<Request> show(String name, List<Request> requests, Predicate<Request> rule) {
        var kept = requests.stream().filter(rule).toList();
        var row = Stream.of(Kind.values()).map(k -> count(kept, k) + "/" + count(requests, k)).toList();
        System.out.printf("%s  %,6d  %9s  %9s  %12s   %.1f%%%n",
            name, kept.size(), row.get(0), row.get(1), row.get(2), 100.0 * kept.size() / requests.size());
        return kept;
    }

    public static void main(String[] args) {
        var rng = new Random(7);
        var requests = Stream.generate(() -> {
            double luck = rng.nextDouble();
            Kind kind = luck < 0.001 ? Kind.FAILED : luck < 0.006 ? Kind.SLOW : Kind.NORMAL;
            //@ The trace id, known from the beginning. The kind of the request is only known at its end.
            return new Request(kind, new BigInteger(128, rng));           // the kind is known only at the end, the id at the start
        }).limit(200_000).toList();

        System.out.println("rule   kept   of failed   of slow   of normal   share of all");
        show("head", requests, Main::head);
        var kept = show("tail", requests, Main::tail);

        double bad = count(kept, Kind.FAILED);
        System.out.printf("counted naively, %.1f%% of the kept traces failed%n", 100 * bad / kept.size());
        //@ Each normal trace that we kept stands for 100 of its kind.
        double share = bad / (bad + count(kept, Kind.SLOW) + 100 * count(kept, Kind.NORMAL));
        System.out.printf("each normal one stands for 100, so the estimate is %.2f%%%n", 100 * share);
    }
}
