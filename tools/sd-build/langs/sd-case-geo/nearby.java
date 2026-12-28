//@note The CopyManager of the Postgres driver sends the places with COPY. Postgres gives the plan as JSON, and Gson fills it into the record Step, whose fields carry the names of the plan as annotations.
//@varies The random places of Java are others than those of Python, so the numbers differ a little and the order of the four ways is the same. The seed 7 was chosen because its places fit the calculation of the lesson well. Only 20 to 30 places lie in the circle, so with another seed one in six candidates may stay in place of one in four.
// Half a million places in a real Postgres, and one question: what is within 4 km of me? Four ways to find out.
import com.google.gson.Gson;
import com.google.gson.annotations.SerializedName;
import java.io.IOException;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import org.postgresql.PGConnection;

public class Main {
    static final String LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz";
    static final double LAT = 12.97, LON = 77.60, R = 4;

    record Step(@SerializedName("Actual Loops") double loops, @SerializedName("Rows Removed by Filter") double removed,
                @SerializedName("Shared Hit Blocks") long hit, @SerializedName("Shared Read Blocks") long read,
                @SerializedName("Plans") List<Step> below) {
        /** The rows that the ruler has thrown away, in this step of the plan and in all steps below it. */
        double thrown() {
            double sum = removed * loops;
            if (below != null) {
                for (Step step : below) sum += step.thrown();
            }
            return sum;
        }
    }

    record Explained(@SerializedName("Plan") Step plan) {}

    static String geohash(double lat, double lon) {                     // 5 letters: 13 cuts of the longitude, 12 of the latitude
        int x = (int) ((lon + 180) / 360 * (1 << 13)), y = (int) ((lat + 90) / 180 * (1 << 12));
        int bits = 0;
        for (int i = 12; i >= 0; i--) {
            bits = bits << 1 | x >> i & 1;
            if (i > 0) bits = bits << 1 | y >> (i - 1) & 1;
        }
        StringBuilder out = new StringBuilder();
        for (int i = 20; i >= 0; i -= 5) out.append(LETTERS.charAt(bits >> i & 31));
        return out.toString();
    }

    static void fill(Connection db) throws SQLException, IOException {
        var random = new Random(7);
        try (var s = db.createStatement()) {
            s.execute("CREATE TABLE place (id int, lat float8, lon float8, cell text)");
            var out = db.unwrap(PGConnection.class).getCopyAPI().copyIn("COPY place FROM STDIN");
            for (int i = 0; i < 500_000; i++) {                         // spread over about 1,000 km in each direction
                double lat = random.nextDouble(10, 19), lon = random.nextDouble(74, 83);
                byte[] row = (i + "\t" + lat + "\t" + lon + "\t" + geohash(lat, lon) + "\n").getBytes();
                out.writeToCopy(row, 0, row.length);
            }
            out.endCopy();
            //@ An ordinary index on one number.
            s.execute("CREATE INDEX by_lat ON place (lat)");
            //@ An ordinary index on the geohash text.
            s.execute("CREATE INDEX by_cell ON place (cell)");
            //@ A tree of boxes for points.
            s.execute("CREATE INDEX by_point ON place USING gist (point(lon, lat))");
            //@ The exact distance on a globe in kilometres. This is the ruler.
            s.execute("""
                    CREATE FUNCTION km(a float8, b float8, c float8, d float8) RETURNS float8 IMMUTABLE LANGUAGE sql AS
                    'SELECT 12742 * asin(sqrt(sin(radians(c - a) / 2) ^ 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ^ 2))'""");
            s.execute("VACUUM ANALYZE place");
        }
    }

    // The numbers come from our own program, so they may stand in the text. What a user has typed must be sent as a parameter.
    static Map<String, String> ways() {
        double dlat = R / 111.2;                                        // one degree of latitude is about 111.2 km
        double dlon = dlat / 0.9744;                                    // degrees of longitude are narrower here: cos(12.97)
        List<String> nine = new ArrayList<>();
        for (int i = -1; i <= 1; i++) {
            //@ Your cell and its neighbours, found by moving the point by one cell width.
            for (int j = -1; j <= 1; j++) nine.add("'" + geohash(LAT + i * 180.0 / (1 << 12), LON + j * 360.0 / (1 << 13)) + "'");
        }
        String ring = "km(%s, %s, lat, lon) <= %s".formatted(LAT, LON, R);
        String strip = "lat BETWEEN %s AND %s".formatted(LAT - dlat, LAT + dlat);
        //@ A square around the circle. The ruler then removes the corners.
        String box = "box(point(%s, %s), point(%s, %s))".formatted(LON - dlon, LAT - dlat, LON + dlon, LAT + dlat);
        Map<String, String> ways = new LinkedHashMap<>();
        ways.put("every row", ring);
        ways.put("a strip by latitude", strip + " AND " + ring);
        ways.put("nine geohash cells", "cell IN (" + String.join(", ", nine) + ") AND " + ring);
        ways.put("a tree of boxes", "point(lon, lat) <@ " + box + " AND " + ring);
        return ways;
    }

    public static void main(String[] args) throws SQLException, IOException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var db = DriverManager.getConnection(url); var s = db.createStatement()) {
            fill(db);
            System.out.println("way                    rows looked at    found    pages read");
            for (var way : ways().entrySet()) {
                var answer = s.executeQuery("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM place WHERE " + way.getValue());
                answer.next();
                Step plan = new Gson().fromJson(answer.getString(1), Explained[].class)[0].plan();
                var count = s.executeQuery("SELECT count(*) FROM place WHERE " + way.getValue());
                count.next();
                int found = count.getInt(1);
                System.out.printf("%-22s %,14.0f   %6d   %,11d%n", way.getKey(), found + plan.thrown(), found, plan.hit() + plan.read());
            }

            List<String> near = new ArrayList<>();
            //@ The same tree can also answer: the nearest three, whatever the distance.
            var rows = s.executeQuery("SELECT km(%s, %s, lat, lon) FROM place ORDER BY point(lon, lat) <-> point(%s, %s) LIMIT 3".formatted(LAT, LON, LON, LAT));
            while (rows.next()) near.add("%.2f km".formatted(rows.getDouble(1)));
            System.out.println("the three nearest: " + String.join(", ", near));
        }
    }
}
