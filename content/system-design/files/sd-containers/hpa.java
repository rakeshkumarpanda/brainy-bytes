// 7.6 Containers and Kubernetes from zero
// Program "hpa" in Java, from the Brainy Bytes System Design subject.
// Run it with java hpa.java (Java 21 or newer).

// The rule of the Horizontal Pod Autoscaler, minute by minute. Each pod uses 1 percent of its request for each request per second.
public class Main {
    static final double TARGET = 60;                             // percent of the requested processor time
    static final int LOWEST = 2, HIGHEST = 20;

    public static void main(String[] args) {
        int pods = 3;
        int[] traffic = {150, 180, 190, 420, 900, 900, 400, 120};     // requests per second in each minute

        for (int minute = 0; minute < traffic.length; minute++) {
            int rps = traffic[minute];
            double use = (double) rps / pods;                    // average percent for each pod
            double ratio = use / TARGET;
            int want = Math.abs(ratio - 1) <= 0.1 ? pods : (int) Math.ceil(pods * ratio);
            want = Math.max(LOWEST, Math.min(HIGHEST, want));
            System.out.printf("minute %d: %4d per second, %2d pods at %4.0f%%, ratio %4.2f, next: %2d pods%n",
                    minute, rps, pods, use, ratio, want);
            pods = want;
        }
    }
}
