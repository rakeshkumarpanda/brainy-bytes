//@note A byte of Java has a sign, so & 0xff stands around it before we calculate. The default of a field is null if there is none. A small function shows invisible characters as Python does.
// A small Avro: no names and no tags in the data. The reader needs the schema of the writer.
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.StringJoiner;

public class Main {
    record Field(String name, String kind, Object standard) {       // default is a word of the language
        Field(String name, String kind) {
            this(name, kind, null);
        }
    }

    static void number(ByteArrayOutputStream out, int value) {      // zigzag, then seven bits at a time
        int n = value >= 0 ? value << 1 : (-value << 1) - 1;
        while (n > 127) {
            out.write(n & 127 | 128);
            n >>= 7;
        }
        out.write(n);
    }

    static class Input {
        final byte[] data;
        int at = 0;

        Input(byte[] data) {
            this.data = data;
        }

        int number() {
            int n = 0, shift = 0;
            while (true) {
                int b = data[at++] & 0xff;
                n |= (b & 127) << shift;
                shift += 7;
                if (b < 128) return n % 2 == 0 ? n >> 1 : -(n + 1 >> 1);
            }
        }

        String text() {
            int length = number();
            at += length;
            return new String(data, at - length, length, StandardCharsets.UTF_8);
        }
    }

    static byte[] write(Map<String, Object> message, List<Field> schema) {
        var out = new ByteArrayOutputStream();
        for (Field field : schema) {               // the order of the schema is the order of the bytes
            Object value = message.get(field.name());
            if (field.kind().equals("int")) {
                number(out, (Integer) value);
            } else {
                byte[] raw = value.toString().getBytes(StandardCharsets.UTF_8);
                number(out, raw.length);
                out.writeBytes(raw);
            }
        }
        return out.toByteArray();
    }

    static Map<String, Object> read(byte[] data, List<Field> writer, List<Field> reader) {
        Map<String, Object> found = new LinkedHashMap<>();
        Input in = new Input(data);
        for (Field field : writer) {               // walk through the bytes with the writer's schema
            if (field.kind().equals("int")) found.put(field.name(), in.number());
            else found.put(field.name(), in.text());
        }
        Map<String, Object> result = new LinkedHashMap<>();
        for (Field field : reader) {               // then answer in the shape that the reader expects
            Object value = found.getOrDefault(field.name(), field.standard());
            if (value == null) throw new IllegalArgumentException("no value and no default for " + field.name());
            result.put(field.name(), value);
        }
        return result;
    }

    static String hex(byte[] data) {
        var text = new StringJoiner(" ");
        for (byte b : data) text.add(String.format("%02x", b & 0xff));
        return text.toString();
    }

    static String show(Map<String, Object> message) {
        var text = new StringBuilder();
        for (char c : message.toString().replace("=", ": ").toCharArray()) {
            if (c < ' ') text.append(String.format("\\x%02x", (int) c));
            else text.append(c);
        }
        return text.toString();
    }

    public static void main(String[] args) {
        List<Field> spec = List.of(new Field("a", "int"), new Field("b", "string"));
        System.out.println("spec example: " + hex(write(Map.of("a", 27, "b", "foo"), spec)));
        Field id = new Field("id", "int"), name = new Field("name", "string");
        List<Field> v1 = List.of(id, name);
        List<Field> v2 = List.of(id, name, new Field("city", "string", "unknown"));
        List<Field> v3 = List.of(name, id, new Field("age", "int"));
        byte[] old = write(Map.of("id", 27, "name", "Asha"), v1);
        byte[] fresh = write(Map.of("id", 27, "name", "Asha", "city", "Pune"), v2);
        System.out.println("old data, new reader: " + show(read(old, v1, v2)));
        System.out.println("new data, old reader: " + show(read(fresh, v2, v1)));
        try {
            read(old, v1, v3);
        } catch (IllegalArgumentException e) {
            System.out.println("a new field without a default: " + e.getMessage());
        }
        List<Field> swapped = List.of(name, id);
        byte[] small = write(Map.of("id", 2, "name", "Asha"), v1);
        System.out.println("read with the wrong schema: " + show(read(small, swapped, v1)));
    }
}
