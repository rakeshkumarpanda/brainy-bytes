//@note The Rust standard library has no TLS. The crate rustls is the usual choice, a TLS library written in Rust. It asks for a certificate that is marked as belonging to a server and not to an authority, so the openssl command gets one more option.
//@varies The TLS library of Rust writes or chooses the ciphers in its own way, and the times can differ by a few ms. The number of round trips is the same.
// TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
use rustls::crypto::aws_lc_rs::default_provider;
use rustls::pki_types::{CertificateDer, PrivateKeyDer, pem::PemObject};
use rustls::{ClientConfig, ClientConnection, RootCertStore, ServerConfig, ServerConnection, Stream, SupportedProtocolVersion, version};
use std::io::{self, Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream};
use std::process::Command;
use std::sync::{Arc, mpsc};
use std::time::{Duration, Instant};
use std::{env, error::Error, fs, process, thread};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

//@ Each direction adds 25 ms, so one round trip costs 50 ms.
const ONE_WAY: Duration = Duration::from_millis(25);

// 1. a throwaway certificate for localhost, made with the openssl command
fn certificate() -> Result<(CertificateDer<'static>, PrivateKeyDer<'static>)> {
    let dir = env::temp_dir().join(format!("tls-{}", process::id()));
    fs::create_dir_all(&dir)?;
    let (cert, key) = (dir.join("cert.pem"), dir.join("key.pem"));
    //@ A throwaway certificate for localhost, made with the openssl command.
    Command::new("openssl")
        .args(["req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "1"])
        .args(["-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"])
        .args(["-addext", "basicConstraints=critical,CA:FALSE"])
        .arg("-keyout").arg(&key).arg("-out").arg(&cert)
        .output()?;
    Ok((CertificateDer::from_pem_file(cert)?, PrivateKeyDer::from_pem_file(key)?))
}

// 2. a tiny HTTPS server
fn serve(backend: TcpListener, config: Arc<ServerConfig>) -> Result<()> {
    for socket in backend.incoming() {
        let (mut socket, mut session) = (socket?, ServerConnection::new(config.clone())?);
        let mut tls = Stream::new(&mut session, &mut socket);
        let _ = tls.read(&mut [0; 1000])?;
        tls.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")?;
    }
    Ok(())
}

// 3. the relay: every chunk is delivered ONE_WAY later than it was read, like a long cable
fn pipe(mut from: TcpStream, mut to: TcpStream) {
    let (sender, cable) = mpsc::channel::<(Instant, Vec<u8>)>();
    thread::spawn(move || {
        let mut buffer = vec![0; 65536];
        while let Ok(size) = from.read(&mut buffer) {
            //@ Each chunk is stamped with the moment it may be delivered, 25 ms later, like on a long cable.
            if size == 0 || sender.send((Instant::now() + ONE_WAY, buffer[..size].to_vec())).is_err() {
                break;
            }
        }
    });
    thread::spawn(move || -> io::Result<()> {
        for (due, data) in cable {
            thread::sleep(due.saturating_duration_since(Instant::now()));
            to.write_all(&data)?;
        }
        to.shutdown(Shutdown::Write)
    });
}

fn relay(front: TcpListener, backend: u16) -> io::Result<()> {
    for client in front.incoming() {
        let (client, server) = (client?, TcpStream::connect(("127.0.0.1", backend))?);
        pipe(client.try_clone()?, server.try_clone()?);
        pipe(server, client);
    }
    Ok(())
}

// 4. the client: one request with this TLS version
fn request(port: u16, trusted: &RootCertStore, version: &'static SupportedProtocolVersion) -> Result<()> {
    //@ The client allows only one TLS version, to compare the two.
    let config = ClientConfig::builder_with_provider(default_provider().into())
        .with_protocol_versions(&[version])?
        .with_root_certificates(trusted.clone())
        .with_no_client_auth();
    let mut session = ClientConnection::new(Arc::new(config), "localhost".try_into()?)?;
    let mut socket = TcpStream::connect(("127.0.0.1", port))?;
    let t0 = Instant::now();
    while session.is_handshaking() {
        //@ complete_io sends and reads until the handshake is done. Its time is the handshake cost.
        session.complete_io(&mut socket)?;
    }
    let t1 = Instant::now();
    let mut tls = Stream::new(&mut session, &mut socket);
    //@ The request and the reply take one more round trip in both versions.
    tls.write_all(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")?;
    let mut answer = [0; 1000];
    let size = tls.read(&mut answer)?;
    let (handshake, reply) = ((t1 - t0).as_secs_f64() * 1000.0, t1.elapsed().as_secs_f64() * 1000.0);
    let text = String::from_utf8_lossy(&answer[..size]);
    println!(
        "{:?}: handshake {handshake:4.0} ms = {:.1} round trips, request {reply:3.0} ms, got '{}', cipher {:?}",
        session.protocol_version().ok_or("no version")?,
        handshake / (2.0 * ONE_WAY.as_millis() as f64),
        text.lines().next().unwrap_or(""),
        session.negotiated_cipher_suite().ok_or("no cipher")?.suite()
    );
    Ok(())
}

fn main() -> Result<()> {
    //@ The relay listens on this port and passes bytes to the TLS server on the next one.
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let (cert, key) = certificate()?;
    let mut trusted = RootCertStore::empty();
    trusted.add(cert.clone())?;
    //@ The server side has the certificate and the key.
    let config = ServerConfig::builder_with_provider(default_provider().into())
        .with_safe_default_protocol_versions()?
        .with_no_client_auth()
        .with_single_cert(vec![cert], key)?;
    let backend = TcpListener::bind(("127.0.0.1", port + 1))?;
    let front = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || serve(backend, Arc::new(config)).map_err(|e| println!("the server stopped: {e}")));
    thread::spawn(move || relay(front, port + 1));

    println!("one round trip through the relay: {} ms", (2 * ONE_WAY).as_millis());
    request(port, &trusted, &version::TLS12)?;
    request(port, &trusted, &version::TLS13)
}
