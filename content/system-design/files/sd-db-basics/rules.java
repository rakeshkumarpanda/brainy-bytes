// 3.1 Database basics for design
// Program "rules" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" rules.java (Java 21 or newer).

// The database refuses rows that break the rules of the tables. We try one good order and four bad ones.
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import org.postgresql.util.PSQLException;

public class Main {
    record Try(String name, String sql) {}

    static int count(Statement db, String table) throws SQLException {
        try (var rows = db.executeQuery("SELECT count(*) FROM " + table)) {
            rows.next();
            return rows.getInt(1);
        }
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url); var db = connection.createStatement()) {
            db.execute("""
                CREATE TABLE customer (
                    id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    name  text NOT NULL,
                    email text NOT NULL UNIQUE
                )""");
            db.execute("""
                CREATE TABLE orders (
                    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    customer_id bigint NOT NULL REFERENCES customer (id),
                    amount      integer NOT NULL CHECK (amount > 0)
                )""");
            db.execute("INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')");

            Try[] tries = {
                new Try("a normal order", "INSERT INTO orders (customer_id, amount) VALUES (1, 450)"),
                new Try("same email again", "INSERT INTO customer (name, email) VALUES ('Asha K', 'asha@shop.example')"),
                new Try("order of nobody", "INSERT INTO orders (customer_id, amount) VALUES (77, 450)"),
                new Try("negative amount", "INSERT INTO orders (customer_id, amount) VALUES (1, -5)"),
                new Try("delete a buyer in use", "DELETE FROM customer WHERE id = 1"),
            };
            for (Try t : tries) {
                try {
                    db.execute(t.sql());
                    System.out.printf("%-22s accepted%n", t.name());
                } catch (PSQLException e) {
                    System.out.printf("%-22s refused  %s  %s%n", t.name(), e.getSQLState(), e.getServerErrorMessage().getMessage());
                }
            }
            System.out.println("customers: " + count(db, "customer") + "  orders: " + count(db, "orders"));
        }
    }
}
