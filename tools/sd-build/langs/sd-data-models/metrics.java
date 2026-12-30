//@note Postgres does all the work here, so Java only sends the statements and prints the answers.
// One day of measurements of 100 sensors, one point every 10 seconds, in Postgres.
import com.google.gson.JsonParser;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;

public class Main {
    static String one(Statement db, String sql) throws SQLException {
        try (var rows = db.executeQuery(sql)) {
            rows.next();
            return rows.getString(1);
        }
    }

    static long number(Statement db, String sql) throws SQLException {
        return Long.parseLong(one(db, sql));
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url); var db = connection.createStatement()) {
            db.execute("SET max_parallel_workers_per_gather = 0");
            //@ The table itself is empty. Its rows live in the pieces that follow.
            db.execute("CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL) PARTITION BY RANGE (at)");
            for (int h = 0; h < 24; h++) {                               // one partition for each hour
                //@ One piece for each hour, 24 in all.
                db.execute("""
                    CREATE TABLE point_%02d PARTITION OF point
                    FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '%d hours')
                    TO ('2026-12-01 00:00+00'::timestamptz + interval '%d hours')""".formatted(h, h, h + 1));
            }
            //@ One point every 10 seconds for each of the 100 sensors.
            db.execute("""
                INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
                FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
                     generate_series(1, 100) s""");
            db.execute("VACUUM ANALYZE point");
            long rows = number(db, "SELECT count(*) FROM point");
            long size = number(db, "SELECT sum(pg_relation_size(inhrelid)) FROM pg_inherits WHERE inhparent = 'point'::regclass");
            System.out.printf("raw points: %,d rows, %.0f MB, %.0f bytes for each point%n", rows, size / 1e6, (double) size / rows);

            //@ A range of time and one sensor. The planner needs only one of the pieces.
            String text = one(db, """
                EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
                WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7""");
            var plan = JsonParser.parseString(text).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
            int pages = plan.get("Shared Hit Blocks").getAsInt() + plan.get("Shared Read Blocks").getAsInt();
            System.out.printf("one hour of one sensor: %,d of %,d pages, the other hours are skipped%n", pages, size / 8192);

            //@ The rollup keeps count, lowest, highest and sum, so later averages stay correct.
            db.execute("""
                CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
                min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2""");
            System.out.printf("one row per minute: %,d rows, %.0f MB%n", number(db, "SELECT count(*) FROM per_minute"),
                    number(db, "SELECT pg_relation_size('per_minute')") / 1e6);

            String a = one(db, "SELECT avg(celsius)::numeric(8,4) FROM point WHERE sensor = 7");
            String b = one(db, "SELECT (sum(total) / sum(n))::numeric(8,4) FROM per_minute WHERE sensor = 7");
            System.out.println("average of the day for sensor 7: " + a + " from the raw points, " + b + " from the minutes");

            //@ Throwing away an hour is throwing away a table.
            db.execute("DROP TABLE point_00");                           // retention: the oldest hour goes at once
            System.out.printf("after dropping the first hour: %,d rows%n", number(db, "SELECT count(*) FROM point"));
        }
    }
}
