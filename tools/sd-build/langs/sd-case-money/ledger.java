// A wallet on a double entry ledger, in a real Postgres. The database itself refuses money that comes from nowhere.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.postgresql.util.PSQLException;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static Connection db;

    static final String TABLES = """
            CREATE TABLE account (name text PRIMARY KEY, balance bigint NOT NULL DEFAULT 0, may_go_below_zero bool NOT NULL,
                                  //@ A wallet can never fall below zero. Only the account of the bank may.
                                  CHECK (may_go_below_zero OR balance >= 0));
            CREATE TABLE entry (transfer bigint NOT NULL, account text NOT NULL REFERENCES account, amount bigint NOT NULL, note text);
            CREATE FUNCTION adds_up() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                //@ The heart of the ledger: all lines of a transfer together are zero.
                IF (SELECT sum(amount) FROM entry WHERE transfer = NEW.transfer) <> 0 THEN
                    RAISE EXCEPTION 'transfer % does not add up to zero', NEW.transfer;
                END IF;
                RETURN NULL;
            END $$;
            //@ Checked at the end of the transaction, since after the first line the sum cannot be zero yet.
            CREATE CONSTRAINT TRIGGER adds_up AFTER INSERT ON entry DEFERRABLE INITIALLY DEFERRED
                FOR EACH ROW EXECUTE FUNCTION adds_up();
            CREATE INDEX ON entry (transfer);
            //@ A line that has been written stays as it is. The database ignores every attempt to change it.
            CREATE RULE no_update AS ON UPDATE TO entry DO INSTEAD NOTHING;
            CREATE RULE no_delete AS ON DELETE TO entry DO INSTEAD NOTHING;
            INSERT INTO account (name, may_go_below_zero) VALUES
                ('bank', true), ('asha', false), ('bela', false), ('chen', false), ('shop', false), ('fees', false);
            """;

    /** The lines say account -> amount in paise. Plus means the account gets it, minus means it gives it. */
    static void transfer(Connection con, long number, Map<String, Long> lines, String note) throws SQLException {
        con.setAutoCommit(false);
        try (var change = con.prepareStatement("UPDATE account SET balance = balance + ? WHERE name = ?");
             var entry = con.prepareStatement("INSERT INTO entry VALUES (?, ?, ?, ?)")) {
            //@ Always the same order of accounts, so two transfers never wait for each other in a circle.
            for (var line : new TreeMap<>(lines).entrySet()) { // always in the same order, so no deadlock
                change.setLong(1, line.getValue());
                change.setString(2, line.getKey());
                change.executeUpdate();
                entry.setLong(1, number);
                entry.setString(2, line.getKey());
                entry.setLong(3, line.getValue());
                entry.setString(4, note);
                entry.executeUpdate();
            }
            con.commit();
        } catch (SQLException e) {
            con.rollback();
            throw e;
        } finally {
            con.setAutoCommit(true);
        }
    }

    static String balances() throws SQLException {
        List<String> all = new ArrayList<>();
        try (var s = db.createStatement(); var row = s.executeQuery("SELECT name, balance FROM account ORDER BY name")) {
            while (row.next()) all.add("%s %.2f".formatted(row.getString("name"), row.getLong("balance") / 100.0));
        }
        return String.join(", ", all);
    }

    static void refused(long number, Map<String, Long> lines) throws SQLException {
        try {
            transfer(db, number, lines, "wrong");
        } catch (PSQLException e) {
            String reason = e.getServerErrorMessage() == null ? e.getMessage() : e.getServerErrorMessage().getMessage();
            System.out.println("transfer " + number + " refused: " + reason.replace("new row for relation \"account\" violates ", ""));
        }
    }

    static void busy(int seed) throws SQLException {
        var dice = new Random(seed);
        var friends = List.of("asha", "bela", "chen");
        try (var con = DriverManager.getConnection(URL)) {
            for (int n = 0; n < 100; n++) {
                int i = dice.nextInt(3);
                String a = friends.get(i), b = friends.get((i + 1 + dice.nextInt(2)) % 3);   // b is one of the other two
                long amount = dice.nextLong(1, 30_000);
                try {
                    transfer(con, 1000L * seed + n, Map.of(a, -amount, b, amount), "between friends");
                } catch (SQLException e) {
                    // 23514 is the code of a broken check: not enough money, nothing happened
                    if (!"23514".equals(e.getSQLState())) throw e;
                }
            }
        }
    }

    static long[] numbers(String sql, int columns) throws SQLException {
        try (var s = db.createStatement(); var row = s.executeQuery(sql)) {
            row.next();
            var found = new long[columns];
            for (int i = 0; i < columns; i++) found[i] = row.getLong(i + 1);
            return found;
        }
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(URL);
        try (var s = db.createStatement()) {
            s.execute(TABLES);
        }
        transfer(db, 1, Map.of("bank", -100_000L, "asha", 100_000L), "Asha loads her wallet");
        transfer(db, 2, Map.of("asha", -45_000L, "shop", 44_100L, "fees", 900L), "teapot, 2 percent fee");
        System.out.println(balances());

        refused(3, Map.of("asha", -90_000L, "shop", 90_000L));
        refused(4, Map.of("asha", -100L, "shop", 99L));

        transfer(db, 5, Map.of("shop", -44_100L, "fees", -900L, "asha", 45_000L), "takes back transfer 2");
        System.out.println(balances());

        List<Future<?>> crowd = new ArrayList<>();
        try (var pool = Executors.newFixedThreadPool(8)) {
            for (int i = 1; i <= 8; i++) {
                int seed = i;
                crowd.add(pool.submit(() -> {
                    busy(seed);
                    return null;
                }));
            }
            for (var one : crowd) one.get();
        }
        long[] all = numbers("SELECT sum(balance), min(balance) FILTER (WHERE name <> 'bank') FROM account", 2);
        long[] wrong = numbers("""
                SELECT count(*) FROM account a WHERE balance <>
                (SELECT coalesce(sum(amount), 0) FROM entry e WHERE e.account = a.name)""", 1);
        System.out.println("after 800 attempts by 8 threads: sum of all accounts " + all[0]);
        System.out.println("any wallet below zero? " + (all[1] < 0) + "   balances that do not match their entries: " + wrong[0]);
        db.close();
    }
}
