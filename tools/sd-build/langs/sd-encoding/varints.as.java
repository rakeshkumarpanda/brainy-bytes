//== starter
static byte[] encode(int... numbers) {
    // your code here
    return new byte[0];
}

// a byte of Java has a sign, and b & 0xff gives a number from 0 to 255
static List<Integer> decode(byte[] data) {
    // your code here. Throw an IllegalArgumentException if the data ends inside a number
    return List.of();
}

// writes the bytes as text for the tests
static String hex(byte[] data) {
    StringBuilder text = new StringBuilder();
    for (byte b : data) text.append(String.format("%02x", b & 0xff));
    return text.toString();
}

static Object safe(byte[] data) {
    try {
        return decode(data);
    } catch (IllegalArgumentException e) {
        return "broken";
    }
}
//== solution
static byte[] encode(int... numbers) {
    List<Integer> out = new ArrayList<>();
    for (int number : numbers) {
        int n = number;
        while (n > 127) {
            out.add(n & 127 | 128);
            n = n >> 7;
        }
        out.add(n);
    }
    byte[] data = new byte[out.size()];
    for (int i = 0; i < data.length; i++) data[i] = (byte) (int) out.get(i);
    return data;
}

// a byte of Java has a sign, and b & 0xff gives a number from 0 to 255
static List<Integer> decode(byte[] data) {
    List<Integer> numbers = new ArrayList<>();
    int n = 0, shift = 0;
    for (byte b : data) {
        n |= (b & 127) << shift;
        if ((b & 0xff) > 127) {
            shift += 7;
        } else {
            numbers.add(n);
            n = 0;
            shift = 0;
        }
    }
    if (shift > 0) throw new IllegalArgumentException("the data ends inside a number");
    return numbers;
}

// writes the bytes as text for the tests
static String hex(byte[] data) {
    StringBuilder text = new StringBuilder();
    for (byte b : data) text.append(String.format("%02x", b & 0xff));
    return text.toString();
}

static Object safe(byte[] data) {
    try {
        return decode(data);
    } catch (IllegalArgumentException e) {
        return "broken";
    }
}
//== tests
hex(encode(150))
hex(encode(0, 127, 128))
decode(encode(5, 300, 2_000_000, 0))
safe(new byte[] {(byte) 0x96})
decode(new byte[0])
