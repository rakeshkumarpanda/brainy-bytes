//@note Two JDBC connections stand for the two servers. An INSERT with RETURNING gives rows like a SELECT, so it runs with executeQuery, and next() is false for the loser.
// Two servers throw the same code at the same moment. First without a rule in the database, then with one.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.List;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    //@ If the code is taken, do nothing. RETURNING gives a row only to the winner.
    static final String CLAIM = "INSERT INTO link VALUES (?, ?, ?) ON CONFLICT (code) DO NOTHING RETURNING code";

    record Claim(String code, int tries) {}

    static void run(Connection db, String sql) throws SQLException {
        try (var s = db.createStatement()) {
            s.execute(sql);
        }
    }

    //@ The look that seems so careful.
    static boolean isFree(Connection db, String code) throws SQLException {
        try (var look = db.prepareStatement("SELECT 1 FROM link WHERE code = ?")) {
            look.setString(1, code);
            return !look.executeQuery().next();
        }
    }

    static Claim shorten(Connection db, List<String> codes, String target, String owner) throws SQLException {
        try (var claim = db.prepareStatement(CLAIM)) {
            int tries = 0;
            //@ Whoever got no row takes the next code and tries again.
            for (String code : codes) {
                tries++;
                claim.setString(1, code);
                claim.setString(2, target);
                claim.setString(3, owner);
                if (claim.executeQuery().next()) return new Claim(code, tries);
            }
        }
        throw new IllegalStateException("every code was taken");
    }

    public static void main(String[] args) throws SQLException {
        try (var one = DriverManager.getConnection(URL); var two = DriverManager.getConnection(URL); var ask = one.createStatement()) {
            run(one, "CREATE TABLE link (code text NOT NULL, target text NOT NULL, owner text NOT NULL)");
            System.out.println("look first, then write");
            //@ Both servers look before either of them writes.
            boolean freeOne = isFree(one, "aZ3kQ7x"), freeTwo = isFree(two, "aZ3kQ7x");
            System.out.println("  server 1 sees it free: " + freeOne + "   server 2 sees it free: " + freeTwo);
            run(one, "INSERT INTO link VALUES ('aZ3kQ7x', 'https://cats.example', 'asha')");
            run(two, "INSERT INTO link VALUES ('aZ3kQ7x', 'https://dogs.example', 'ben')");
            var count = ask.executeQuery("SELECT count(*) FROM link");
            count.next();
            System.out.println("  rows with this code: " + count.getInt(1));

            run(one, "TRUNCATE link");
            //@ From now on the table itself refuses a second row with the same code.
            run(one, "ALTER TABLE link ADD PRIMARY KEY (code)");
            System.out.println("write, and let the key decide");
            Claim asha = shorten(one, List.of("aZ3kQ7x"), "https://cats.example", "asha");
            System.out.println("  asha gets " + asha.code() + " " + asha.tries() + " try");
            Claim ben = shorten(two, List.of("aZ3kQ7x", "m08TfWc"), "https://dogs.example", "ben");
            System.out.println("  ben gets  " + ben.code() + " " + ben.tries() + " tries");
            var row = ask.executeQuery("SELECT code, target, owner FROM link ORDER BY owner");
            while (row.next()) {
                System.out.println("  row: " + row.getString("code") + " " + row.getString("target") + " " + row.getString("owner"));
            }
        }
    }
}
