//@note The JDK has no JSON of its own, so this version uses the library Gson. The set of tags plays the part of the tuple. It comes back as a list.
//@varies Gson does not refuse raw bytes as Python does. It writes them as a list of numbers with a sign, which only another Java program will understand.
// JSON looks harmless. Four small surprises, and what each format weighs.
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.ToNumberPolicy;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.StringJoiner;

public class Main {
    record Reading(int sensor, int at, double celsius) {}

    public static void main(String[] args) {
        // this Gson keeps whole numbers exact
        Gson json = new GsonBuilder().setObjectToNumberStrategy(ToNumberPolicy.LONG_OR_DOUBLE).create();
        Map<Object, Object> order = new LinkedHashMap<>();
        order.put("id", 9007199254740993L);
        order.put("price", 0.1);
        order.put("tags", new LinkedHashSet<>(List.of("new", "gift")));
        order.put(7, "seven");
        String text = json.toJson(order);
        System.out.println(text);
        Map<?, ?> again = json.fromJson(text, Map.class);
        System.out.println("same again? " + again.equals(order) + " -> " + json.toJson(again));

        // JavaScript keeps every number as a 64 bit float. A plain Gson reads numbers in the same way when it does not know the type.
        Map<?, ?> browser = new Gson().fromJson(text, Map.class);
        System.out.printf("a browser reads the id as %.0f%n", (Double) browser.get("id"));
        System.out.println("sent as text it is safe: " + json.fromJson("{\"id\": \"9007199254740993\"}", Map.class).get("id"));

        byte[] photo = {(byte) 0x89, 'P', 'N', 'G'};
        System.out.println("bytes: " + json.toJson(Map.of("photo", photo)));

        byte[] asText = json.toJson(new Reading(1201, 1766620800, 21.5)).getBytes(StandardCharsets.UTF_8);
        // two whole numbers and a float, 4 bytes each
        ByteBuffer asBytes = ByteBuffer.allocate(12).order(ByteOrder.LITTLE_ENDIAN).putInt(1201).putInt(1766620800).putFloat(21.5f);
        StringJoiner hex = new StringJoiner(" ");
        for (byte b : asBytes.array()) hex.add("%02x".formatted(b));
        System.out.println(asText.length + " bytes as JSON, " + asBytes.capacity() + " bytes packed: " + hex);
    }
}
