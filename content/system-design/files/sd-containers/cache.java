// 7.6 Containers and Kubernetes from zero
// Program "cache" in Java, from the Brainy Bytes System Design subject.
// Run it with java cache.java (Java 21 or newer).

// The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;

public class Main {
    record Step(String text, String... uses) {}

    record Layer(String text, String name, String how) {}

    static String fingerprint(String text) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hash).substring(0, 8);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);              // every Java has SHA-256
        }
    }

    static List<Layer> build(List<Step> steps, Map<String, String> files, Set<String> cache) {
        String below = "";
        var report = new ArrayList<Layer>();
        for (var step : steps) {
            var content = new StringBuilder();
            for (String file : step.uses()) content.append(files.get(file));
            String name = fingerprint(below + step.text() + content);
            boolean isNew = cache.add(name);                 // add says whether the name was missing
            report.add(new Layer(step.text(), name, isNew ? "built" : "cache"));
            below = name;
        }
        return report;
    }

    public static void main(String[] args) {
        var files = new HashMap<>(Map.of("requirements.txt", "flask", "shop.py", "print('tea')"));
        var steps = List.of(
                new Step("FROM python:3.13-slim"),
                new Step("COPY requirements.txt .", "requirements.txt"),
                new Step("RUN pip install -r requirements.txt"),
                new Step("COPY . .", "requirements.txt", "shop.py"));
        var cache = new HashSet<String>();
        for (String change : List.of("first build", "new line in shop.py", "new library")) {
            if (change.equals("new line in shop.py")) files.put("shop.py", "print('coffee')");
            if (change.equals("new library")) files.put("requirements.txt", "flask redis");
            System.out.println(change);
            for (var layer : build(steps, files, cache)) {
                System.out.printf("  %s  %s  %s%n", layer.name(), layer.how(), layer.text());
            }
        }
    }
}
