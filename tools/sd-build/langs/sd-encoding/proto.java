//@note A byte of Java has a sign and goes from -128 to 127, so & 0xff stands around a byte before we calculate with it. A real project lets the compiler protoc write the classes for its messages.
//@varies The unknown bytes are printed as hexadecimal numbers here, and Python prints them as text. 22 is the tag of field 4, 04 is the length, and the last four bytes are the letters of Pune.
// The wire format of Protocol Buffers by hand: numbers and texts, each with a tag in front.
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.StringJoiner;

public class Main {
    record Decoded(Map<String, Object> message, byte[] unknown) {}

    static class Reader {
        final byte[] data;
        int at = 0;

        Reader(byte[] data) {
            this.data = data;
        }

        int varint() {
            int n = 0, shift = 0;
            while (true) {
                int b = data[at++] & 0xff;
                n |= (b & 127) << shift;
                shift += 7;
                if (b < 128) return n;
            }
        }
    }

    static void varint(ByteArrayOutputStream out, int n) {
        while (n > 127) {
            out.write(n & 127 | 128);              // seven bits, and the top bit says: more follows
            n >>= 7;
        }
        out.write(n);
    }

    static byte[] encode(Map<String, Object> message, Map<String, Integer> schema) {      // schema: name -> field number
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        for (String name : message.keySet()) {
            Object value = message.get(name);
            if (value instanceof Integer number) {
                varint(out, schema.get(name) << 3 | 0);
                varint(out, number);
            } else {
                byte[] raw = value.toString().getBytes(StandardCharsets.UTF_8);
                varint(out, schema.get(name) << 3 | 2);
                varint(out, raw.length);
                out.writeBytes(raw);
            }
        }
        return out.toByteArray();
    }

    static Decoded decode(byte[] data, Map<String, Integer> schema) {
        Map<Integer, String> names = new LinkedHashMap<>();
        for (String name : schema.keySet()) names.put(schema.get(name), name);
        Map<String, Object> message = new LinkedHashMap<>();
        ByteArrayOutputStream unknown = new ByteArrayOutputStream();
        Reader in = new Reader(data);
        while (in.at < data.length) {
            int start = in.at;
            int tag = in.varint();
            int number = tag >> 3, kind = tag & 7;
            Object value = in.varint();
            if (kind == 2) {                       // the number was a length, the text follows
                int length = (Integer) value;
                value = new String(data, in.at, length, StandardCharsets.UTF_8);
                in.at += length;
            }
            if (names.containsKey(number)) message.put(names.get(number), value);
            else unknown.write(data, start, in.at - start);      // not in my schema: keep the bytes as they are
        }
        return new Decoded(message, unknown.toByteArray());
    }

    static String hex(byte[] data) {
        StringJoiner text = new StringJoiner(" ");
        for (byte b : data) text.add(String.format("%02x", b & 0xff));
        return text.toString();
    }

    static Map<String, Object> message(Object... pairs) {
        Map<String, Object> map = new LinkedHashMap<>();
        for (int i = 0; i < pairs.length; i += 2) map.put((String) pairs[i], pairs[i + 1]);
        return map;
    }

    public static void main(String[] args) {
        ByteArrayOutputStream number = new ByteArrayOutputStream();
        varint(number, 150);
        System.out.println("150 as a varint: " + hex(number.toByteArray()));
        Map<String, Integer> old = Map.of("id", 1, "name", 2);
        Map<String, Integer> fresh = Map.of("id", 1, "full_name", 2, "city", 4);     // renamed field 2, new field 4
        byte[] data = encode(message("id", 150, "full_name", "Asha", "city", "Pune"), fresh);
        System.out.println(data.length + " bytes: " + hex(data));
        Decoded seen = decode(data, old);
        System.out.println("old program sees " + seen.message() + " and keeps " + hex(seen.unknown()));

        ByteArrayOutputStream again = new ByteArrayOutputStream();
        again.writeBytes(encode(seen.message(), old));
        again.writeBytes(seen.unknown());
        System.out.println("passed on, the new program reads " + decode(again.toByteArray(), fresh).message());
        System.out.println("new program reads old data: " + decode(encode(message("id", 7, "name", "Bilal"), old), fresh).message());
        Map<String, Integer> wrong = Map.of("id", 1, "phone", 2);                    // somebody gives number 2 to another field
        System.out.println("number 2 used again: " + decode(data, wrong).message());
    }
}
