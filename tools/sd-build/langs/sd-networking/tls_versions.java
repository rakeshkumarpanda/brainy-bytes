//@note The certificate comes from keytool, a command that is part of the JDK, so openssl is not needed. Java loads and compiles its TLS code during the first handshakes, which takes longer than the handshake itself, so the program first makes some connections that it does not measure. These go straight to the server and not through the relay.
//@varies The TLS library of Java writes the names of the ciphers in its own way, and each handshake takes about 10 ms longer, because the code for the keys is still slow in a program that has just started. The number of round trips is the same.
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
    //@ The relay listens on PORT and passes bytes to the TLS server on PORT + 1.
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    //@ Each direction adds 25 ms, so one round trip costs 50 ms.
    static final int ONE_WAY = 25;
    static final InetAddress HERE = InetAddress.getLoopbackAddress();
    static final char[] PASSWORD = "secret".toCharArray();

    // 1. a throwaway certificate for localhost, made with the keytool command
    static KeyStore certificate() throws Exception {
        Path file = Files.createTempDirectory("tls").resolve("server.p12");
        //@ A throwaway certificate for localhost, made with the keytool command.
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
                //@ Each chunk is stamped with the moment it may be delivered, 25 ms later, like on a long cable.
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
            //@ The client allows only one TLS version, to compare the two.
            socket.setEnabledProtocols(new String[] {version});
            long t0 = System.nanoTime();
            //@ startHandshake performs the whole TLS handshake. Its time is the handshake cost.
            socket.startHandshake();
            long t1 = System.nanoTime();
            //@ The request and the reply take one more round trip in both versions.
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
        //@ The server side: an SSL context with the certificate and the key.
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
