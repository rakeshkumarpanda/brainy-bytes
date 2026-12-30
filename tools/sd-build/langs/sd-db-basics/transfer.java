//@note The text speaks of the with block of Python. Java has no such block for transactions. The method inTransaction does its work: it switches autocommit off, commits at the end and rolls back when an exception passes.
// Move 500 rupees from Asha to Bilal while the program fails in the middle, without and with a transaction.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.Map;
import java.util.TreeMap;
import org.postgresql.util.PSQLException;

public class Main {
    interface Work {
        void run() throws SQLException;
    }

    static Connection db, other;

    static void run(String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static void fill() throws SQLException {
        run("DELETE FROM account");
        run("INSERT INTO account VALUES ('Asha', 2000), ('Bilal', 300)");
    }

    static void show(String label) throws SQLException {
        Map<String, Integer> balances = new TreeMap<>();
        int total = 0;
        try (var statement = other.createStatement(); var rows = statement.executeQuery("SELECT owner, balance FROM account")) {
            while (rows.next()) {
                balances.put(rows.getString("owner"), rows.getInt("balance"));
                total += rows.getInt("balance");
            }
        }
        System.out.printf("  %-32s %s  total %d%n", label, balances, total);
    }

    static void add(String owner, int amount) throws SQLException {
        try (var change = db.prepareStatement("UPDATE account SET balance = balance + ? WHERE owner = ?")) {
            change.setInt(1, amount);
            change.setString(2, owner);
            change.executeUpdate();
        }
    }

    static void transfer(int amount, boolean crash) throws SQLException {
        //@ The first half of the transfer.
        add("Asha", -amount);
        //@ Now the other connection looks at the table, in the middle of the transfer.
        show("another user sees in the middle");
        //@ The accident happens here, before the second half.
        if (crash) throw new IllegalStateException("the program stopped here");
        add("Bilal", amount);
    }

    static void inTransaction(Work work) throws SQLException {
        //@ Without autocommit the next statement also sends BEGIN. Then follows commit, or rollback if an exception leaves the work.
        db.setAutoCommit(false);
        try {
            work.run();
            db.commit();
        } catch (SQLException | RuntimeException e) {
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        //@ A new connection of JDBC is in autocommit mode. Each statement is its own small transaction and is saved at once.
        db = DriverManager.getConnection(url);
        other = DriverManager.getConnection(url);              // somebody else, looking at the same table
        //@ The CHECK rule says that nobody may have less than nothing.
        run("CREATE TABLE account (owner text PRIMARY KEY, balance integer NOT NULL CHECK (balance >= 0))");

        System.out.println("without a transaction");
        fill();
        try {
            transfer(500, true);
        } catch (IllegalStateException e) {
            System.out.println("  error: " + e.getMessage());
        }
        show("afterwards");

        System.out.println("with a transaction");
        fill();
        try {
            inTransaction(() -> transfer(500, true));
        } catch (IllegalStateException e) {
            System.out.println("  error: " + e.getMessage());
        }
        show("afterwards");

        System.out.println("with a transaction and no failure");
        inTransaction(() -> transfer(500, false));
        show("afterwards");

        System.out.println("a transfer that breaks a rule");
        try {
            //@ A transfer of more money than Asha has.
            inTransaction(() -> transfer(9000, false));
        } catch (PSQLException e) {
            System.out.println("  refused: " + e.getServerErrorMessage().getMessage());
        }
        show("afterwards");
        db.close();
        other.close();
    }
}
