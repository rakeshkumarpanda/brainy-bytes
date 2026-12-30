// Changing a database login while three copies of a service keep working. The two logins share the same rights.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.List;
import java.util.stream.Stream;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static void execute(Connection c, String sql) throws SQLException {
        try (var statement = c.createStatement()) {
            statement.execute(sql);
        }
    }

    static int number(Connection c, String sql) throws SQLException {
        try (var statement = c.createStatement(); var row = statement.executeQuery(sql)) {
            row.next();
            return row.getInt(1);
        }
    }

    static Connection connectAs(String user) throws SQLException {
        //@ The test server asks for no password, but it does refuse a login that is not allowed.
        return DriverManager.getConnection(URL.replace("user=postgres", "user=" + user));
    }

    static void loginAllowed(Connection admin, String name, boolean yes) throws SQLException {
        //@ In place of a new password we allow or forbid the login. The effect is the same.
        execute(admin, "ALTER ROLE " + name + (yes ? " LOGIN" : " NOLOGIN"));
    }

    /** The place that hands out the secret. */
    static class Store {
        String user = "shop_a";
    }

    static class Copy {
        final Store store;
        String user;

        Copy(Store store) {
            this.store = store;
            reload();
        }

        final void reload() {
            user = store.user;                                           // read the secret again
        }

        boolean works() {
            try (var c = connectAs(user)) {
                return number(c, "SELECT count(*) FROM orders") == 2;
            } catch (SQLException e) {
                return false;
            }
        }
    }

    static long failures(List<Copy> copies) {
        return copies.stream().filter(c -> !c.works()).count();
    }

    static long change(Connection admin, boolean overlap) throws SQLException {
        loginAllowed(admin, "shop_a", true);
        loginAllowed(admin, "shop_b", false);
        var store = new Store();
        var copies = Stream.generate(() -> new Copy(store)).limit(3).toList();
        long failed = 0;
        //@ The new one is made valid first.
        loginAllowed(admin, "shop_b", true);                             // 1. the new login works
        store.user = "shop_b";                                           // 2. the store hands it out
        //@ In a hurry: the old one ends before the copies have looked.
        if (!overlap) loginAllowed(admin, "shop_a", false);
        //@ The copies notice at different times.
        for (var copy : copies) {                                        // 3. the copies notice one after another
            failed += failures(copies);
            copy.reload();
        }
        //@ With patience: it ends when nobody uses it.
        if (overlap) loginAllowed(admin, "shop_a", false);               // 4. only now the old login ends
        return failed + failures(copies);
    }

    public static void main(String[] args) throws SQLException {
        try (var admin = DriverManager.getConnection(URL)) {
            execute(admin, "CREATE TABLE orders (id int); INSERT INTO orders VALUES (1), (2)");
            //@ The rights belong to a role that nobody can log in with.
            execute(admin, "CREATE ROLE shop_rights NOLOGIN; GRANT SELECT ON orders TO shop_rights");
            for (String name : List.of("shop_a", "shop_b")) {
                //@ Two logins get the same rights through it.
                execute(admin, "CREATE ROLE " + name + " NOLOGIN IN ROLE shop_rights");
            }

            System.out.println("old login ends at once:      failed requests: " + change(admin, false) + " of 12");
            System.out.println("old login ends when unused:  failed requests: " + change(admin, true) + " of 12");

            loginAllowed(admin, "shop_a", true);
            var old = connectAs("shop_a");
            loginAllowed(admin, "shop_a", false);
            //@ A login check happens only at the start of a connection.
            System.out.println("a connection that was open before still reads: " + number(old, "SELECT count(*) FROM orders") + " orders");
            //@ The administrator ends what is still open and waits up to 5 seconds for each.
            int ended = number(admin, "SELECT count(pg_terminate_backend(pid, 5000)) FROM pg_stat_activity WHERE usename = 'shop_a'");
            System.out.println("connections ended by the administrator: " + ended);
            try {
                number(old, "SELECT 1");
                System.out.println("the old connection still works");
            } catch (SQLException e) {
                System.out.println("now the old connection is closed, too");
            }
            execute(admin, "DROP OWNED BY shop_rights; DROP ROLE shop_a, shop_b, shop_rights");
        }
    }
}
