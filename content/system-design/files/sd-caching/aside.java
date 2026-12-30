// 2.2 Caching patterns and failures
// Program "aside" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and redis.clients:jedis and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" aside.java (Java 21 or newer).

// Cache-aside on a real Redis in front of a real Postgres. We count every query that reaches the database.
import com.google.gson.Gson;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    record Product(String name, int price) {}

    static final Gson JSON = new Gson();
    static RedisClient cache;
    static Connection db;
    static int queries = 0;

    static String env(String name, String fallback) {
        return System.getenv().getOrDefault(name, fallback);
    }

    static String getProduct(int id) throws SQLException {
        String key = "product:" + id;
        String text = cache.get(key);
        if (text != null) {
            return JSON.fromJson(text, Product.class) + " hit";
        }
        queries++;
        Product value = null;
        try (var find = db.prepareStatement("SELECT name, price FROM product WHERE id = ?")) {
            find.setInt(1, id);
            try (var row = find.executeQuery()) {
                if (row.next()) value = new Product(row.getString("name"), row.getInt("price"));
            }
        }
        cache.set(key, JSON.toJson(value), SetParams.setParams().ex(value != null ? 60 : 5));
        return value + " miss";
    }

    static void setPrice(int id, int price) throws SQLException {
        try (var change = db.prepareStatement("UPDATE product SET price = ? WHERE id = ?")) {
            change.setInt(1, price);
            change.setInt(2, id);
            change.executeUpdate();
        }
        cache.del("product:" + id);
    }

    public static void main(String[] args) throws SQLException {
        cache = RedisClient.create(env("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        db = DriverManager.getConnection(env("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        try (var setup = db.createStatement()) {
            setup.execute("CREATE TABLE product (id int PRIMARY KEY, name text, price int)");
            setup.execute("INSERT INTO product VALUES (1, 'teapot', 450), (2, 'cup', 120)");
        }
        for (int id : new int[] {1, 1, 2, 1}) System.out.println("read " + id + " " + getProduct(id));
        System.out.println("seconds the copy may still live: " + cache.ttl("product:1"));
        setPrice(1, 500);
        System.out.println("price changed in the database, copy deleted");
        for (int id : new int[] {1, 1, 99, 99}) System.out.println("read " + id + " " + getProduct(id));
        System.out.println("reads: 8, queries at the database: " + queries);
        db.close();
        cache.close();
    }
}
