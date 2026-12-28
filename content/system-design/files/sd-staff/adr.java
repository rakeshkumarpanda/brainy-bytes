// 8.15 Staff level design
// Program "adr" in Java, from the Brainy Bytes System Design subject.
// Run it with java adr.java (Java 21 or newer).

// Small check for a folder of decision records, to run on every change. The records are shortened to what the check needs.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;

public class Main {
    /** replaces is 0 if the decision is not a new version of another one. */
    record Decision(int no, String title, String status, int replaces, boolean badNews) {}

    static final List<Decision> RECORDS = List.of(
            new Decision(1, "Use PostgreSQL for orders", "accepted", 0, true),
            new Decision(2, "Send mails from the web server", "superseded", 0, true),
            new Decision(3, "Send mails through a queue", "accepted", 2, true),
            new Decision(4, "Keep sessions in Redis", "accepted", 0, false),
            new Decision(6, "One repository for all services", "accepted", 1, true));

    static List<String> problems(List<Decision> records) {
        var byNo = new HashMap<Integer, Decision>();
        for (var r : records) byNo.put(r.no(), r);
        var found = new ArrayList<String>();
        for (int want = 1; want <= records.size(); want++) {
            if (!byNo.containsKey(want)) found.add(want + ": the number is missing. Was a record deleted?");
        }
        for (var r : records) {
            if (!r.badNews()) found.add(r.no() + ": only good consequences are listed");
            var old = byNo.get(r.replaces());
            if (old != null && !old.status().equals("superseded")) {
                found.add(r.no() + " replaces " + old.no() + ", but " + old.no() + " still says " + old.status());
            }
        }
        return found;
    }

    public static void main(String[] args) {
        for (String line : problems(RECORDS)) System.out.println(line);
        var valid = RECORDS.stream().filter(r -> r.status().equals("accepted")).map(Decision::title).toList();
        System.out.println(valid.size() + " decisions claim to be valid today");
    }
}
