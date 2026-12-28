// 3.3 Logs, LSM trees and B-trees
// Program "safe_writes" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java safe_writes.java (Java 21 or newer).

// What does a safe write cost? 200 small records: one fsync for each of them, then one fsync for groups of 20.
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;

public class Main {
    static final byte[] RECORD = "%-100s".formatted("transaction 4711 committed").getBytes(StandardCharsets.US_ASCII);
    static final ByteBuffer BUFFER = ByteBuffer.allocateDirect(RECORD.length).put(RECORD);
    static Path path;

    /** Returns the time for all records in microseconds. A group of 0 means: never wait for the disk. */
    static double writeLog(int records, int group) throws IOException {
        try (var file = FileChannel.open(path, StandardOpenOption.CREATE, StandardOpenOption.WRITE, StandardOpenOption.TRUNCATE_EXISTING)) {
            long start = System.nanoTime();
            for (int i = 1; i <= records; i++) {
                file.write(BUFFER.rewind());             // the operating system has it, the disk perhaps not
                if (group > 0 && i % group == 0) file.force(true);
            }
            return (System.nanoTime() - start) / 1e3;
        }
    }

    public static void main(String[] args) throws IOException {
        path = Files.createTempDirectory("safe").resolve("log");
        writeLog(20_000, 0);                             // warm up
        writeLog(200, 1);
        writeLog(2_000, 20);
        double one = writeLog(200, 1), grouped = writeLog(200, 20), unsafe = writeLog(200, 0);
        System.out.printf("one fsync for each record:   %,8.1f microseconds for each record%n", one / 200);
        System.out.printf("one fsync for 20 records:    %,8.1f microseconds for each record%n", grouped / 200);
        System.out.printf("no fsync, not safe:          %,8.1f microseconds for each record%n", unsafe / 200);
    }
}
