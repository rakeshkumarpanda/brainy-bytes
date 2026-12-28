//@note A transaction of Jedis sends both writes of a report together, and Redis does them as one step. A pipeline sends many commands together without that promise.
//@varies The random places of Java are others than those of Python, so the other drivers have other names and distances. The Java client is faster than the one of Python, so it writes more than 100,000 positions per second. The plan with several servers stays, because the searches need time too and no server should run at its limit.
// Moving drivers in a real Redis: write a position, find the nearest, and get rid of ghosts.
import java.util.List;
import java.util.Random;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.args.GeoUnit;
import redis.clients.jedis.params.GeoSearchParam;
import redis.clients.jedis.params.ZRangeParams;

public class Main {
    static final long NOW = 1_800_000_000;                              // we play with our own clock, in seconds
    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));

    static void report(String driver, double lon, double lat, long at) {
        try (var both = r.multi()) {
            //@ A new position replaces the old one. The set does not grow.
            both.geoadd("pos:blr", lon, lat, driver);                   // where the driver is, the old place is overwritten
            //@ The time of the last report, in its own sorted set.
            both.zadd("seen:blr", at, driver);                          // when we heard of the driver last
            both.exec();
        }
    }

    static List<String> nearest(int n) {
        var search = GeoSearchParam.geoSearchParam().fromLonLat(77.6050, 12.9712).byRadius(2, GeoUnit.KM).withDist().asc().count(n);
        //@ The boxes around the point are searched, then the distances are measured.
        return r.geosearch("pos:blr", search).stream()
                .map(d -> "%s %.0f m".formatted(d.getMemberByString(), d.getDistance() * 1000)).toList();
    }

    static int sweep(long now, int silence) {
        //@ All drivers whose last report is older than the limit.
        List<String> quiet = r.zrange("seen:blr", ZRangeParams.zrangeByScoreParams(Double.NEGATIVE_INFINITY, now - silence));
        if (!quiet.isEmpty()) {
            String[] names = quiet.toArray(String[]::new);
            r.zrem("pos:blr", names);
            r.zrem("seen:blr", names);
        }
        return quiet.size();
    }

    public static void main(String[] args) {
        var random = new Random(3);
        for (int i = 0; i < 5000; i++) {
            report("d" + i, random.nextDouble(77.45, 77.75), random.nextDouble(12.85, 13.10), NOW - random.nextInt(5));
        }
        //@ The phone with the empty battery.
        report("ghost", 77.6051, 12.9712, NOW - 600);                   // this phone fell silent ten minutes ago

        System.out.println("drivers known: " + r.zcard("pos:blr"));
        System.out.printf("one position is one number: %.0f and as text %s%n", r.zscore("pos:blr", "ghost"), r.geohash("pos:blr", "ghost").get(0));
        System.out.println("before the sweep: " + nearest(3));
        System.out.println("swept away: " + sweep(NOW, 30));
        System.out.println("after the sweep:  " + nearest(3));

        report("d42", 77.6052, 12.9713, NOW + 4);                       // driver 42 moves next to us
        System.out.println("d42 has moved:    " + nearest(1) + " known: " + r.zcard("pos:blr"));

        long start = System.nanoTime();
        try (var pipe = r.pipelined()) {
            for (int i = 0; i < 100_000; i++) {
                pipe.geoadd("pos:blr", random.nextDouble(77.45, 77.75), 12.97, "d" + i % 5000);
                //@ Many small commands in one packet, so that the network is not the limit.
                if (i % 500 == 499) pipe.sync();
            }
        }
        double perSecond = 100_000 / ((System.nanoTime() - start) / 1e9);
        System.out.printf("positions written per second by one client, in groups of 500: about %,d%n", Math.round(perSecond / 10_000) * 10_000);
        r.close();
    }
}
