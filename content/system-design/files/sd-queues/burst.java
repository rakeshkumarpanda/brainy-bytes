// 2.5 Queues and async work
// Program "burst" in Java, from the Brainy Bytes System Design subject.
// Run it with java burst.java (Java 21 or newer).

// A sale begins. Jobs arrive faster than the workers can do them, and later slower.
public class Main {
    public static void main(String[] args) {
        int[] arrivals = {40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40};     // jobs per minute, one number per minute
        int workers = 5;
        int perWorker = 20;                                                       // jobs one worker finishes in a minute
        int capacity = workers * perWorker;

        int waiting = 0, minute = 0;
        System.out.println("minute  arrive  done  waiting  a new job waits");
        for (int arrive : arrivals) {
            minute++;
            waiting += arrive;
            int done = Math.min(waiting, capacity);
            waiting -= done;
            System.out.printf("%6d  %6d  %4d  %7d  %9.1f min%n", minute, arrive, done, waiting, (double) waiting / capacity);
        }
    }
}
