// 2.7 Search and typeahead
// Program "suggest" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" suggest.java (Java 21 or newer).

// Suggestions from a real Redis, in two ways: one sorted list of all words, and a small ranking for each prefix.
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.ZRangeParams;
import redis.clients.jedis.resps.Tuple;

public class Main {
    static final int TOP = 5;

    record Word(String text, int searches) {}

    static void searched(RedisClient r, String word, int times) {
        for (int end = 1; end <= word.length(); end++) {
            String key = "top:" + word.substring(0, end);
            r.zincrby(key, times, word);
            r.zremrangeByRank(key, 0, -TOP - 1);
        }
    }

    static String show(Tuple hit) {
        return "(" + hit.getElement() + ", " + hit.getScore() + ")";
    }

    public static void main(String[] args) {
        List<Word> searches = List.of(new Word("team", 95), new Word("tea", 90), new Word("teacher", 80), new Word("toy", 70),
                new Word("teapot", 60), new Word("ten", 40), new Word("table", 85), new Word("teal", 5));
        try (RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))) {
            Map<String, Double> equal = new LinkedHashMap<>();
            for (Word word : searches) equal.put(word.text(), 0.0);
            r.zadd("words", equal);                             // equal scores, so sorted by name
            System.out.println("by name  tea: " + r.zrange("words", ZRangeParams.zrangeByLexParams("[tea", "[tea\u00ff")));

            for (Word word : searches) {
                for (int end = 1; end <= word.text().length(); end++) {
                    String key = "top:" + word.text().substring(0, end);
                    r.zadd(key, word.searches(), word.text());
                    r.zremrangeByRank(key, 0, -TOP - 1);        // keep only the best five
                }
            }
            var best = ZRangeParams.zrangeParams(0, 2).rev();
            System.out.println("by count te : " + r.zrange("top:te", best));
            System.out.println("by count tea: " + r.zrange("top:tea", best));

            searched(r, "teapot", 100);                         // a teapot is in the news today
            System.out.println("a day later : " + r.zrangeWithScores("top:te", best).stream().map(Main::show).toList());
            System.out.println("in top:t     : " + r.zscore("top:t", "teapot"));
            System.out.println("keys for prefixes: " + r.keys("top:*").size());
        }
    }
}
