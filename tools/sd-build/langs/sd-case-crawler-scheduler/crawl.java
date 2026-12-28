//@note All four names must lead to our own little server. So the HttpClient gets it as a proxy, a helper that receives the requests for every site, and the addresses stay as they are in the program. The JDK has no reader for robots.txt, and ours knows only the rule Disallow for all robots.
// A small but complete crawler. The four sites are served by a real web server in this program, which keeps its own diary.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.ProxySelector;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Queue;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.regex.Pattern;

public class Main {
    static final InetSocketAddress ADDRESS = new InetSocketAddress("127.0.0.1", Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601")));

    record Line(String site, String path, long time) {}

    record Reply(int status, String text) {}

    static final List<Line> diary = new CopyOnWriteArrayList<>();           // the visits as the web server sees them
    static final Map<String, Map<String, String>> SITES = Map.of(
            "tea.example", Map.of("/", "/green /black http://news.example/ /basket", "/green", "tea is green /", "/black", "tea is black /",
                    "/print/green", "tea is green /", "/basket", "private"),
            "news.example", Map.of("/", "/today http://tea.example/print/green http://cal.example/2026", "/today", "rain /"));
    static final Map<String, String> ROBOTS = Map.of("tea.example", "User-agent: *\nDisallow: /basket\n");

    static Reply answer(String site, String path) {
        if (path.equals("/robots.txt")) {
            //@ The broken site cannot even tell us its rules.
            return site.equals("down.example") ? new Reply(503, "") : new Reply(200, ROBOTS.getOrDefault(site, ""));
        }
        //@ A trap: each page has a link to the next day, for ever.
        if (site.equals("cal.example")) return new Reply(200, "nothing on this day /" + (Integer.parseInt(path.substring(1)) + 1));
        String text = SITES.getOrDefault(site, Map.of()).get(path);
        return text == null ? new Reply(404, "") : new Reply(200, text);
    }

    static void serve(HttpExchange exchange) throws IOException {
        String site = exchange.getRequestHeaders().getFirst("Host"), path = exchange.getRequestURI().getPath();
        diary.add(new Line(site, path, System.nanoTime()));
        Reply reply = answer(site, path);
        byte[] body = reply.text().getBytes();
        exchange.sendResponseHeaders(reply.status(), body.length == 0 ? -1 : body.length);       // -1 means without a body
        exchange.getResponseBody().write(body);
        exchange.close();
    }

    static final HttpClient HTTP = HttpClient.newBuilder().proxy(ProxySelector.of(ADDRESS)).build();

    static HttpResponse<String> fetch(String url) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create(url)).header("User-Agent", "TeaBot").timeout(Duration.ofSeconds(5)).build();
        return HTTP.send(request, BodyHandlers.ofString());
    }

    //@ A limit for each site, the only thing that helps against traps.
    static final long GAP = 100_000_000, LIMIT = 8;                          // nanoseconds between two visits, pages for each site
    static final Pattern LINK = Pattern.compile("(?:http:/)?/\\S*"), DISALLOW = Pattern.compile("(?m)^Disallow: *(\\S+)");

    record Turn(long ready, String site) {}

    static final Map<String, Queue<String>> queues = new HashMap<>();
    static final PriorityQueue<Turn> heap = new PriorityQueue<>(Comparator.comparing(Turn::ready));
    static final Map<String, Long> rest = new HashMap<>();
    static final Map<String, List<String>> rules = new HashMap<>();          // the forbidden beginnings of paths
    static final Set<String> seen = new HashSet<>(), prints = new HashSet<>();
    static final Map<String, Integer> count = new LinkedHashMap<>(), notes = new LinkedHashMap<>();

    static void add(String url) {
        if (!seen.add(url)) return;
        String site = URI.create(url).getHost();
        queues.computeIfAbsent(site, name -> {
            heap.add(new Turn(rest.getOrDefault(name, System.nanoTime()), name));       // a site that rests keeps its rest
            return new ArrayDeque<>();
        }).add(url);
    }

    static boolean allowed(String site, String url) {
        String path = URI.create(url).getPath();
        return rules.get(site).stream().noneMatch(path::startsWith);
    }

    static void note(String what) {
        notes.merge(what, 1, Integer::sum);
    }

    /** Fetches one page and puts its links into the queues. */
    static void read(String url) throws Exception {
        var reply = fetch(url);
        //@ The check number of the content finds copies under other addresses.
        String mark = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(reply.body().getBytes()));
        if (reply.statusCode() != 200) {
            note("error");
        } else if (!prints.add(mark)) {
            note("same content");
        } else {
            note("page");
            LINK.matcher(reply.body()).results().forEach(link -> add(URI.create(url).resolve(link.group()).toString()));
        }
    }

    static void crawl() throws Exception {
        for (String what : List.of("page", "same content", "forbidden", "site limit", "error")) notes.put(what, 0);
        add("http://tea.example/");
        add("http://down.example/");
        while (!heap.isEmpty()) {
            //@ The heap gives the site that may be asked first.
            Turn turn = heap.poll();
            String site = turn.site();
            Thread.sleep(Duration.ofNanos(Math.max(0, turn.ready() - System.nanoTime())));
            boolean asked = false;
            if (!rules.containsKey(site)) {                                  // the first visit reads the house rules
                var robots = fetch("http://" + site + "/robots.txt");
                List<String> forbidden = DISALLOW.matcher(robots.body()).results().map(rule -> rule.group(1)).toList();
                //@ A server error means that everything is forbidden.
                rules.put(site, robots.statusCode() >= 500 ? List.of("/") : forbidden);
                asked = true;
            }
            Queue<String> queue = queues.get(site);
            while (!asked && !queue.isEmpty()) {
                String url = queue.remove();
                if (!allowed(site, url)) {
                    note("forbidden");
                } else if (count.getOrDefault(site, 0) >= LIMIT) {
                    note("site limit");
                } else {
                    asked = true;
                    count.merge(site, 1, Integer::sum);
                    read(url);
                }
            }
            if (asked) {
                //@ The pause begins again after each fetch.
                rest.put(site, System.nanoTime() + GAP);
                heap.add(new Turn(rest.get(site), site));
            } else {
                queues.remove(site);                                         // nothing is left, so the site leaves the heap
            }
        }
    }

    static long shortestPause() {
        long shortest = Long.MAX_VALUE;
        Map<String, Long> last = new HashMap<>();
        for (Line line : diary) {
            Long before = last.put(line.site(), line.time());
            if (before != null) shortest = Math.min(shortest, line.time() - before);
        }
        return shortest;
    }

    public static void main(String[] args) throws Exception {
        var server = HttpServer.create(ADDRESS, 0);
        server.createContext("/", Main::serve);
        server.start();
        crawl();
        server.stop(0);
        System.out.println("result: " + notes.toString().replace("=", ": "));
        System.out.println("pages fetched for each site: " + count.toString().replace("=", ": "));
        System.out.println("the web server says: shortest pause for one site at least 0.1 s: " + (shortestPause() >= GAP));
        System.out.println("the web server says: visits to /basket: " + diary.stream().filter(line -> line.path().equals("/basket")).count()
                + "   visits to down.example besides robots.txt: "
                + diary.stream().filter(line -> line.site().equals("down.example") && !line.path().equals("/robots.txt")).count());
    }
}
