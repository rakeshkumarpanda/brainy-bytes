//@note The full list lies in Redis only to compare the sizes. The exact number is counted in the program with a HashSet. The commands of Redis have the same names in Jedis, and they take an array of names at once.
//@varies The random people of Java are others than those of Python, so the numbers differ a little. The usual error of the sketch is below one percent, and in a single run it may be larger or smaller.
// How many different people saw the ad. The same people come back in other hours, so hours cannot simply be added.
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;
import java.util.stream.IntStream;
import redis.clients.jedis.RedisClient;

public class Main {
    public static void main(String[] args) {
        String url = System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0");
        try (var r = RedisClient.create(url)) {
            var random = new Random(3);
            Set<String> truth = new HashSet<>();
            int byHour = 0;
            for (int hour = 0; hour < 6; hour++) {
                //@ The same 150,000 people come again and again.
                String[] people = random.ints(60_000, 0, 150_000).mapToObj(n -> "user" + n).toArray(String[]::new);     // 60,000 views in each hour
                truth.addAll(List.of(people));
                byHour += Set.copyOf(List.of(people)).size();
                for (int i = 0; i < people.length; i += 5_000) {
                    String[] part = Arrays.copyOfRange(people, i, i + 5_000);
                    //@ The sketch of this hour.
                    r.pfadd("seen:" + hour, part);
                    //@ The full list, only to check.
                    r.sadd("exact", part);
                }
            }

            String[] hours = IntStream.range(0, 6).mapToObj(hour -> "seen:" + hour).toArray(String[]::new);
            System.out.println("views:                     " + 6 * 60_000);
            System.out.println("different people, exact:   " + truth.size());
            System.out.println("the six hours added up:    " + byHour);
            //@ Six sketches are joined, and people who came in several hours count once.
            long guess = r.pfcount(hours);
            System.out.printf("six sketches put together: %d   error %.1f%%%n", guess, 100.0 * Math.abs(guess - truth.size()) / truth.size());
            System.out.println("one sketch needs " + r.memoryUsage("seen:0") / 1000 + " KB, the full list " + r.memoryUsage("exact", 0) / 1000 + " KB");
        }
    }
}
