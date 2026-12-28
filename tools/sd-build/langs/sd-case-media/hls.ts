//@note Node.js has no ready server for a folder of files, so this one reads the file and sends it, which is one line. The same tool ffmpeg does the work with the film.
//@varies ffmpeg shares the work among several threads, so the sizes of the pieces differ by a few kilobytes from run to run, also in Python.
// A tiny streaming service: cut a film into pieces, make three sizes, and play it over real HTTP.
import { execFileSync } from "node:child_process";
import { once } from "node:events";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import http from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const home = mkdtempSync(join(tmpdir(), "film-"));
const film = join(home, "upload.mp4");                    // 12 seconds, drawn by ffmpeg itself
const ffmpeg = (...args: string[]) => execFileSync("ffmpeg", ["-loglevel", "error", ...args]);
ffmpeg("-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=12", "-c:v", "libx264", "-preset", "ultrafast", film);

//@ The encoding ladder, small enough for a quick test.
const ladder = [                                          // kbps: kbit per second
  { name: "144p", w: 256, h: 144, kbps: 100 }, { name: "240p", w: 426, h: 240, kbps: 250 }, { name: "360p", w: 640, h: 360, kbps: 600 }];
const main = ["#EXTM3U"];
for (const { name, w, h, kbps } of ladder) {
  mkdirSync(join(home, name));
  ffmpeg("-i", film, "-vf", `scale=${w}:${h}`, "-c:v", "libx264", "-preset", "veryfast",
    //@ A key frame every 48 pictures, so every 2 seconds, in all sizes at the same place.
    "-b:v", `${kbps}k`, "-maxrate", `${kbps}k`, "-bufsize", `${kbps}k`, "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
    //@ ffmpeg writes the pieces and the playlist of this size.
    "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", join(home, name, "list.m3u8"));
  //@ The main playlist names the peak speed of each size. We add 20 percent for safety.
  main.push(`#EXT-X-STREAM-INF:BANDWIDTH=${kbps * 1200},RESOLUTION=${w}x${h}`, `${name}/list.m3u8`);
}
writeFileSync(join(home, "film.m3u8"), main.join("\n") + "\n");

const server = http.createServer(async (request, response) => {
  const { pathname } = new URL(request.url!, "http://localhost");             // URL also takes every .. out of the path
  await readFile(join(home, pathname)).then((data) => response.end(data), () => response.writeHead(404).end());
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function get(path: string): Promise<Buffer> {
  const answer = await fetch(`http://127.0.0.1:${PORT}/${path}`);
  if (!answer.ok) throw new Error(`${path}: ${answer.status}`);
  return Buffer.from(await answer.arrayBuffer());
}

console.log(String(await get("film.m3u8")));
console.log(String(await get("144p/list.m3u8")));
for (const { name } of ladder) {
  const pieces = String(await get(`${name}/list.m3u8`)).match(/^\S+\.ts$/gm) ?? [];
  let bytes = 0;
  for (const piece of pieces) bytes += (await get(`${name}/${piece}`)).length;
  console.log(`${name}: ${pieces.length} pieces, ${Math.floor(bytes / 1000)} KB`);
}

async function play(net: number[]): Promise<string[]> {   // net: kbit per second that the line gives for each piece
  let speed = net[0];
  const shown: string[] = [];
  for (const [n, now] of net.entries()) {
    //@ Take the best size that needs at most 80 percent of the measured speed.
    const choice = ladder.findLast((size) => size.kbps * 1.2 <= speed * 0.8)?.name ?? "144p";
    //@ The heart of adaptive streaming: the size changes, the number of the piece goes on.
    await get(`${choice}/list${n}.ts`);                   // any size can follow any other, the cuts are at the same second
    shown.push(choice);
    speed = now;                                          // measured while loading, used for the next piece
  }
  return shown;
}

console.log("good line:    ", ...await play(Array(6).fill(2000)));
console.log("train, tunnel:", ...await play([2000, 2000, 300, 150, 1500, 1500]));
server.close();
