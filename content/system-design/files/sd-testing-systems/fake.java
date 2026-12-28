// 6.9 Testing distributed systems
// Program "fake" in Java, from the Brainy Bytes System Design subject.
// Put the jar files of org.xerial:sqlite-jdbc (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" fake.java (Java 21 or newer).

// The same small test against a stand-in that we wrote ourselves, and against a real database.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Main {
    interface Store {
        void add(String email) throws SQLException;
        int count() throws SQLException;
    }

    static class FakeStore implements Store {          // quick, polite, and only as clever as we were
        private final List<String> rows = new ArrayList<>();

        public void add(String email) {
            rows.add(email);
        }

        public int count() {
            return rows.size();
        }
    }

    static class SqlStore implements Store {
        private final Connection db = DriverManager.getConnection("jdbc:sqlite::memory:");

        SqlStore() throws SQLException {
            try (var statement = db.createStatement()) {
                statement.execute("create table users (email text unique)");
            }
        }

        public void add(String email) throws SQLException {
            try (var statement = db.prepareStatement("insert into users values (?)")) {
                statement.setString(1, email);
                statement.executeUpdate();
            }
        }

        public int count() throws SQLException {
            try (var statement = db.createStatement();
                 var rows = statement.executeQuery("select count(*) from users")) {
                rows.next();
                return rows.getInt(1);
            }
        }
    }

    static String register(Store store, String email) throws SQLException {      // the code that we want to test
        store.add(email.strip());
        return "welcome";
    }

    static void check(Store store) throws SQLException {
        var results = new ArrayList<String>();
        for (String email : List.of("rao@mail.example", " lee@mail.example ", "rao@mail.example")) {
            try {
                results.add(register(store, email));
            } catch (SQLException e) {
                results.add("crashed: " + e.getMessage());
            }
        }
        System.out.println(store.getClass().getSimpleName() + "\n   " + results + "\n   " + store.count());
    }

    public static void main(String[] args) throws SQLException {
        check(new FakeStore());
        check(new SqlStore());
    }
}
