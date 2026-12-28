// 6.7 Resilience: when the neighbours are in trouble
// Program "meta" in Java, from the Brainy Bytes System Design subject.
// Run it with java meta.java (Java 21 or newer).

// The example of the HotOS paper: a database that can answer 300 requests per second, and an outage of 10 seconds.
public class Main {
    static final int LIMIT = 300;
    static final int NEVER = Integer.MAX_VALUE;

    /** fresh: requests per second. budget: at most so many retries per second. push: second in which we let only 100 in. */
    static String day(int fresh, int budget, int push) {
        int failed = 0;
        for (int second = 1; second <= 60; second++) {
            boolean gone = 11 <= second && second <= 20;              // the network is away
            int arriving = push <= second && second - push < 3 ? 100 : fresh;
            int demand = arriving + Math.min(failed, budget);
            boolean ok = !gone && demand <= LIMIT;                    // above the limit every answer is too late
            failed = ok ? 0 : arriving;                               // each failed request is repeated once
            if (second > 20 && ok) return "works again in second " + second;
        }
        return "still down after 60 seconds";
    }

    static String day(int fresh) { return day(fresh, NEVER, NEVER); }

    public static void main(String[] args) {
        for (int fresh : new int[] {140, 150, 160, 280}) {
            System.out.println(fresh + " per second, every failure repeated once: " + day(fresh));
        }
        System.out.println("280 per second, at most 15 retries per second: " + day(280, 15, NEVER));
        System.out.println("280 per second, only 100 let in from second 40 to 42: " + day(280, NEVER, 40));
    }
}
