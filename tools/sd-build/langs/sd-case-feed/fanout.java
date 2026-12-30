//@note A pipeline of Jedis collects the commands and sends them together. The three ways are the values of an enum, and each value carries its limit.
//@varies The random numbers of Java are others than those of Python, so the number of writes differs a little. The mix saves 83 percent of them in place of 84, and the conclusions are the same.
// Three ways to build the same feed, on a real Redis: deliver everything, collect everything, or a mix.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.ZRangeParams;

public class Main {
    static final int USERS = 2000, STAR = 0, PAGE = 20, KEEP = 800;
    static final Random random = new Random(7);

    record Post(int n, int author) {}
    record Look(List<Integer> page, int lists) {}

    //@ A single number, the limit, turns one way into the other.
    enum Way {
        PUSH("deliver everything", Integer.MAX_VALUE), PULL("collect everything", 0), MIX("deliver up to 1,000", 1000);

        final String title;
        final int limit;

        Way(String title, int limit) {
            this.title = title;
            this.limit = limit;
        }
    }

    static final List<Set<Integer>> follows = new ArrayList<>();
    static final List<List<Integer>> followers = new ArrayList<>();

    static int anybody() {
        return random.nextInt(1, USERS);                                // everybody except the star
    }

    static Set<Integer> sample(int n) {                                 // n different people
        return Stream.generate(Main::anybody).distinct().limit(n).collect(Collectors.toCollection(HashSet::new));
    }

    static void meet() {
        for (int u = 0; u < USERS; u++) {
            //@ Everybody follows the star and 20 others.
            Set<Integer> friends = u == STAR ? new HashSet<>() : sample(20);
            if (u != STAR) friends.add(STAR);
            friends.remove(u);
            follows.add(friends);
            followers.add(new ArrayList<>());
        }
        for (int u = 0; u < USERS; u++) {
            //@ The other direction, which we need for delivery.
            for (int author : follows.get(u)) followers.get(author).add(u);
        }
    }

    /** Save each post in the list of its author. Up to limit followers, put its number into their feeds too. */
    static int write(RedisClient r, Way way, List<Post> posts) {
        int done = 0;
        try (var pipe = r.pipelined()) {                                // closing it sends what is left
            for (Post post : posts) {
                String entry = String.valueOf(post.n());
                pipe.zadd(way + ":own:" + post.author(), post.n(), entry);
                done++;
                List<Integer> fans = followers.get(post.author());
                if (fans.size() > way.limit) continue;
                for (int f : fans) {
                    pipe.zadd(way + ":feed:" + f, post.n(), entry);
                    //@ Keep only the newest 800 entries of a feed.
                    pipe.zremrangeByRank(way + ":feed:" + f, 0, -KEEP - 1);
                    done++;
                }
            }
        }
        return done;
    }

    /** The feed itself, and the lists of all authors who are not delivered. */
    static Look read(RedisClient r, Way way, int user) {
        List<String> keys = new ArrayList<>();
        if (way.limit > 0) keys.add(way + ":feed:" + user);
        for (int author : follows.get(user)) {
            //@ Whoever was not delivered must be collected.
            if (followers.get(author).size() > way.limit) keys.add(way + ":own:" + author);
        }
        List<Integer> page = keys.stream()
                .flatMap(key -> r.zrange(key, ZRangeParams.zrangeParams(0, PAGE - 1).rev()).stream())
                .map(Integer::valueOf).sorted(Comparator.reverseOrder()).limit(PAGE).toList();
        return new Look(page, keys.size());
    }

    public static void main(String[] args) {
        meet();
        List<Post> posts = IntStream.rangeClosed(1, 400).mapToObj(n -> new Post(n, n % 20 == 0 ? STAR : anybody())).toList();
        double average = followers.stream().skip(1).mapToInt(List::size).average().orElse(0);
        System.out.printf("%,d people, star has %,d followers, the others %.0f on average%n", USERS, followers.get(STAR).size(), average);
        System.out.printf("%d posts, %d of them by star%n%n", posts.size(), posts.stream().filter(p -> p.author() == STAR).count());

        List<Integer> readers = List.copyOf(sample(300));
        Map<Way, List<List<Integer>>> pages = new EnumMap<>(Way.class);
        System.out.println("way                       writes   lists looked at for one page");
        try (var r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))) {
            for (Way way : Way.values()) {
                int done = write(r, way, posts);
                List<Look> got = readers.stream().map(user -> read(r, way, user)).toList();
                pages.put(way, got.stream().map(Look::page).toList());
                System.out.printf("%-22s %,9d   %6.1f%n", way.title, done, got.stream().mapToInt(Look::lists).average().orElse(0));
            }
        }
        boolean same = pages.get(Way.PUSH).equals(pages.get(Way.PULL)) && pages.get(Way.PULL).equals(pages.get(Way.MIX));
        System.out.println("\nall three give every reader the same page: " + same);
    }
}
