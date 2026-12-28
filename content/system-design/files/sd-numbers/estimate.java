// 1.3 Latency numbers, percentiles and estimation
// Program "estimate" in Java, from the Brainy Bytes System Design subject.
// Run it with java estimate.java (Java 21 or newer).

// Back of the envelope for a photo sharing app. Round hard, write every input next to the answer.
public class Main {
    public static void main(String[] args) {
        double dau = 50_000_000;          // daily active users
        double uploadsEach = 2;           // photos uploaded per user per day
        double viewsPerUpload = 20;       // each photo is viewed this many times
        double photoKb = 200;             // average stored size
        double peak = 3;                  // the busiest hour is about 3 times the average
        int years = 5;
        int copies = 3;                   // stored three times for safety

        double uploadsDay = dau * uploadsEach;
        double writeQps = uploadsDay / 86_400;
        double readQps = writeQps * viewsPerUpload;
        double storageYear = uploadsDay * photoKb * 1_000 * 365 * copies;
        double egress = readQps * peak * photoKb * 1_000;

        System.out.printf("uploads a day      %,.0f%n", uploadsDay);
        System.out.printf("writes per second  %,.0f average, %,.0f at peak%n", writeQps, writeQps * peak);
        System.out.printf("reads per second   %,.0f average, %,.0f at peak%n", readQps, readQps * peak);
        System.out.printf("storage a year     %.1f PB with %d copies%n", storageYear / 1e15, copies);
        System.out.printf("storage in %d years %.0f PB%n", years, storageYear * years / 1e15);
        System.out.printf("peak egress        %.0f Gbit/s%n", egress * 8 / 1e9);
    }
}
