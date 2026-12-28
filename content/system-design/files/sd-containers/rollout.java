// 7.6 Containers and Kubernetes from zero
// Program "rollout" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java rollout.java (Java 21 or newer).

// A tiny Deployment and Service: three copies of a real web server are replaced while customers keep asking.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

public class Main {
    static final int FIRST = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final HttpClient CLIENT = HttpClient.newHttpClient();

    /** The web server. This part runs in a process of its own. */
    static void serve(int port, String version, long warmUp) throws IOException {
        long born = System.nanoTime();
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/", exchange -> {
            boolean warm = System.nanoTime() - born > warmUp * 1_000_000;       // it loads its data first
            byte[] text = version.getBytes();
            exchange.sendResponseHeaders(warm ? 200 : 503, text.length);
            exchange.getResponseBody().write(text);
            exchange.close();
        });
        server.start();
    }

    record Answer(int status, String text) {}

    static Answer ask(int port) throws InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port)).timeout(Duration.ofSeconds(1)).build();
        try {
            var response = CLIENT.send(request, BodyHandlers.ofString());
            return new Answer(response.statusCode(), response.body());
        } catch (IOException e) {
            return new Answer(0, "");
        }
    }

    static class Pod {
        static int count = 0;
        final int port = FIRST + count++ % 8;
        final Process process;

        Pod(String version) throws IOException {
            String java = ProcessHandle.current().info().command().orElse("java");
            process = new ProcessBuilder(java, "-cp", System.getProperty("java.class.path"), "Main", "" + port, version, "600")
                    .inheritIO().start();
        }

        boolean ready() throws InterruptedException {
            return ask(port).status() == 200;                                   // the readiness probe
        }

        void waitReady() throws InterruptedException {
            while (!ready()) Thread.sleep(50);
        }

        void stop() throws InterruptedException {
            process.destroy();                                                  // this sends SIGTERM
            process.waitFor();
        }
    }

    /** Walks round the list until somebody interrupts it, and counts the answers. */
    static class Customers implements Runnable {
        final List<Pod> listed;
        int v1, v2, bad;

        Customers(List<Pod> listed) {
            this.listed = listed;
        }

        @Override
        public void run() {
            try {
                for (int n = 1; ; n++) {
                    var answer = ask(listed.get(n % listed.size()).port);
                    if (answer.status() != 200) bad++;
                    else if (answer.text().equals("v1")) v1++;
                    else v2++;
                    Thread.sleep(10);
                }
            } catch (InterruptedException e) {
                // the rollout is over
            }
        }
    }

    static Customers rollout(boolean careful) throws IOException, InterruptedException {
        var pods = List.of(new Pod("v1"), new Pod("v1"), new Pod("v1"));
        for (Pod p : pods) p.waitReady();
        var listed = new CopyOnWriteArrayList<>(pods);                          // the Service: who may get requests
        var customers = new Customers(listed);
        var walking = Thread.startVirtualThread(customers);

        for (Pod old : pods) {                                                  // one after another
            var fresh = new Pod("v2");
            if (careful) fresh.waitReady();                                     // only a warm copy is put on the list
            listed.set(listed.indexOf(old), fresh);
            Thread.sleep(200);                                                  // let running requests finish
            old.stop();
        }
        Thread.sleep(300);
        walking.interrupt();
        walking.join();
        for (Pod p : listed) p.stop();
        return customers;
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            serve(Integer.parseInt(args[0]), args[1], Long.parseLong(args[2]));
            return;
        }
        for (boolean careful : new boolean[] {false, true}) {
            var seen = rollout(careful);
            System.out.println((careful ? "with a readiness probe:   " : "without a readiness probe:")
                    + " served by v1 and by v2: " + (seen.v1 > 0 && seen.v2 > 0)
                    + "   failed requests: " + (seen.bad == 0 ? "none" : seen.bad > 20 ? "dozens" : seen.bad));
        }
        CLIENT.close();
    }
}
