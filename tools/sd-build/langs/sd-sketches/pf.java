//@note The client is Jedis. A command with many names takes a normal array of texts.
import java.util.Arrays;
import java.util.stream.IntStream;
import redis.clients.jedis.RedisClient;

public class Main {
    // 40,000 visitors each day, and half of them come back the next day.
    static String[] visitors(int day) {
        return names("user:", day * 20_000, day * 20_000 + 40_000);
    }

    static String[] names(String start, int from, int to) {
        return IntStream.range(from, to).mapToObj(i -> start + i).toArray(String[]::new);
    }

    public static void main(String[] args) {
        String url = System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0");
        try (var r = RedisClient.create(url)) {
            for (int day = 0; day < 7; day++) {
                String[] people = visitors(day);
                for (int i = 0; i < people.length; i += 1000) {
                    String[] some = Arrays.copyOfRange(people, i, i + 1000);
                    //@ PFADD adds names to the sketch. It returns 1 if a register has changed.
                    r.pfadd("day:" + day, some);
                    //@ For comparison an exact set.
                    r.sadd("exact:" + day, some);
                }
            }

            String[] week = names("day:", 0, 7);
            long exact = r.scard("exact:0");
            System.out.println("monday exactly " + exact + "  by the sketch " + r.pfcount("day:0"));
            boolean large = r.memoryUsage("exact:0", 0) > 1_000_000;
            System.out.println("bytes of the set above 1 million: " + large + "  bytes of the sketch " + r.strlen("day:0"));

            int truth = r.sunion(names("exact:", 0, 7)).size();
            long sum = 0;
            //@ The wrong way: people who come on two days are counted twice.
            for (String day : week) sum += r.pfcount(day);
            System.out.println("sum of the seven days " + sum + "  which counts people twice");
            //@ With several keys Redis merges them for the answer.
            System.out.println("the week exactly " + truth + "  by the sketches " + r.pfcount(week));
            //@ And this keeps the merged sketch.
            r.pfmerge("week", week);
            System.out.println("one merged sketch for the week: " + r.pfcount("week") + " in " + r.strlen("week") + " bytes");
            System.out.println("does adding an old visitor change anything: " + (r.pfadd("day:0", "user:1") == 1));
        }
    }
}
