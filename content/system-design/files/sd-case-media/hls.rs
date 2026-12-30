// 8.8 Design video streaming and file sync
// Program "hls" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 hls.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A tiny streaming service: cut a film into pieces, make three sizes, and play it over real HTTP.
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::Path;
use std::process::Command;
use std::{env, error::Error, fs, io, thread};

type Res<T> = Result<T, Box<dyn Error>>;

struct Size {
    name: &'static str,
    w: u32,
    h: u32,
    kbps: u32, // kbit per second
}

const LADDER: [Size; 3] = [
    Size { name: "144p", w: 256, h: 144, kbps: 100 },
    Size { name: "240p", w: 426, h: 240, kbps: 250 },
    Size { name: "360p", w: 640, h: 360, kbps: 600 },
];

/// Runs ffmpeg. The words of the command stand in one text with spaces between them.
fn ffmpeg(args: &str) -> Res<()> {
    let status = Command::new("ffmpeg").args(["-loglevel", "error"]).args(args.split_whitespace()).status()?;
    if status.success() { Ok(()) } else { Err("ffmpeg failed".into()) }
}

fn encode(home: &Path) -> Res<()> {
    let film = home.join("upload.mp4"); // 12 seconds, drawn by ffmpeg itself
    let film = film.display();
    ffmpeg(&format!("-f lavfi -i testsrc2=size=640x360:rate=24:duration=12 -c:v libx264 -preset ultrafast {film}"))?;
    let mut main = String::from("#EXTM3U\n");
    for Size { name, w, h, kbps } in LADDER {
        fs::create_dir(home.join(name))?;
        ffmpeg(&format!(
            "-i {film} -vf scale={w}:{h} -c:v libx264 -preset veryfast -b:v {kbps}k -maxrate {kbps}k -bufsize {kbps}k
             -g 48 -keyint_min 48 -sc_threshold 0 -f hls -hls_time 2 -hls_playlist_type vod {}",
            home.join(name).join("list.m3u8").display()
        ))?;
        main += &format!("#EXT-X-STREAM-INF:BANDWIDTH={},RESOLUTION={w}x{h}\n{name}/list.m3u8\n", kbps * 1200);
    }
    fs::write(home.join("film.m3u8"), main)?;
    Ok(())
}

fn serve(mut line: TcpStream, home: &Path) -> io::Result<()> {
    let mut lines = BufReader::new(line.try_clone()?).lines();
    let first = lines.next().unwrap_or(Ok(String::new()))?;
    while lines.next().transpose()?.is_some_and(|header| !header.is_empty()) {}
    let path = first.split(' ').nth(1).unwrap_or("/").trim_start_matches('/');
    let file = if path.contains("..") { None } else { fs::read(home.join(path)).ok() };
    let (status, data) = file.map_or(("404 Not Found", vec![]), |data| ("200 OK", data));
    write!(line, "HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", data.len())?;
    line.write_all(&data)
}

fn get(port: u16, path: &str) -> Res<Vec<u8>> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    write!(line, "GET /{path} HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")?;
    let mut answer = Vec::new();
    line.read_to_end(&mut answer)?;
    let end = answer.windows(4).position(|four| four == b"\r\n\r\n").ok_or("no answer")?;
    if !answer.starts_with(b"HTTP/1.1 200") {
        return Err(format!("{path} is not there").into());
    }
    Ok(answer.split_off(end + 4))
}

// net: kbit per second that the line gives for each piece
fn play(port: u16, net: [u32; 6]) -> Res<String> {
    let mut speed = net[0];
    let mut shown = Vec::new();
    for (n, now) in net.into_iter().enumerate() {
        let fits = LADDER.iter().rfind(|size| f64::from(size.kbps) * 1.2 <= f64::from(speed) * 0.8);
        let choice = fits.map_or("144p", |size| size.name);
        get(port, &format!("{choice}/list{n}.ts"))?; // any size can follow any other, the cuts are at the same second
        shown.push(choice);
        speed = now; // measured while loading, used for the next piece
    }
    Ok(shown.join(" "))
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let home = env::temp_dir().join(format!("film-{}", std::process::id()));
    fs::create_dir(&home)?;
    encode(&home)?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let folder = home.clone();
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(e) = serve(line, &folder) {
                eprintln!("{e}");
            }
        }
    });

    println!("{}", String::from_utf8(get(port, "film.m3u8")?)?);
    println!("{}", String::from_utf8(get(port, "144p/list.m3u8")?)?);
    for Size { name, .. } in LADDER {
        let list = String::from_utf8(get(port, &format!("{name}/list.m3u8"))?)?;
        let pieces: Vec<&str> = list.lines().filter(|line| line.ends_with(".ts")).collect();
        let mut bytes = 0;
        for piece in &pieces {
            bytes += get(port, &format!("{name}/{piece}"))?.len();
        }
        println!("{name}: {} pieces, {} KB", pieces.len(), bytes / 1000);
    }
    println!("good line:     {}", play(port, [2000; 6])?);
    println!("train, tunnel: {}", play(port, [2000, 2000, 300, 150, 1500, 1500])?);
    fs::remove_dir_all(home)?;
    Ok(())
}
