//@note The crate tokio gives the connections and light tasks in place of threads. Its function copy_bidirectional is a complete layer 4 balancer for one connection. HTTP is only text on such a connection, so this program reads and writes it by hand. A real balancer in Rust uses a crate such as hyper.
// The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
use std::env;
use std::error::Error;
use std::io;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader, copy_bidirectional};
use tokio::net::{TcpListener, TcpStream};

type Connection = BufReader<TcpStream>;

/// Reads the lines up to the empty one. No lines means that the other side has closed.
async fn read_head(from: &mut Connection) -> io::Result<Vec<String>> {
    let mut head = Vec::new();
    loop {
        let mut line = String::new();
        if from.read_line(&mut line).await? == 0 || line == "\r\n" {
            return Ok(head);
        }
        head.push(line.trim_end().to_string());
    }
}

fn header<'a>(head: &'a [String], name: &str) -> Option<&'a str> {
    head.iter().filter_map(|line| line.split_once(": ")).find(|(key, _)| *key == name).map(|(_, value)| value)
}

async fn answer(to: &mut Connection, body: &str) -> io::Result<()> {
    let text = format!("HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{body}", body.len());
    to.write_all(text.as_bytes()).await
}

async fn get(server: &mut Connection, path: &str, more: &str) -> io::Result<String> {
    server.write_all(format!("GET {path} HTTP/1.1\r\nHost: shop\r\n{more}\r\n").as_bytes()).await?;
    let head = read_head(server).await?;
    let length = header(&head, "Content-Length").and_then(|n| n.parse().ok()).unwrap_or(0);
    let mut body = vec![0; length];
    server.read_exact(&mut body).await?;
    Ok(String::from_utf8_lossy(&body).into_owned())
}

async fn connect(port: u16) -> io::Result<Connection> {
    Ok(BufReader::new(TcpStream::connect(("127.0.0.1", port)).await?))
}

//@ Two app servers with the same code. Only the name is different.
async fn app(name: &'static str, listener: TcpListener) -> io::Result<()> {
    loop {
        let (stream, _) = listener.accept().await?;
        tokio::spawn(async move {
            let mut client = BufReader::new(stream);
            loop {
                let head = read_head(&mut client).await?;
                if head.is_empty() {
                    return io::Result::Ok(());
                }
                //@ The app reads the client address from a header, because the connection itself comes from the balancer.
                let address = header(&head, "X-Forwarded-For").unwrap_or("unknown, only the balancer");
                answer(&mut client, &format!("{name} sees client {address}")).await?;
            }
        });
    }
}

// decides once per connection, never reads the content
async fn layer4(listener: TcpListener, apps: [u16; 2]) -> io::Result<()> {
    for i in 0.. {
        let (mut client, _) = listener.accept().await?;
        //@ One decision for each connection: the first goes to A, the second to B.
        let mut server = TcpStream::connect(("127.0.0.1", apps[i % 2])).await?;
        //@ The heart of layer 4: copy the bytes in both directions, look at nothing.
        tokio::spawn(async move { copy_bidirectional(&mut client, &mut server).await });
    }
    Ok(())
}

//@ The layer 7 balancer is itself a web server for the client. It reads each request and decides again.
async fn layer7(listener: TcpListener, apps: [u16; 2]) -> io::Result<()> {
    let mut turn = 0;
    loop {
        // one client after the other is enough here, a real balancer spawns a task for each
        let (stream, address) = listener.accept().await?;
        let mut client = BufReader::new(stream);
        loop {
            let head = read_head(&mut client).await?;
            let Some(first) = head.first() else { break };
            let path = first.split(' ').nth(1).unwrap_or("/");
            //@ The balancer changes server on every request.
            let mut server = connect(apps[turn % 2]).await?;
            turn += 1;
            //@ It is also a client, and it tells the app who the real client was.
            let body = get(&mut server, path, &format!("X-Forwarded-For: {}\r\n", address.ip())).await?;
            answer(&mut client, &body).await?;
        }
    }
}

//@ The same client code talks to both balancers.
async fn client(title: &str, front: u16) -> io::Result<()> {
    println!("{title}");
    for n in 1..=2 {
        let mut balancer = connect(front).await?;
        for r in 1..=3 {
            println!("  connection {n}, request {r}: {}", get(&mut balancer, "/menu", "").await?);
        }
    }
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let front: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let apps = [front + 100, front + 200];
    let listen = |port: u16| TcpListener::bind(("127.0.0.1", port));
    tokio::spawn(app("A", listen(apps[0]).await?));
    tokio::spawn(app("B", listen(apps[1]).await?));

    let balancer = tokio::spawn(layer4(listen(front).await?, apps));
    client("layer 4 balancer", front).await?;
    balancer.abort();
    let _ = balancer.await; // now its port is free again

    tokio::spawn(layer7(listen(front).await?, apps));
    client("layer 7 balancer", front).await?;
    Ok(())
}
