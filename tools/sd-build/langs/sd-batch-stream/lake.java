//@note Files.createLink gives a second name to a file and fails with FileAlreadyExistsException if the name is taken. The two writers are threads, and a CyclicBarrier lets both of them look before anybody commits.
// A table made of files. A commit swaps one small pointer, and readers never see half of a change.
import com.google.gson.Gson;
import java.io.IOException;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class Main {
    record DataFile(String file, int rows, int min, int max) {}
    record Snapshot(int version, List<DataFile> files) {}

    static class Conflict extends Exception {}

    static final Gson JSON = new Gson();
    static Path home;

    static Path write(String name, Object data) throws IOException {
        return Files.writeString(home.resolve(name), JSON.toJson(data));
    }

    static <T> List<T> load(String name, Class<T[]> type) throws IOException {
        return List.of(JSON.fromJson(Files.readString(home.resolve(name)), type));
    }

    /** The highest version that exists. Real tables ask a catalog for this. */
    static int newest() {
        int n = 0;
        while (Files.exists(home.resolve("v" + (n + 1) + ".json"))) n++;
        return n;
    }

    static Snapshot snapshot(int version) throws IOException {
        return new Snapshot(version, version > 0 ? load("v" + version + ".json", DataFile[].class) : List.of());
    }

    /** Make version basedOn + 1, if nobody else has made it. */
    static void commit(int basedOn, List<DataFile> files) throws IOException, Conflict {
        Path draft = write("draft-" + UUID.randomUUID(), files);
        try {
            //@ One step that either works or fails. Two writers cannot both make version 4.
            Files.createLink(home.resolve("v" + (basedOn + 1) + ".json"), draft);     // fails if the name is taken
        } catch (FileAlreadyExistsException e) {
            //@ Somebody else was quicker.
            throw new Conflict();
        }
    }

    /** Add rows. Another writer may be quicker, then look again and try again. */
    static int add(String name, List<Integer> rows, CyclicBarrier gate) throws Exception {
        write(name, rows);
        //@ For each data file the list keeps the smallest and the largest value.
        var data = new DataFile(name, rows.size(), Collections.min(rows), Collections.max(rows));
        for (int tries = 1; ; tries++) {
            Snapshot now = snapshot(newest());
            if (gate != null && tries == 1) gate.await();                 // both have seen the same version
            List<DataFile> files = new ArrayList<>(now.files());
            files.add(data);
            try {
                commit(now.version(), files);
                return tries;
            } catch (Conflict e) {
                //@ Only the small list must be written again, not the data.
                continue;                                                 // the data file can stay, only the list is new
            }
        }
    }

    record Answer(List<Integer> rows, int opened, int files) {
        public String toString() {
            return rows + " " + opened + " of " + files + " files opened";
        }
    }

    static Answer read(int version, int atLeast) throws IOException {
        List<DataFile> files = snapshot(version).files();
        List<Integer> rows = new ArrayList<>();
        int opened = 0;
        for (DataFile f : files) {
            //@ Files that cannot contain a match are not even opened.
            if (f.max() < atLeast) continue;
            opened++;
            for (int row : load(f.file(), Integer[].class)) if (row >= atLeast) rows.add(row);
        }
        Collections.sort(rows);
        return new Answer(rows, opened, files.size());
    }

    public static void main(String[] args) throws Exception {
        home = Files.createTempDirectory("lake-");
        add("a.data", List.of(3, 8, 12), null);
        add("b.data", List.of(20, 25, 31), null);
        //@ The file is there, and no list names it.
        write("c.data", List.of(99, 98));                                 // a writer that died before its commit
        System.out.println("version " + newest() + " " + read(newest(), 0));

        //@ Both writers read version 2 before either commits.
        var gate = new CyclicBarrier(2);
        List<Integer> tries = new ArrayList<>();
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<Integer>> two = List.of(pool.submit(() -> add("40.data", List.of(40), gate)),
                pool.submit(() -> add("50.data", List.of(50), gate)));
            for (var one : two) tries.add(one.get());
        }
        Collections.sort(tries);
        System.out.println("two writers at once, tries: " + tries + "  version " + newest());
        System.out.println("now:        " + read(newest(), 0));
        //@ Old lists still exist, so the past can be read.
        System.out.println("version 2:  " + read(2, 0));
        System.out.println("above 30:   " + read(newest(), 30));
        int version = newest();
        write("big.data", read(version, 0).rows());
        //@ Compaction is only another commit.
        commit(version, List.of(new DataFile("big.data", 8, 3, 50)));     // many small files become one
        System.out.println("compacted:  " + read(newest(), 0) + "  version " + newest());
        try (var files = Files.walk(home)) {
            for (Path file : files.sorted(Comparator.reverseOrder()).toList()) Files.delete(file);
        }
    }
}
