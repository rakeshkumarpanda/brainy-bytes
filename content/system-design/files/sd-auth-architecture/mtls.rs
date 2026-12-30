// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "mtls" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rcgen rustls rustls-webpki time in it.
// Save the file as src/main.rs and run it with cargo run.

// Mutual TLS: both sides show a certificate, and the service lets in only the callers on its list. Certificates live one hour.
use rcgen::{BasicConstraints, CertificateParams, DnType, IsCa, Issuer, KeyPair, KeyUsagePurpose, SanType};
use rustls::crypto::CryptoProvider;
use rustls::pki_types::{CertificateDer, PrivateKeyDer, ServerName};
use rustls::server::WebPkiClientVerifier;
use rustls::{AlertDescription, ClientConfig, ClientConnection, RootCertStore, ServerConfig, ServerConnection, Stream};
use std::io::{ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, sync::Arc, thread};
use time::{Duration, OffsetDateTime};
use webpki::EndEntityCert;

type Res<T> = Result<T, Box<dyn Error>>;
type Papers = (CertificateDer<'static>, PrivateKeyDer<'static>);

fn paper(name: &str, start: i64, end: i64) -> CertificateParams {
    let mut paper = CertificateParams::default();
    paper.distinguished_name.push(DnType::CommonName, name);
    paper.not_before = OffsetDateTime::now_utc() + Duration::hours(start) - Duration::MINUTE;
    paper.not_after = OffsetDateTime::now_utc() + Duration::hours(end);
    paper
}

struct Authority {
    issuer: Issuer<'static, KeyPair>,
    roots: Arc<RootCertStore>,
}

impl Authority {
    fn new(title: &str) -> Res<Self> {
        let mut paper = paper(title, 0, 24);
        paper.is_ca = IsCa::Ca(BasicConstraints::Constrained(0));
        paper.key_usages = vec![KeyUsagePurpose::KeyCertSign, KeyUsagePurpose::CrlSign];
        let key = KeyPair::generate()?;
        let mut roots = RootCertStore::empty();
        roots.add(paper.self_signed(&key)?.der().clone())?;
        Ok(Self { issuer: Issuer::new(paper, key), roots: roots.into() })
    }

    // the name of a workload, in the form of SPIFFE
    fn workload(&self, who: &str, start: i64, end: i64) -> Res<Papers> {
        let mut paper = paper(who, start, end);
        let name = format!("spiffe://shop.internal/{who}");
        paper.subject_alt_names = vec![SanType::URI(name.try_into()?), SanType::DnsName(who.try_into()?)];
        let key = KeyPair::generate()?;
        let cert = paper.signed_by(&key, &self.issuer)?;
        Ok((cert.der().clone(), PrivateKeyDer::try_from(key.serialize_der())?))
    }
}

fn answer(mut raw: TcpStream, config: &Arc<ServerConfig>, allowed: &str) -> Res<()> {
    let mut tls = ServerConnection::new(config.clone())?;
    let shaken = tls.complete_io(&mut raw); // when the papers are bad, this sends an alarm to the caller
    shaken?;
    let papers = tls.peer_certificates().ok_or("no certificate")?;
    let who = EndEntityCert::try_from(&papers[0])?.valid_uri_names().next().unwrap_or("nobody").to_string();
    let text = if who == allowed { "200 paid".into() } else { format!("403 {who} may not call payments") };
    let mut line = Stream::new(&mut tls, &mut raw);
    line.write_all(text.as_bytes())?;
    line.conn.send_close_notify();
    line.flush()?;
    Ok(())
}

fn methods() -> Arc<CryptoProvider> {
    rustls::crypto::aws_lc_rs::default_provider().into() // the encryption methods that both sides offer
}

fn call(port: u16, ca: &Authority, mine: Option<Papers>) -> Res<String> {
    let config = ClientConfig::builder_with_provider(methods()).with_safe_default_protocol_versions()?.with_root_certificates(ca.roots.clone());
    let config = match mine {
        Some((cert, key)) => config.with_client_auth_cert(vec![cert], key)?,
        None => config.with_no_client_auth(),
    };
    let mut tls = ClientConnection::new(config.into(), ServerName::try_from("payments")?)?;
    let mut raw = TcpStream::connect(("127.0.0.1", port))?;
    let mut text = String::new();
    let Err(problem) = Stream::new(&mut tls, &mut raw).read_to_string(&mut text) else { return Ok(text) };
    if problem.kind() != ErrorKind::InvalidData {
        return Err(problem.into());
    }
    let reason = match problem.downcast::<rustls::Error>()? {
        rustls::Error::AlertReceived(AlertDescription::CertificateRequired) => "a certificate is required",
        rustls::Error::AlertReceived(AlertDescription::CertificateExpired) => "expired",
        rustls::Error::AlertReceived(AlertDescription::UnknownCA) => "unknown authority",
        _ => "certificate refused",
    };
    Ok(format!("no line: {reason}"))
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").map_or(Ok(8601), |text| text.parse())?;
    let (ours, foreign) = (Authority::new("shop-ca")?, Authority::new("other-ca")?);
    let (cert, key) = ours.workload("payments", 0, 1)?;
    let verifier = WebPkiClientVerifier::builder_with_provider(ours.roots.clone(), methods()).build()?; // without it only the server shows a certificate
    let config = ServerConfig::builder_with_provider(methods()).with_safe_default_protocol_versions()?;
    let config = Arc::new(config.with_client_cert_verifier(verifier).with_single_cert(vec![cert], key)?);
    let door = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for raw in door.incoming().flatten() {
            let _ = answer(raw, &config, "spiffe://shop.internal/orders"); // a caller without good papers gets no answer
        }
    });

    println!("orders:                  {}", call(port, &ours, Some(ours.workload("orders", 0, 1)?))?);
    println!("newsletter:              {}", call(port, &ours, Some(ours.workload("newsletter", 0, 1)?))?);
    println!("without a certificate:   {}", call(port, &ours, None)?);
    println!("from another authority:  {}", call(port, &ours, Some(foreign.workload("orders", 0, 1)?))?);
    println!("yesterday's certificate: {}", call(port, &ours, Some(ours.workload("orders", -25, -24)?))?);
    Ok(())
}
