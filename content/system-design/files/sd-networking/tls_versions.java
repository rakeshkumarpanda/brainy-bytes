// 1.2 Networking that changes designs
// Program "tls_versions" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java tls_versions.java (Java 21 or newer).

// TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyStore;
import java.time.Duration;
import java.util.Arrays;
import java.util.List;
import java.util.concurrent.LinkedBlockingQueue;
import javax.net.ssl.KeyManagerFactory;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManagerFactory;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int ONE_WAY = 25;
    static final InetAddress HERE = InetAddress.getLoopbackAddress();
    static final char[] PASSWORD = "secret".toCharArray();

    // 1. a throwaway certificate for localhost, made with the keytool command
    static KeyStore certificate() throws Exception {
        Path file = Files.createTempDirectory("tls").resolve("server.p12");
        new ProcessBuilder("keytool", "-genkeypair", "-alias", "server", "-keyalg", "EC", "-groupname", "secp256r1",
                "-dname", "CN=localhost", "-ext", "san=dns:localhost", "-validity", "1",
                "-keystore", file.toString(), "-storepass", new String(PASSWORD)).start().waitFor();
        return KeyStore.getInstance(file.toFile(), PASSWORD);
    }

    // 2. a tiny HTTPS server
    static void serve(ServerSocket backend) throws IOException {
        while (true) {
            try (Socket socket = backend.accept()) {
                socket.getInputStream().read(new byte[1000]);
                socket.getOutputStream().write("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok".getBytes());
            }
        }
    }

    // 3. the relay: every chunk is delivered ONE_WAY ms after it was read, like a long cable
    record Chunk(long due, byte[] data) {}

    static void pipe(Socket from, Socket to) throws IOException {
        to.setTcpNoDelay(true);                    // send every small piece at once
        var cable = new LinkedBlockingQueue<Chunk>();
        background(() -> {
            byte[] buffer = new byte[65536];
            int size;
            while ((size = from.getInputStream().read(buffer)) > 0) {
                cable.add(new Chunk(System.nanoTime() + ONE_WAY * 1_000_000L, Arrays.copyOf(buffer, size)));
            }
            cable.add(new Chunk(0, new byte[0]));
        });
        background(() -> {
            for (Chunk c = cable.take(); c.data().length > 0; c = cable.take()) {
                Thread.sleep(Duration.ofNanos(Math.max(0, c.due() - System.nanoTime())));
                to.getOutputStream().write(c.data());
            }
            to.shutdownOutput();
        });
    }

    static void relay(ServerSocket front) throws IOException {
        while (true) {
            Socket client = front.accept();
            Socket server = new Socket(HERE, PORT + 1);
            pipe(client, server);
            pipe(server, client);
        }
    }

    interface Job {
        void run() throws Exception;
    }

    static void background(Job job) {
        Thread.ofPlatform().daemon().start(() -> {
            try {
                job.run();
            } catch (Exception e) {
                System.out.println("a connection broke: " + e);
            }
        });
    }

    // 4. the client: the same request with TLS 1.2 and with TLS 1.3
    static String request(TrustManagerFactory trust, String version, int port) throws Exception {
        var context = SSLContext.getInstance("TLS");        // a new one, so no old session is used again
        context.init(null, trust.getTrustManagers(), null);
        try (var raw = new Socket(HERE, port);
             var socket = (SSLSocket) context.getSocketFactory().createSocket(raw, "localhost", port, true)) {
            raw.setTcpNoDelay(true);
            socket.setEnabledProtocols(new String[] {version});
            long t0 = System.nanoTime();
            socket.startHandshake();
            long t1 = System.nanoTime();
            socket.getOutputStream().write("GET / HTTP/1.1\r\nHost: localhost\r\n\r\n".getBytes());
            byte[] answer = new byte[1000];
            int size = socket.getInputStream().read(answer);
            long t2 = System.nanoTime();
            double handshake = (t1 - t0) / 1e6, reply = (t2 - t1) / 1e6;
            String first = new String(answer, 0, size).lines().findFirst().orElse("");
            return String.format("%s: handshake %4.0f ms = %.1f round trips, request %3.0f ms, got '%s', cipher %s",
                    socket.getSession().getProtocol(), handshake, handshake / (2 * ONE_WAY), reply, first,
                    socket.getSession().getCipherSuite());
        }
    }

    public static void main(String[] args) throws Exception {
        KeyStore store = certificate();
        var keys = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        keys.init(store, PASSWORD);
        var trust = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
        trust.init(store);
        var serverContext = SSLContext.getInstance("TLS");
        serverContext.init(keys.getKeyManagers(), null, null);
        var backend = serverContext.getServerSocketFactory().createServerSocket(PORT + 1, 50, HERE);
        var front = new ServerSocket(PORT, 50, HERE);
        background(() -> serve(backend));
        background(() -> relay(front));

        System.out.println("one round trip through the relay: " + 2 * ONE_WAY + " ms");
        var versions = List.of("TLSv1.2", "TLSv1.3");
        for (int i = 0; i < 30; i++) {
            for (String version : versions) request(trust, version, PORT + 1);      // to warm up, past the relay
        }
        for (String version : versions) System.out.println(request(trust, version, PORT));
    }
}
