// 8.8 Design video streaming and file sync
// Program "hls" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java hls.java (Java 21 or newer).

// A tiny streaming service: cut a film into pieces, make three sizes, and play it over real HTTP.
import com.sun.net.httpserver.SimpleFileServer;
import com.sun.net.httpserver.SimpleFileServer.OutputLevel;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final HttpClient HTTP = HttpClient.newHttpClient();

    record Size(String name, int w, int h, int kbps) {}                     // kbps: kbit per second

    static final List<Size> LADDER = List.of(new Size("144p", 256, 144, 100), new Size("240p", 426, 240, 250), new Size("360p", 640, 360, 600));

    static void ffmpeg(String... args) throws IOException, InterruptedException {
        List<String> command = new ArrayList<>(List.of("ffmpeg", "-loglevel", "error"));
        command.addAll(List.of(args));
        if (new ProcessBuilder(command).inheritIO().start().waitFor() != 0) throw new IOException("ffmpeg failed");
    }

    static void encode(Path home) throws IOException, InterruptedException {
        String film = home.resolve("upload.mp4").toString();                // 12 seconds, drawn by ffmpeg itself
        ffmpeg("-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=12", "-c:v", "libx264", "-preset", "ultrafast", film);
        List<String> main = new ArrayList<>(List.of("#EXTM3U"));
        for (Size size : LADDER) {
            Path folder = Files.createDirectory(home.resolve(size.name()));
            String speed = size.kbps() + "k";
            ffmpeg("-i", film, "-vf", "scale=" + size.w() + ":" + size.h(), "-c:v", "libx264", "-preset", "veryfast",
                    "-b:v", speed, "-maxrate", speed, "-bufsize", speed, "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
                    "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", folder.resolve("list.m3u8").toString());
            main.add("#EXT-X-STREAM-INF:BANDWIDTH=" + size.kbps() * 1200 + ",RESOLUTION=" + size.w() + "x" + size.h());
            main.add(size.name() + "/list.m3u8");
        }
        Files.write(home.resolve("film.m3u8"), main);
    }

    static byte[] get(String path) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/" + path)).build();
        var answer = HTTP.send(request, BodyHandlers.ofByteArray());
        if (answer.statusCode() != 200) throw new IOException(path + ": " + answer.statusCode());
        return answer.body();
    }

    static String play(int... net) throws IOException, InterruptedException {      // net: kbit per second that the line gives for each piece
        int speed = net[0];
        List<String> shown = new ArrayList<>();
        for (int n = 0; n < net.length; n++) {
            String choice = "144p";
            for (Size size : LADDER) {
                if (size.kbps() * 1.2 <= speed * 0.8) choice = size.name();
            }
            get(choice + "/list" + n + ".ts");                              // any size can follow any other, the cuts are at the same second
            shown.add(choice);
            speed = net[n];                                                 // measured while loading, used for the next piece
        }
        return String.join(" ", shown);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        Path home = Files.createTempDirectory("film");
        encode(home);
        var server = SimpleFileServer.createFileServer(new InetSocketAddress("127.0.0.1", PORT), home, OutputLevel.NONE);
        server.start();

        System.out.println(new String(get("film.m3u8")));
        System.out.println(new String(get("144p/list.m3u8")));
        for (Size size : LADDER) {
            List<String> pieces = new String(get(size.name() + "/list.m3u8")).lines().filter(line -> line.endsWith(".ts")).toList();
            int bytes = 0;
            for (String piece : pieces) bytes += get(size.name() + "/" + piece).length;
            System.out.println(size.name() + ": " + pieces.size() + " pieces, " + bytes / 1000 + " KB");
        }
        System.out.println("good line:     " + play(2000, 2000, 2000, 2000, 2000, 2000));
        System.out.println("train, tunnel: " + play(2000, 2000, 300, 150, 1500, 1500));
        server.stop(0);
    }
}
