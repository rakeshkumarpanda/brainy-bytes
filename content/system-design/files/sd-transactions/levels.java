// 4.5 Isolation anomalies and distributed transactions
// Program "levels" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" levels.java (Java 21 or newer).

// Five accidents, played at all levels on a real Postgres. Which ones are possible, and what stops the others?
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.List;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final String[] LEVELS = {"READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"};
    static final String ASHA = "SELECT money FROM account WHERE name = 'asha'";

    interface Accident {
        boolean play(Connection a, Connection b) throws SQLException;
    }

    static void run(Connection c, String sql) throws SQLException {
        try (var s = c.createStatement()) {
            s.execute(sql);
        }
    }

    /** The first value of the first row. */
    static int number(Connection c, String sql) throws SQLException {
        try (var s = c.createStatement(); var rows = s.executeQuery(sql)) {
            rows.next();
            return rows.getInt(1);
        }
    }

    static void setMoney(Connection c, int money) throws SQLException {
        try (var s = c.prepareStatement("UPDATE account SET money = ? WHERE name = 'asha'")) {
            s.setInt(1, money);
            s.executeUpdate();
        }
    }

    static boolean dirtyRead(Connection a, Connection b) throws SQLException {
        setMoney(a, 0);
        int seen = number(b, ASHA);
        a.rollback();
        return seen == 0;
    }

    static boolean secondLook(Connection a, Connection b) throws SQLException {
        int first = number(b, ASHA);
        setMoney(a, 50);
        a.commit();
        return number(b, ASHA) != first;
    }

    static boolean phantom(Connection a, Connection b) throws SQLException {
        int first = number(b, "SELECT count(*) FROM account");
        run(a, "INSERT INTO account VALUES ('chen', 10)");
        a.commit();
        return number(b, "SELECT count(*) FROM account") != first;
    }

    static boolean lostUpdate(Connection a, Connection b) throws SQLException {
        int x = number(a, ASHA), y = number(b, ASHA);
        setMoney(a, x + 10);
        a.commit();
        setMoney(b, y + 10);
        b.commit();
        return number(a, ASHA) != 120;
    }

    /** Rule: both accounts together never below 0. Each one checks the sum and then takes 150 from its own account. */
    static boolean writeSkew(Connection a, Connection b) throws SQLException {
        String total = "SELECT sum(money) FROM account";
        boolean fineA = number(a, total) >= 150, fineB = number(b, total) >= 150;
        if (fineA) run(a, "UPDATE account SET money = money - 150 WHERE name = 'asha'");
        if (fineB) run(b, "UPDATE account SET money = money - 150 WHERE name = 'bilal'");
        a.commit();
        b.commit();
        return number(a, total) < 0;
    }

    static String result(Accident accident, String level) throws SQLException {
        try (var a = DriverManager.getConnection(URL); var b = DriverManager.getConnection(URL)) {
            for (Connection c : new Connection[] {a, b}) {
                run(c, "SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level);
                c.setAutoCommit(false);
            }
            return accident.play(a, b) ? "happens" : "no";
        } catch (SQLException e) {
            if ("40001".equals(e.getSQLState())) return "refused";
            throw e;
        }
    }

    public static void main(String[] args) throws SQLException {
        List<Accident> accidents = List.of(Main::dirtyRead, Main::secondLook, Main::phantom, Main::lostUpdate, Main::writeSkew);
        System.out.printf("%17s%13s%13s%13s%13s%13s%n", "", "dirty_read", "second_look", "phantom", "lost_update", "write_skew");
        try (var setup = DriverManager.getConnection(URL)) {
            for (String level : LEVELS) {
                System.out.printf("%-17s", level);
                for (Accident accident : accidents) {
                    run(setup, "DROP TABLE IF EXISTS account");
                    run(setup, "CREATE TABLE account (name text PRIMARY KEY, money int)");
                    run(setup, "INSERT INTO account VALUES ('asha', 100), ('bilal', 100)");
                    System.out.printf("%13s", result(accident, level));
                }
                System.out.println();
            }
        }
    }
}
