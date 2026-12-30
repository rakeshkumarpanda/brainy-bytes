//@note The standard library of Rust cannot receive signals, so the program uses the crate tokio. HTTP is written by hand here, and in a real project axum does it, with a method with_graceful_shutdown. The program starts itself as a second process, and a line of output tells that the copy is ready.
//@varies In the row finish the answer after cut off changes from run to run. It is some when a request stands in the waiting line of the operating system in the very moment in which the door closes.
// A real server process gets a real SIGTERM while requests arrive. A second copy takes over.
// The client plays the load balancer, and hears of the stop only half a second later.
use std::env;
use std::io::{self, ErrorKind};
use std::process::{Stdio, exit};
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::process::{Child, Command};
use tokio::signal::unix::{SignalKind, signal};
use tokio::task::JoinSet;
use tokio::time::{Instant, sleep, timeout};

async fn work(mut stream: TcpStream) -> io::Result<()> {
    let mut head = BufReader::new(&mut stream).lines();
    while head.next_line().await?.is_some_and(|line| !line.is_empty()) {}
    sleep(Duration::from_millis(200)).await; // every request takes 0.2 s
    stream.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok").await
}

async fn serve(port: u16, how: &str) -> io::Result<()> {
    let listener = TcpListener::bind(("127.0.0.1", port)).await?;
    let mut stop = signal(SignalKind::terminate())?;
    //@ Leaving is a task of its own, so that the server can go on meanwhile.
    let leave = async {
        stop.recv().await;
        match how {
            //@ The careless way: the process ends in the middle of its sentences.
            "at once" => exit(1), // gone, in the middle of everything
            //@ Keep serving until the news has reached everyone.
            "wait and finish" => sleep(Duration::from_millis(800)).await, // the news needs time to spread
            _ => {}
        }
    };
    tokio::pin!(leave);
    println!("ready");
    let mut running = JoinSet::new();
    loop {
        tokio::select! {
            _ = &mut leave => break,
            arrived = listener.accept() => { running.spawn(work(arrived?.0)); }
        }
    }
    //@ The door closes. Requests that are inside go on.
    drop(listener); // no new requests from now on
    //@ Waits for the tasks that still work, and then the program ends.
    running.join_all().await;
    Ok(())
}

async fn start(port: u16, how: &str) -> io::Result<Child> {
    let mut copy = Command::new(env::current_exe()?).args([&port.to_string(), how]).stdout(Stdio::piped()).spawn()?;
    let says = copy.stdout.take().ok_or(ErrorKind::BrokenPipe)?;
    BufReader::new(says).lines().next_line().await?; // wait until it is ready
    Ok(copy)
}

async fn get(port: u16) -> io::Result<()> {
    let mut stream = TcpStream::connect(("127.0.0.1", port)).await?;
    stream.write_all(b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n").await?;
    let mut answer = String::new();
    stream.read_to_string(&mut answer).await?;
    if answer.ends_with("ok") { Ok(()) } else { Err(ErrorKind::UnexpectedEof.into()) }
}

async fn ask(port: u16) -> &'static str {
    match timeout(Duration::from_secs(5), get(port)).await {
        Ok(Ok(())) => "served",
        Ok(Err(error)) if error.kind() == ErrorKind::ConnectionRefused => "refused",
        _ => "cut off",
    }
}

async fn story(how: &str, port: u16) -> io::Result<()> {
    let (mut old, mut fresh) = tokio::try_join!(start(port, how), start(port + 3, how))?;
    let (mut people, begin, mut told) = (JoinSet::new(), Instant::now(), false);
    while begin.elapsed().as_secs_f64() < 1.5 {
        let now = begin.elapsed().as_secs_f64();
        if now > 0.4 && !told {
            let id = old.id().ok_or(ErrorKind::NotFound)?;
            Command::new("kill").args(["-TERM", &id.to_string()]).status().await?;
            told = true;
        }
        //@ The balancer sends to the old copy until 0.9 seconds, although the signal came at 0.4.
        let target = if now < 0.9 { port } else { port + 3 }; // the balancer knows it 0.5 s after the signal
        people.spawn(ask(target));
        sleep(Duration::from_millis(50)).await;
    }
    let results = people.join_all().await;
    old.wait().await?;
    fresh.kill().await?;
    let some = |what| if results.contains(&what) { "some" } else { "none" };
    let all = results.iter().all(|result| *result == "served");
    println!("{how:16} refused: {}, cut off: {}, all requests served: {all}", some("refused"), some("cut off"));
    Ok(())
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    if let [port, how] = args.as_slice() {
        return serve(port.parse().map_err(io::Error::other)?, how).await;
    }
    let port = env::var("SD_HTTP_PORT").ok().and_then(|port| port.parse().ok()).unwrap_or(8601);
    for how in ["at once", "finish", "wait and finish"] {
        story(how, port).await?;
    }
    Ok(())
}
