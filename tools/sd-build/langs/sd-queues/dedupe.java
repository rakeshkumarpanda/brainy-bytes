//@note With JDBC a transaction begins with setAutoCommit(false) and ends with commit or rollback. The text and the table say two_steps, and in Java the method has the name twoSteps.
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
        //@ The dangerous kind of work: it adds, so twice is wrong.
        try (var add = db.prepareStatement("UPDATE account SET rupees = rupees + ? WHERE name = 'asha'")) {
            add.setInt(1, rupees);
            add.executeUpdate();
        }
    }

    static boolean isNew(String id) throws SQLException {
        //@ Write the id down. If it is already there, nothing is inserted and executeUpdate gives 0.
        try (var note = db.prepareStatement("INSERT INTO handled VALUES (?) ON CONFLICT DO NOTHING")) {
            note.setString(1, id);
            return note.executeUpdate() == 1;
        }
    }

    static void naive(String id, int rupees, boolean crash) throws SQLException, Crash {
        //@ No protection at all.
        pay(rupees);
        if (crash) throw new Crash();
    }

    static void twoSteps(String id, int rupees, boolean crash) throws SQLException, Crash {
        boolean fresh = isNew(id);
        //@ The crash falls between the note and the work.
        if (crash) throw new Crash();            // the note is saved, the work is not
        if (fresh) pay(rupees);
    }

    static void oneTransaction(String id, int rupees, boolean crash) throws SQLException, Crash {
        //@ One transaction around both steps.
        db.setAutoCommit(false);                 // the note and the work are saved together or not at all
        try {
            if (isNew(id)) pay(rupees);
            if (crash) throw new Crash();
            db.commit();
        } catch (SQLException | Crash e) {
            //@ A crash in here takes back both the money and the note.
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
    }

    static int deliver(Handler handler, boolean... crashes) throws SQLException {
        run("TRUNCATE account, handled");
        run("INSERT INTO account VALUES ('asha', 0)");
        //@ Each entry of the list is one delivery of the same message.
        for (boolean crash : crashes) {
            try {
                handler.handle("msg-7", 500, crash);
            //@ The queue got no ack and will deliver again.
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
