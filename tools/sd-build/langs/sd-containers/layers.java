//@note Java cannot mount a file system itself, so the program starts the commands mount and umount of Linux. The marker of a deleted file is neither a file nor a folder, and Java calls such a thing other.
// An image is a pile of thin layers. We build such a pile with the overlay file system of Linux.
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static Path home;

    static void put(String layer, String name, String text) throws IOException {
        Path folder = Files.createDirectories(home.resolve(layer));
        Files.writeString(folder.resolve(name), text);
    }

    static List<Path> list(String folder) throws IOException {
        try (var paths = Files.list(home.resolve(folder))) {
            return paths.sorted().toList();
        }
    }

    static Map<String, String> show(String folder) throws IOException {
        var texts = new TreeMap<String, String>();
        for (Path path : list(folder)) texts.put(path.getFileName().toString(), Files.readString(path));
        return texts;
    }

    static int run(String... command) throws IOException, InterruptedException {
        return new ProcessBuilder(command).inheritIO().start().waitFor();
    }

    static void container(String name) throws IOException, InterruptedException {
        Path box = home.resolve(name);
        for (String part : List.of("top", "work", "view")) Files.createDirectories(box.resolve(part));
        //@ Two layers that nobody can write to, and one empty top layer for each container.
        String options = "lowerdir=%s/app:%s/base,upperdir=%s/top,workdir=%s/work".formatted(home, home, box, box);
        //@ Linux shows all of them as one folder.
        int code = run("mount", "-t", "overlay", "overlay", "-o", options, box + "/view");
        if (code != 0) throw new IOException("mount ended with code " + code);
    }

    static void look() throws IOException, InterruptedException {
        container("one");
        container("two");
        System.out.println("container one sees: " + show("one/view"));
        //@ Container one changes a file from the image.
        Files.writeString(home.resolve("one/view/shop.py"), "print('coffee')");
        //@ And it deletes a file that lies in the lowest layer.
        Files.delete(home.resolve("one/view/python"));
        System.out.println("after a change and a delete in container one");
        System.out.println("  one sees:        " + show("one/view"));
        System.out.println("  two still sees:  " + show("two/view"));
        System.out.println("  the image has:   " + show("app") + " " + show("base"));
        //@ We look at what is really in the top layer of container one.
        for (Path path : list("one/top")) {
            boolean deleted = Files.readAttributes(path, BasicFileAttributes.class).isOther();
            System.out.println("  top layer of one: " + path.getFileName() + ", "
                    + (deleted ? "a marker that says deleted" : "a changed copy"));
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        home = Files.createTempDirectory("layers-");
        //@ The lower layer, like the image of Python.
        put("base", "python", "version 3");
        put("base", "readme", "from the base");
        put("app", "shop.py", "print('tea')");
        //@ The upper layer has a file of the same name. It covers the lower one.
        put("app", "readme", "from the app");                       // hides the file of the same name below
        try {
            look();
        } finally {
            for (String name : List.of("one", "two")) run("umount", home.resolve(name) + "/view");
            try (var paths = Files.walk(home)) {
                for (Path path : paths.sorted(Comparator.reverseOrder()).toList()) Files.delete(path);
            }
        }
    }
}
