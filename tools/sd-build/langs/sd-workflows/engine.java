//@note Each worker is this same program, started again as a new process with ProcessBuilder. A step says which type its result has, so that Gson can read the result back from the journal.
// A small engine for durable execution on Postgres. Workers die, the trip goes on.
import com.google.gson.Gson;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;

public class Main {
    static class Asleep extends Exception {}

    static class OtherStory extends Exception {
        OtherStory(String what) { super(what); }
    }

    interface Work<T> {
        T run(String key) throws SQLException;
    }

    static final Gson JSON = new Gson();
    static Connection db;

    /** Runs a query and gives the rows as lists of values. */
    static List<List<Object>> query(String sql, Object... values) throws SQLException {
        List<List<Object>> rows = new ArrayList<>();
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setObject(i + 1, values[i]);
            if (!statement.execute()) return rows;             // the statement was not a question
            try (var row = statement.getResultSet()) {
                while (row.next()) {
                    List<Object> one = new ArrayList<>();
                    for (int c = 1; c <= row.getMetaData().getColumnCount(); c++) one.add(row.getObject(c));
                    rows.add(one);
                }
            }
        }
        return rows;
    }

    /** Every result goes into the journal. A new run reads what is there and does only what is missing. */
    static class Flow {
        final String name;
        int nr = 0;

        Flow(String name) {
            this.name = name;
        }

        //@ The heart of the engine.
        <T> T step(String what, Class<T> type, Work<T> work) throws SQLException, OtherStory {
            nr++;
            var rows = query("SELECT what, result FROM journal WHERE flow = ? AND nr = ?", name, nr);
            if (!rows.isEmpty()) {
                var row = rows.getFirst();
                //@ The journal and the program must tell the same story.
                if (!row.get(0).equals(what)) {
                    throw new OtherStory("step " + nr + " was '" + row.get(0) + "' in the journal, the code says '" + what + "'");
                }
                T known = JSON.fromJson(row.get(1).toString(), type);
                System.out.printf("  %-12s from the journal: %s%n", what, known);
                return known;
            }
            //@ The key is made from the flow and the number of the step, so it is the same in every run.
            T result = work.run(name + "/" + nr);               // the key for the other company
            if (what.equals(System.getenv("CRASH_AT"))) {
                System.out.printf("  %-12s done, and the worker dies%n", what);
                //@ The worst moment: booked, and not noted.
                Runtime.getRuntime().halt(1);
            }
            query("INSERT INTO journal VALUES (?, ?, ?, ?::jsonb)", name, nr, what, JSON.toJson(result));
            System.out.printf("  %-12s done now: %s%n", what, result);
            return result;
        }

        void sleep(int seconds) throws SQLException, OtherStory, Asleep {
            long wake = step("timer", Long.class, key -> Math.round(System.currentTimeMillis() / 1000.0 + seconds));
            //@ No process waits. The trip exists only as rows until the timer rings.
            if (System.currentTimeMillis() / 1000.0 < wake) throw new Asleep();
        }
    }

    /** Another company. It knows idempotency keys, as every good one does. */
    static Work<Integer> company(String what, int rupees) {
        return key -> {
            //@ The other company recognises the key.
            query("INSERT INTO booking VALUES (?, ?, ?) ON CONFLICT DO NOTHING", key, what, rupees);
            return (Integer) query("SELECT rupees FROM booking WHERE key = ?", key).getFirst().getFirst();
        };
    }

    static String trip(Flow flow, boolean newCode) throws SQLException, OtherStory, Asleep {
        //@ A random number must be the same in the replay, so it goes through the journal.
        int code = flow.step("code", Integer.class, key -> ThreadLocalRandom.current().nextInt(1000, 10_000));   // chance only inside a step
        if (newCode) flow.step("insurance", Integer.class, company("insurance", 300));
        int price = flow.step("flight", Integer.class, company("flight", 5200))
            + flow.step("hotel", Integer.class, company("hotel", 3100));
        //@ Two seconds here. For the engine there is no difference.
        flow.sleep(2);                                          // in real life: three days before the trip
        flow.step("reminder", String.class, key -> "trip " + code + ", " + price + " rupees");
        return "finished";
    }

    static void work(String how) throws SQLException {
        try {
            System.out.println("  result: " + trip(new Flow("trip-7"), how.equals("new")));
        } catch (Asleep e) {
            System.out.println("  nothing to do until the timer rings, the worker ends");
        } catch (OtherStory e) {
            System.out.println("  stopped: " + e.getMessage());
        }
    }

    static void worker(String title, String how, Map<String, String> env) throws Exception {
        System.out.println(title);
        var myself = ProcessHandle.current().info();
        List<String> command = new ArrayList<>(List.of(myself.command().orElseThrow()));
        command.addAll(List.of(myself.arguments().orElseThrow()));
        command.add(how);
        //@ Each worker is a new process with an empty memory.
        var process = new ProcessBuilder(command).inheritIO();
        process.environment().putAll(env);
        process.start().waitFor();
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        if (args.length > 0) {
            work(args[0]);
            return;
        }
        query("CREATE TABLE journal (flow text, nr int, what text, result jsonb, PRIMARY KEY (flow, nr))");
        query("CREATE TABLE booking (key text PRIMARY KEY, what text, rupees int)");
        worker("worker 1", "old", Map.of("CRASH_AT", "hotel"));
        worker("worker 2", "old", Map.of());
        Thread.sleep(3000);
        worker("worker 3, with changed code", "new", Map.of());
        worker("worker 4", "old", Map.of());
        System.out.println("bookings: " + query("SELECT what, rupees FROM booking ORDER BY key"));
        db.close();
    }
}
