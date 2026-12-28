//@note An error of the database arrives as an SQLException, and getSQLState gives the code of five characters. The text speaks of line 16, which is the line with REFERENCES.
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
                    //@ The table of orders is defined with a reference to the customer.
                    customer_id bigint NOT NULL REFERENCES customer (id),
                    amount      integer NOT NULL CHECK (amount > 0)
                )""");
            db.execute("INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')");

            Try[] tries = {
                //@ The first try is fine. The next four each break one rule.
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
                    //@ The state is a code of five characters that programs can test. The message is for people.
                    System.out.printf("%-22s refused  %s  %s%n", t.name(), e.getSQLState(), e.getServerErrorMessage().getMessage());
                }
            }
            //@ What is left in the tables at the end.
            System.out.println("customers: " + count(db, "customer") + "  orders: " + count(db, "orders"));
        }
    }
}
