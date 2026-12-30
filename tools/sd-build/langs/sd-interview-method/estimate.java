//@note The text calls the assumptions scans_per_parcel and keep_days. Here they are scansPerParcel and keepDays. The number of scans is a long, because an int ends at about 2 billion.
// Parcel tracking: from parcels a day to the numbers that shape the design.
public class Main {
    public static void main(String[] args) {
        long parcelsADay = 10_000_000;
        int scansPerParcel = 12;
        int looksPerParcel = 4;
        int bytesPerScan = 200;
        int keepDays = 90;
        int copies = 3;
        double day = 86_400;

        long scans = parcelsADay * scansPerParcel;
        long looks = parcelsADay * looksPerParcel;
        double terabytes = scans * bytesPerScan * keepDays / 1e12;
        System.out.printf("scans a day         %,12d%n", scans);
        System.out.printf("writes a second     %,12.0f on average%n", scans / day);
        System.out.printf("writes in the peak  %,12.0f when half of them come in 4 hours%n", scans / 2.0 / (4 * 3600));
        System.out.printf("reads a second      %,12.0f on average%n", looks / day);
        System.out.printf("reads in the peak   %,12.0f at five times the average%n", looks / day * 5);
        System.out.printf("new data a day      %,12.0f GB%n", scans * bytesPerScan / 1e9);
        System.out.printf("data for %d days    %,12.2f TB, with %d copies %,.1f TB%n", keepDays, terabytes, copies, terabytes * copies);
    }
}
