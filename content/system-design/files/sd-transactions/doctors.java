// 4.5 Isolation anomalies and distributed transactions
// Program "doctors" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" doctors.java (Java 21 or newer).

// At least one doctor must be on call. Two doctors go home at the same moment.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import org.postgresql.util.PSQLException;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static void run(Connection c, String sql) throws SQLException {
        try (var s = c.createStatement()) {
            s.execute(sql);
        }
    }

    static void begin(Connection c, String level) throws SQLException {
        run(c, "BEGIN ISOLATION LEVEL " + level);
    }

    /** The last lines of the program. Returns false if the database refuses. */
    static boolean goHome(Connection c, String name) throws SQLException {
        try (var s = c.prepareStatement("UPDATE doctor SET on_call = false WHERE name = ?")) {
            s.setString(1, name);
            s.executeUpdate();
            run(c, "COMMIT");
            System.out.println("   " + name + " goes home, COMMIT ok");
            return true;
        } catch (PSQLException e) {
            if (!"40001".equals(e.getSQLState())) throw e;
            run(c, "ROLLBACK");
            System.out.println("   " + name + ": ERROR " + e.getSQLState() + ": " + e.getServerErrorMessage().getMessage());
            return false;
        }
    }

    static int howMany(Connection c, String name) throws SQLException {
        try (var s = c.createStatement(); var rows = s.executeQuery("SELECT count(*) FROM doctor WHERE on_call")) {
            rows.next();
            System.out.println("   " + name + " counts " + rows.getInt(1) + " doctors on call");
            return rows.getInt(1);
        }
    }

    static void night(Connection db, String level) throws SQLException {
        run(db, "DROP TABLE IF EXISTS doctor");
        run(db, "CREATE TABLE doctor (name text PRIMARY KEY, on_call boolean)");
        run(db, "INSERT INTO doctor VALUES ('Asha', true), ('Bilal', true)");
        System.out.println(level);
        try (var asha = DriverManager.getConnection(URL); var bilal = DriverManager.getConnection(URL)) {
            begin(asha, level);
            begin(bilal, level);
            if (howMany(asha, "Asha") >= 2 && howMany(bilal, "Bilal") >= 2) {
                goHome(asha, "Asha");
                if (!goHome(bilal, "Bilal")) {
                    begin(bilal, level);                   // try again from the start, with a fresh look
                    if (howMany(bilal, "Bilal") < 2) {
                        System.out.println("   Bilal stays");
                        run(bilal, "COMMIT");
                    }
                }
            }
        }
        try (var s = db.createStatement();
             var left = s.executeQuery("SELECT coalesce(string_agg(name, ', '), 'NOBODY') FROM doctor WHERE on_call")) {
            left.next();
            System.out.println("   on call tonight: " + left.getString(1));
        }
    }

    public static void main(String[] args) throws SQLException {
        try (var db = DriverManager.getConnection(URL)) {
            night(db, "REPEATABLE READ");
            night(db, "SERIALIZABLE");
        }
    }
}
