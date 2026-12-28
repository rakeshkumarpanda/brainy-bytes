//@note Threads and blocking streams are enough here, and DataInputStream has methods that read exactly 2, 4 or 8 bytes with the largest part first. In a project take the WebSocket of java.net.http for the client and Jetty, Netty or Spring for the server.
// A WebSocket by hand: the handshake, one frame in each direction, a ping and a polite goodbye.
import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.HexFormat;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    //@ Any server in the world uses this same text.
    static final String MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";         // a constant from RFC 6455
    static final int TEXT = 1, CLOSE = 8, PING = 9, PONG = 10;

    record Frame(int kind, byte[] data, boolean masked) {
        String text() {
            return new String(data);
        }
    }

    record Line(Socket socket, DataInputStream in) {
        static Line of(Socket socket) throws IOException {
            return new Line(socket, new DataInputStream(new BufferedInputStream(socket.getInputStream())));
        }

        void write(byte[] bytes) throws IOException {
            socket.getOutputStream().write(bytes);
        }

        String readHead() throws IOException {                                  // everything up to the empty line
            var head = new StringBuilder();
            while (head.indexOf("\r\n\r\n") < 0) head.append((char) in.readUnsignedByte());
            return head.toString();
        }
    }

    static String accept(String key) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-1").digest((key + MAGIC).getBytes());
            return Base64.getEncoder().encodeToString(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                                 // every Java has SHA-1
        }
    }

    static byte[] frame(int kind, byte[] data, byte[] mask) {                   // mask is null for a server
        int size = data.length;
        ByteBuffer out = ByteBuffer.allocate(size + 14);
        out.put((byte) (0x80 | kind));                                          // 0x80: this frame is the whole message
        int bit = mask != null ? 0x80 : 0;
        if (size < 126) out.put((byte) (bit | size));
        else if (size < 65536) out.put((byte) (bit | 126)).putShort((short) size);
        else out.put((byte) (bit | 127)).putLong(size);
        if (mask != null) out.put(mask);
        for (int i = 0; i < size; i++) out.put(mask != null ? (byte) (data[i] ^ mask[i % 4]) : data[i]);
        byte[] bytes = new byte[out.position()];
        out.flip().get(bytes);
        return bytes;
    }

    static Frame readFrame(DataInputStream in) throws IOException {
        int a = in.readUnsignedByte(), b = in.readUnsignedByte();
        long size = b & 127;
        if (size == 126) size = in.readUnsignedShort();
        else if (size == 127) size = in.readLong();
        boolean masked = (b & 0x80) != 0;
        byte[] mask = masked ? in.readNBytes(4) : new byte[4];
        byte[] data = in.readNBytes((int) size);
        for (int i = 0; i < data.length; i++) data[i] ^= mask[i % 4];
        return new Frame(a & 15, data, masked);
    }

    static String header(String head, String name) {
        return head.lines().filter(l -> l.startsWith(name + ": ")).map(l -> l.substring(name.length() + 2)).findFirst().orElse("");
    }

    static void serve(Socket socket) {
        try (socket) {
            Line line = Line.of(socket);
            String head = line.readHead();
            //@ The browser writes here which page has opened the line. A page cannot fake it.
            if (!header(head, "Origin").equals("https://shop.example")) {       // a browser says which page wants to connect
                line.write("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n".getBytes());
                return;
            }
            //@ From the next byte on, this connection no longer speaks HTTP.
            line.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    + "Sec-WebSocket-Accept: " + accept(header(head, "Sec-WebSocket-Key")) + "\r\n\r\n").getBytes());
            while (true) {
                Frame got = readFrame(line.in());
                switch (got.kind()) {
                    case TEXT -> {
                        System.out.println("server got '" + got.text() + "', masked: " + got.masked());
                        line.write(frame(TEXT, ("You said " + got.text()).getBytes(), null));
                        //@ The server speaks without having been asked.
                        line.write(frame(PING, "42".getBytes(), null));         // nobody asked, the server just speaks
                    }
                    case PONG -> System.out.println("server got a pong with " + got.text());
                    //@ A polite end: the other side answers the close frame, and then the line goes down.
                    case CLOSE -> {
                        line.write(frame(CLOSE, got.data(), null));
                        return;
                    }
                }
            }
        } catch (IOException e) {
            System.err.println("a line broke: " + e.getMessage());
        }
    }

    static Line hello(String origin) throws IOException {
        Line line = Line.of(new Socket("127.0.0.1", PORT));
        String key = "dGhlIHNhbXBsZSBub25jZQ==";                                // random in real life, here the example of the RFC
        line.write(("GET /chat HTTP/1.1\r\nHost: shop.example\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                + "Sec-WebSocket-Key: " + key + "\r\nSec-WebSocket-Version: 13\r\nOrigin: " + origin + "\r\n\r\n").getBytes());
        String answer = line.readHead();
        String proof = answer.lines().filter(l -> l.contains("Accept")).findFirst().orElse("");
        System.out.println(answer.lines().findFirst().orElse("") + " | " + proof);
        return line;
    }

    static byte[] randomMask() {
        //@ Real clients take four new random bytes for every frame.
        byte[] mask = new byte[4];
        new SecureRandom().nextBytes(mask);
        return mask;
    }

    public static void main(String[] args) throws IOException {
        var server = new ServerSocket(PORT, 50, InetAddress.getLoopbackAddress());
        Thread.startVirtualThread(() -> {
            try {
                while (true) {
                    Socket socket = server.accept();
                    Thread.startVirtualThread(() -> serve(socket));
                }
            } catch (IOException e) {
                // the server was closed at the end of the program
            }
        });
        hello("https://evil.example").socket().close();
        Line line = hello("https://shop.example");
        byte[] raw = frame(TEXT, "Hi".getBytes(), new byte[] {0x37, (byte) 0xFA, 0x21, 0x3D});      // the bytes of the RFC, to compare
        System.out.println("client sends the bytes " + HexFormat.ofDelimiter(" ").formatHex(raw));
        line.write(raw);
        Frame reply = readFrame(line.in());
        System.out.println("client gets (" + reply.kind() + ", '" + reply.text() + "')");
        Frame ping = readFrame(line.in());
        System.out.println("client gets a ping with " + ping.text());
        line.write(frame(PONG, ping.data(), randomMask()));
        line.write(frame(CLOSE, ByteBuffer.allocate(2).putShort((short) 1000).array(), randomMask()));
        Frame end = readFrame(line.in());
        System.out.println("client gets a close with code " + ByteBuffer.wrap(end.data()).getShort());
        System.out.println("overhead of a frame with 100 bytes from the server: " + (frame(TEXT, new byte[100], null).length - 100) + " bytes");
        server.close();
    }
}
