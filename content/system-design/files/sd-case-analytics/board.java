// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "board" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" board.java (Java 21 or newer).

// A leaderboard for 200,000 players on a real Redis: the top, my place, my neighbours, and what happens with equal points.
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.stream.Collectors;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.ZRangeParams;
import redis.clients.jedis.resps.Tuple;

public class Main {
    record Win(String name, int points, long second) {}

    static String show(List<Tuple> players) {
        return players.stream().map(p -> "(" + p.getElement() + ", " + (long) p.getScore() + ")").collect(Collectors.joining(", ", "[", "]"));
    }

    static ZRangeParams places(long from, long to) {
        return ZRangeParams.zrangeParams((int) from, (int) to).rev();     // from the highest score down
    }

    public static void main(String[] args) {
        String url = System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0");
        try (var r = RedisClient.create(url)) {
            var random = new Random(11);
            Map<String, Double> points = new HashMap<>(), parcel = new HashMap<>();
            for (int n = 0; n < 200_000; n++) {
                parcel.put("p%06d".formatted(n), (double) random.nextInt(1_000_000));
                if (parcel.size() == 10_000) {
                    r.zadd("board", parcel);
                    points.putAll(parcel);
                    parcel.clear();
                }
            }

            System.out.println("top three: " + show(r.zrangeWithScores("board", places(0, 2))));
            String me = "p123456";
            double mine = points.get(me);
            long place = r.zrevrank("board", me);
            System.out.printf("%s has %,d points and place %,d%n", me, (long) mine, place + 1);
            long better = points.entrySet().stream()
                    .filter(p -> p.getValue() > mine || p.getValue() == mine && p.getKey().compareTo(me) > 0).count();
            System.out.println("counted by hand: " + (1 + better));
            System.out.println("around me: " + show(r.zrangeWithScores("board", places(place - 1, place + 1))));
            r.zincrby("board", 5_000, me);
            System.out.printf("after 5,000 more points: place %,d%n", r.zrevrank("board", me) + 1);

            // Equal points: Redis orders by the name. Fair is who was there first, so we hide the time in the score.
            final long end = 2_000_000_000, factor = 1L << 31;                // end: some second far in the future
            for (Win win : List.of(new Win("adam", 500, 1_800_000_000), new Win("zoe", 500, 1_800_000_060))) {
                r.zadd("plain", win.points(), win.name());
                r.zadd("fair", win.points() * factor + (end - win.second()), win.name());       // earlier means a larger rest
            }
            System.out.println("equal points, plain: " + r.zrange("plain", places(0, -1)) + "   with the time: " + r.zrange("fair", places(0, -1)));
            System.out.printf("points of adam: %d   exact up to %,d points%n", (long) (r.zscore("fair", "adam") / factor), (1L << 53) / factor);
        }
    }
}
