// 2.5 Queues and async work
// Program "dedupe" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" dedupe.java (Java 21 or newer).

// The same message arrives twice. Three ways to handle it, on a real Postgres.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Main {
    static Connection db;

    static class Crash extends Exception {}

    interface Handler {
        void handle(String id, int rupees, boolean crash) throws SQLException, Crash;
    }

    static void run(String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static void pay(int rupees) throws SQLException {
        try (var add = db.prepareStatement("UPDATE account SET rupees = rupees + ? WHERE name = 'asha'")) {
            add.setInt(1, rupees);
            add.executeUpdate();
        }
    }

    static boolean isNew(String id) throws SQLException {
        try (var note = db.prepareStatement("INSERT INTO handled VALUES (?) ON CONFLICT DO NOTHING")) {
            note.setString(1, id);
            return note.executeUpdate() == 1;
        }
    }

    static void naive(String id, int rupees, boolean crash) throws SQLException, Crash {
        pay(rupees);
        if (crash) throw new Crash();
    }

    static void twoSteps(String id, int rupees, boolean crash) throws SQLException, Crash {
        boolean fresh = isNew(id);
        if (crash) throw new Crash();            // the note is saved, the work is not
        if (fresh) pay(rupees);
    }

    static void oneTransaction(String id, int rupees, boolean crash) throws SQLException, Crash {
        db.setAutoCommit(false);                 // the note and the work are saved together or not at all
        try {
            if (isNew(id)) pay(rupees);
            if (crash) throw new Crash();
            db.commit();
        } catch (SQLException | Crash e) {
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
    }

    static int deliver(Handler handler, boolean... crashes) throws SQLException {
        run("TRUNCATE account, handled");
        run("INSERT INTO account VALUES ('asha', 0)");
        for (boolean crash : crashes) {
            try {
                handler.handle("msg-7", 500, crash);
            } catch (Crash e) {
                // no ack, so the queue delivers the message again
            }
        }
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT rupees FROM account")) {
            row.next();
            return row.getInt("rupees");
        }
    }

    static void report(String name, Handler handler) throws SQLException {
        System.out.printf("%-18s %8d %19d%n", name, deliver(handler, false, false), deliver(handler, true, false));
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        run("CREATE TABLE account (name text PRIMARY KEY, rupees int)");
        run("CREATE TABLE handled (message_id text PRIMARY KEY)");
        System.out.println("asha should get 500 rupees");
        System.out.println("handler            delivered twice   crash, then again");
        report("naive", Main::naive);
        report("two_steps", Main::twoSteps);
        report("one_transaction", Main::oneTransaction);
        db.close();
    }
}
