# 8.8 Design video streaming and file sync
# Program "hls.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A tiny streaming service: cut a film into pieces, make three sizes, and play it over real HTTP.
import functools
import os
import pathlib
import re
import subprocess
import tempfile
import threading
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
home = pathlib.Path(tempfile.mkdtemp())
film = home / "upload.mp4"                                     # 12 seconds, drawn by ffmpeg itself
subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=12",
                "-c:v", "libx264", "-preset", "ultrafast", str(film)], check=True)

ladder = {"144p": (256, 144, 100), "240p": (426, 240, 250), "360p": (640, 360, 600)}        # width, height, kbit per second
main = ["#EXTM3U"]
for name, (w, h, kbps) in ladder.items():
    (home / name).mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(film), "-vf", f"scale={w}:{h}", "-c:v", "libx264", "-preset", "veryfast",
                    "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{kbps}k", "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
                    "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", str(home / name / "list.m3u8")], check=True)
    main += [f"#EXT-X-STREAM-INF:BANDWIDTH={kbps * 1200},RESOLUTION={w}x{h}", f"{name}/list.m3u8"]
(home / "film.m3u8").write_text("\n".join(main) + "\n")


class Files(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Files, directory=str(home)))
threading.Thread(target=server.serve_forever, daemon=True).start()


def get(path):
    return urllib.request.urlopen(f"http://127.0.0.1:{PORT}/{path}").read()


print(get("film.m3u8").decode())
print(get("144p/list.m3u8").decode())
for name in ladder:
    sizes = [len(get(f"{name}/{piece}")) for piece in re.findall(r"^\S+\.ts$", get(f"{name}/list.m3u8").decode(), re.M)]
    print(f"{name}: {len(sizes)} pieces, {sum(sizes) // 1000} KB")


def play(net):                                                 # net: kbit per second that the line gives for each piece
    speed, shown = net[0], []
    for n, now in enumerate(net):
        fits = [k for k, (_, _, kbps) in ladder.items() if kbps * 1.2 <= speed * 0.8]
        choice = fits[-1] if fits else "144p"
        get(f"{choice}/list{n}.ts")                            # any size can follow any other, the cuts are at the same second
        shown.append(choice)
        speed = now                                            # measured while loading, used for the next piece
    return shown


print("good line:    ", *play([2000] * 6))
print("train, tunnel:", *play([2000, 2000, 300, 150, 1500, 1500]))
server.shutdown()
