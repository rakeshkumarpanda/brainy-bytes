//@note The JDK has a ready server for a folder of files, SimpleFileServer. ffmpeg runs as a process of its own, started with ProcessBuilder, and HttpClient plays the part of the phone.
//@varies ffmpeg shares the work among several threads, so the sizes of the pieces differ by a few kilobytes from run to run, also in Python.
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

    //@ The encoding ladder, small enough for a quick test.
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
                    //@ A key frame every 48 pictures, so every 2 seconds, in all sizes at the same place.
                    "-b:v", speed, "-maxrate", speed, "-bufsize", speed, "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
                    //@ ffmpeg writes the pieces and the playlist of this size.
                    "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", folder.resolve("list.m3u8").toString());
            //@ The main playlist names the peak speed of each size. We add 20 percent for safety.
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
                //@ Take the best size that needs at most 80 percent of the measured speed.
                if (size.kbps() * 1.2 <= speed * 0.8) choice = size.name();
            }
            //@ The heart of adaptive streaming: the size changes, the number of the piece goes on.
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
