//@note Java has shutdown hooks for the signal, threads that run when the process is asked to end. The process is over when they are done. The program starts itself as a second process, and a line of output tells that the copy is ready.
//@varies In the row finish the answer after cut off is mostly none here, because the door closes between two requests. It is some when a request stands in the waiting line of the operating system in the very moment in which the door closes.
// A real server process gets a real SIGTERM while requests arrive. A second copy takes over.
// The client plays the load balancer, and hears of the stop only half a second later.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.ConnectException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));

    static void pause(long millis) {
        try {
            Thread.sleep(millis);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static void serve(int port, String how) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/", exchange -> {
            pause(200);                                               // every request takes 0.2 s
            exchange.sendResponseHeaders(200, 2);
            exchange.getResponseBody().write("ok".getBytes());
            exchange.close();
        });
        //@ Leaving happens in a thread of its own, so that the server can go on meanwhile.
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            //@ The careless way: the process ends in the middle of its sentences.
            if (how.equals("at once")) Runtime.getRuntime().halt(1);  // gone, in the middle of everything
            //@ Keep serving until the news has reached everyone.
            if (how.equals("wait and finish")) pause(800);            // the news needs time to spread
            //@ The door closes. Requests that are inside go on, and the server waits up to 1 second for them. Then the program ends.
            server.stop(1);
        }));
        server.start();
        System.out.println("ready");
    }

    static Process start(int port, String how) throws IOException {
        String java = ProcessHandle.current().info().command().orElse("java");
        Process copy = new ProcessBuilder(java, "-cp", System.getProperty("java.class.path"), "Main", "" + port, how)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        copy.inputReader().readLine();                                // wait until it is ready
        return copy;
    }

    static String ask(int port) throws InterruptedException {
        try (var client = HttpClient.newHttpClient()) {               // a new connection for every request
            var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/")).timeout(Duration.ofSeconds(5))
                    .POST(BodyPublishers.noBody()).build();       // the client would secretly repeat a GET that is cut off
            client.send(request, BodyHandlers.ofString());
            return "served";
        } catch (ConnectException e) {
            return "refused";
        } catch (IOException e) {
            return "cut off";
        }
    }

    static String some(List<String> results, String what) { return results.contains(what) ? "some" : "none"; }

    static void story(String how) throws IOException, InterruptedException, ExecutionException {
        Process old = start(PORT, how), fresh = start(PORT + 3, how);
        List<Future<String>> people = new ArrayList<>();
        List<String> results = new ArrayList<>();
        try (var threads = Executors.newVirtualThreadPerTaskExecutor()) {
            long begin = System.nanoTime();
            boolean told = false;
            for (double now = 0; now < 1.5; now = (System.nanoTime() - begin) / 1e9) {
                if (now > 0.4 && !told) {
                    old.destroy();                                    // this sends SIGTERM
                    told = true;
                }
                //@ The balancer sends to the old copy until 0.9 seconds, although the signal came at 0.4.
                int target = now < 0.9 ? PORT : PORT + 3;             // the balancer knows it 0.5 s after the signal
                people.add(threads.submit(() -> ask(target)));
                Thread.sleep(50);
            }
            for (var person : people) results.add(person.get());
        }
        old.waitFor();
        fresh.destroyForcibly().waitFor();
        System.out.printf("%-16s refused: %s, cut off: %s, all requests served: %b%n",
                how, some(results, "refused"), some(results, "cut off"), results.stream().allMatch("served"::equals));
    }

    public static void main(String[] args) throws Exception {
        if (args.length > 0) {
            serve(Integer.parseInt(args[0]), args[1]);
            return;
        }
        for (String how : new String[] {"at once", "finish", "wait and finish"}) story(how);
    }
}
