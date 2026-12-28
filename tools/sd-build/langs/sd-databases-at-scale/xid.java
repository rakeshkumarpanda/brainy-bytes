import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Main {
    static Connection db;

    static void execute(String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    /** The first value of the first row. */
    static Object one(String sql) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            row.next();
            return row.getObject(1);
        }
    }

    static void ages(String what) throws SQLException {
        //@ xmin is a hidden column: the number of the transaction that wrote this version. age() counts how many came after it.
        Object row = one("SELECT age(xmin) FROM note WHERE id = 1");
        //@ All rows of this table with older numbers are guaranteed to be frozen.
        Object table = one("SELECT age(relfrozenxid) FROM pg_class WHERE relname = 'note'");
        System.out.printf("%-34s age of the row %6d   age of the table %6d%n", what, row, table);
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        execute("CREATE TABLE note (id int, text text) WITH (autovacuum_enabled = off)");
        execute("INSERT INTO note VALUES (1, 'old and never changed')");

        ages("just written");
        //@ Every insert is a transaction of its own and uses up one number.
        for (int i = 0; i < 5000; i++) execute("INSERT INTO note VALUES (2, 'another transaction')");
        ages("5,000 transactions later");
        execute("DELETE FROM note WHERE id = 2");
        execute("VACUUM note");
        ages("after an ordinary VACUUM");
        //@ Mark everything that everybody can see, now and not later.
        execute("VACUUM (FREEZE) note");
        ages("after VACUUM (FREEZE)");
        //@ The oldest table decides about the whole database.
        Object left = one("SELECT min(2147483648 - age(datfrozenxid)) > 2000000000 FROM pg_database");
        System.out.println("more than two billion numbers left in this database: " + left);
        db.close();
    }
}
