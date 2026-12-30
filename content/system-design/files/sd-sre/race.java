// 7.2 SLOs, incidents and postmortems
// Program "race" in Java, from the Brainy Bytes System Design subject.
// Run it with java race.java (Java 21 or newer).

// Two workers bring address plans to DNS, and one of them is slow. A model of the fault, not the real program.
import java.util.List;
import java.util.TreeMap;

public class Main {
    static void run(boolean checkWhenWriting) {
        var plans = new TreeMap<Integer, List<String>>();
        for (int n = 1; n <= 4; n++) {                               // plan 4 is the newest
            plans.put(n, List.of("10.0." + n + ".1", "10.0." + n + ".2"));
        }
        int active = 1;                                              // plan 1 is in use

        // The slow worker takes plan 2. It checks once that this is newer than the active one, and is held up.
        int slow = 2;
        boolean allowed = slow > active;
        System.out.println("slow worker : plan 2 is newer than plan " + active + " -> " + allowed);

        active = 4;                                                  // the quick worker brings the newest plan
        System.out.println("quick worker: plan 4 is active");

        // The slow worker goes on. Its permission is old by now.
        if (checkWhenWriting) allowed = slow > active;               // look again in the same step as the write
        if (allowed) active = slow;
        System.out.println((allowed ? "slow worker : writes plan 2" : "slow worker : plan 2 is refused")
                + " -> active plan " + active);

        for (int n : List.copyOf(plans.keySet())) {                  // the quick worker tidies up old plans
            if (n >= 4 - 1 || checkWhenWriting && n == active) continue;
            plans.remove(n);
        }
        System.out.println("clean up    : plans left " + plans.keySet());
        var addresses = plans.get(active);
        System.out.println("DNS answers : " + (addresses != null ? addresses : "nothing, the record is empty"));
    }

    public static void main(String[] args) {
        System.out.println("checked only at the start");
        run(false);
        System.out.println("checked in the moment of writing");
        run(true);
    }
}
