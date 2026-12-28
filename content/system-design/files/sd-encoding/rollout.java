// 3.4 Encoding and schema evolution
// Program "rollout" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" rollout.java (Java 21 or newer).

// Renaming a column while an old and a new version of the program are running at the same time.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import org.postgresql.util.PSQLException;

public class Main {
    interface Program {
        List<String> run(Connection db, String name) throws SQLException;
    }

    static void store(Connection db, String sql, String name) throws SQLException {
        try (var insert = db.prepareStatement(sql)) {
            insert.setString(1, name);
            insert.executeUpdate();
        }
    }

    static List<String> list(Connection db, String sql) throws SQLException {
        try (var select = db.createStatement(); var rows = select.executeQuery(sql)) {
            List<String> names = new ArrayList<>();
            while (rows.next()) names.add(rows.getString(1));
            return names;
        }
    }

    static List<String> oldProgram(Connection db, String name) throws SQLException {        // knows only the column name
        store(db, "INSERT INTO person (name) VALUES (?)", name);
        return list(db, "SELECT name FROM person ORDER BY id");
    }

    static List<String> newProgram(Connection db, String name) throws SQLException {        // knows only the column full_name
        store(db, "INSERT INTO person (full_name) VALUES (?)", name);
        return list(db, "SELECT full_name FROM person ORDER BY id");
    }

    static void attempt(Connection db, String label, Program program, String name) throws SQLException {
        try {
            System.out.println("  " + label + ": " + program.run(db, name));
        } catch (PSQLException e) {
            if (e.getServerErrorMessage() == null) throw e;         // no answer from the database
            System.out.println("  " + label + ": " + e.getServerErrorMessage().getMessage());
        }
    }

    static final String START = """
        DROP TABLE IF EXISTS person;
        CREATE TABLE person (id serial, name text);
        INSERT INTO person (name) VALUES ('Asha')""";

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var db = DriverManager.getConnection(url); var change = db.createStatement()) {
            System.out.println("rename in one step");
            change.execute(START);
            change.execute("ALTER TABLE person RENAME COLUMN name TO full_name");
            attempt(db, "old program", Main::oldProgram, "Bilal");
            attempt(db, "new program", Main::newProgram, "Chen");

            System.out.println("expand, copy, contract");
            change.execute(START);
            change.execute("ALTER TABLE person ADD COLUMN full_name text");     // expand: nobody is disturbed
            change.execute("""
                CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    NEW.full_name := coalesce(NEW.full_name, NEW.name);
                    NEW.name := coalesce(NEW.name, NEW.full_name);
                    RETURN NEW;
                END $$;
                CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();
                """);
            change.execute("UPDATE person SET full_name = name WHERE full_name IS NULL");       // copy the old rows
            attempt(db, "old program", Main::oldProgram, "Bilal");
            attempt(db, "new program", Main::newProgram, "Chen");
            attempt(db, "old program", Main::oldProgram, "Dina");
            change.execute("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name");    // contract: only when
            attempt(db, "new program", Main::newProgram, "Emil");                               // no old program is left
        }
    }
}
