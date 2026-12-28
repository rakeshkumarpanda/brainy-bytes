//@note A ByteBuffer writes the numbers in the byte order that we choose, as struct.pack does in Python. The Deflater of Java is zlib, so the sizes can be compared.
//@varies The random numbers of Java are others than those of Python, so the sizes after the compression can differ in the last digit. The order of the columns is the same.
// 200,000 orders in two files: row after row, and column after column. One report needs only two of the columns.
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Random;
import java.util.zip.DeflaterOutputStream;

public class Main {
    static final int N = 200_000;

    static ByteBuffer buffer(int size) {
        return ByteBuffer.allocate(size).order(ByteOrder.LITTLE_ENDIAN);
    }

    static ByteBuffer read(Path file) throws IOException {
        return ByteBuffer.wrap(Files.readAllBytes(file)).order(ByteOrder.LITTLE_ENDIAN);
    }

    static String country(Random random) {                 // India has 60 percent of the orders, Germany 15 and so on
        int x = random.nextInt(100);
        return x < 60 ? "IN" : x < 75 ? "DE" : x < 90 ? "US" : x < 97 ? "BR" : "JP";
    }

    static double compressed(Path file) throws IOException {
        byte[] data = Files.readAllBytes(file);
        var small = new ByteArrayOutputStream();
        try (var zlib = new DeflaterOutputStream(small)) {
            zlib.write(data);
        }
        return 100.0 * small.size() / data.length;
    }

    public static void main(String[] args) throws IOException {
        var random = new Random(7);
        ByteBuffer rows = buffer(50 * N);
        Map<String, ByteBuffer> columns = new LinkedHashMap<>();
        columns.put("number", buffer(8 * N));
        columns.put("day", buffer(4 * N));
        columns.put("country", buffer(2 * N));
        columns.put("amount", buffer(4 * N));
        columns.put("comment", buffer(32 * N));
        for (int i = 0; i < N; i++) {
            long number = 1_000_000 + i;                   // order number, 8 bytes
            int day = 20_000 + i / 2_000;                  // day, 4 bytes, the orders arrive in order of time
            byte[] country = country(random).getBytes();   // 2 bytes
            int amount = random.nextInt(100, 5_001);       // amount, 4 bytes
            //@ A comment of noise. It stands for text that cannot be compressed.
            byte[] comment = new byte[32];
            random.nextBytes(comment);
            //@ One order as 50 bytes, all five values side by side.
            rows.putLong(number).putInt(day).put(country).putInt(amount).put(comment);
            columns.get("number").putLong(number);
            columns.get("day").putInt(day);
            columns.get("country").put(country);
            columns.get("amount").putInt(amount);
            columns.get("comment").put(comment);
        }

        Path folder = Files.createTempDirectory("orders");
        Path rowFile = Files.write(folder.resolve("rows"), rows.array());
        long total = 0;
        for (var column : columns.entrySet()) {
            //@ One file for each column.
            total += Files.size(Files.write(folder.resolve(column.getKey()), column.getValue().array()));
        }
        System.out.printf("row file %,d bytes, column files %,d bytes%n", Files.size(rowFile), total);

        //@ The whole file must be read to get two of the five values.
        ByteBuffer data = read(rowFile);                   // question: total amount for India
        long fromRows = 0;
        for (int at = 0; at < data.capacity(); at += 50) {
            if (data.get(at + 12) == 'I' && data.get(at + 13) == 'N') fromRows += data.getInt(at + 14);
        }
        //@ Two small files are enough. The position in the file connects them: entry 17 of both belongs to order 17.
        ByteBuffer country = read(folder.resolve("country")), amount = read(folder.resolve("amount"));
        long fromColumns = 0;
        for (int i = 0; i < N; i++) {
            if (country.get(2 * i) == 'I' && country.get(2 * i + 1) == 'N') fromColumns += amount.getInt(4 * i);
        }
        System.out.println("same answer: " + (fromRows == fromColumns));
        System.out.printf("bytes read: rows %,d, columns %,d%n", data.capacity(), country.capacity() + amount.capacity());

        System.out.println("compressed with zlib");
        //@ The same general compression for both, to be fair.
        System.out.printf("  row file   %5.1f%% of its size%n", compressed(rowFile));
        for (String name : columns.keySet()) {
            System.out.printf("  %-9s  %5.1f%% of its size%n", name, compressed(folder.resolve(name)));
        }
    }
}
