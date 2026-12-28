// 6.8 Monolith to microservices and back
// Program "prime" in Java, from the Brainy Bytes System Design subject.
// Run it with java prime.java (Java 21 or newer).

// Our own model of the two designs, with invented prices. Only the shape of the result means something.
public class Main {
    static final double STEP = 25.0, REQUEST = 0.5, MACHINE = 70.0;     // invented: per million steps, per million store requests, per machine and day
    static final int SECONDS = 86_400;                                  // one day
    static final int STEPS = 4, DETECTORS = 3, PER_MACHINE = 50;

    record Cost(double steps, double store) {}

    /** Each second of each stream: some steps of the conductor, one save, one load for each detector. */
    static Cost manyParts(int streams) {
        double n = (double) streams * SECONDS;
        return new Cost(n * STEPS / 1e6 * STEP, n * (1 + DETECTORS) / 1e6 * REQUEST);
    }

    static double oneProcess(int streams) {
        double machines = Math.ceil((double) streams / PER_MACHINE);    // rounded up
        return machines * MACHINE;
    }

    public static void main(String[] args) {
        System.out.println("streams   steps    store   together   one process");
        for (int streams : new int[] {1, 10, 100, 1000}) {
            var many = manyParts(streams);
            System.out.printf("%7d %,7.0f %,8.0f %,10.0f %,13.0f%n",
                streams, many.steps(), many.store(), many.steps() + many.store(), oneProcess(streams));
        }

        int limit = 800;                                                // invented: steps per second that the account allows
        System.out.println("streams until the limit of the conductor: " + limit / STEPS);
    }
}
