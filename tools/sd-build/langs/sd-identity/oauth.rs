//@note HTTP is only text on a socket, so this program reads and writes it by hand, and the server answers one request after the other. The function form writes the text of a form. All values here are plain letters except the addresses, so only the colon and the slash have to be replaced. A real server in Rust uses the crate axum, and a real client the crate oauth2.
//@varies The crate serde_json sorts the names of an object, so files stands before photos of.
// OAuth 2.0 with PKCE. A print shop wants to read Asha's photos, and it never sees her password.
use base64::{Engine, prelude::BASE64_URL_SAFE_NO_PAD};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::cell::Cell;
use std::collections::{BTreeMap, HashMap};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, rc::Rc, thread};

type Res<T> = Result<T, Box<dyn Error>>;
type Form = HashMap<String, String>;

const BACK: &str = "https://print.example/back";

struct Client {
    redirect_uris: Vec<&'static str>,
}

struct Grant {
    user: &'static str,
    scope: String,
    alive: Cell<bool>,
}

struct Code {
    client: String,
    uri: String,
    challenge: String,
    used: bool,
    grant: Rc<Grant>,
}

struct Refresh {
    grant: Rc<Grant>,
    used: bool,
}

fn token<const SIZE: usize>() -> String {
    BASE64_URL_SAFE_NO_PAD.encode(rand::random::<[u8; SIZE]>())
}

fn s256(text: &str) -> String {
    BASE64_URL_SAFE_NO_PAD.encode(Sha256::digest(text))
}

fn form(parts: &[(&str, &str)]) -> String {
    let write = |(name, value): &(&str, &str)| format!("{name}={}", value.replace(':', "%3A").replace('/', "%2F"));
    parts.iter().map(write).collect::<Vec<_>>().join("&")
}

fn parse(form: &str) -> Form {
    let read = |value: &str| value.replace("%3A", ":").replace("%2F", "/");
    form.split('&').filter_map(|part| part.split_once('=')).map(|(name, value)| (name.into(), read(value))).collect()
}

/// The status, the body and perhaps an address to go to.
type Answer = (u16, Value, Option<String>);

/// What the login server remembers.
struct Servers {
    clients: HashMap<&'static str, Client>,
    codes: HashMap<String, Code>,
    access: HashMap<String, Rc<Grant>>,
    refresh: HashMap<String, Refresh>,
}

impl Servers {
    fn new_tokens(&mut self, grant: Rc<Grant>) -> Answer {
        let (a, f) = (token::<24>(), token::<24>());
        self.access.insert(a.clone(), grant.clone());
        self.refresh.insert(f.clone(), Refresh { grant: grant.clone(), used: false });
        (200, json!({"access_token": a, "token_type": "Bearer", "expires_in": 600, "refresh_token": f, "scope": grant.scope}), None)
    }

    // the browser of Asha comes here, she is logged in and says yes
    fn authorize(&mut self, q: &Form) -> Answer {
        let client = self.clients.get(q["client_id"].as_str());
        //@ Compare the whole text. When it is wrong, do not redirect at all, but show an error.
        if !client.is_some_and(|client| client.redirect_uris.contains(&q["redirect_uri"].as_str())) {
            return (400, json!({"error": "unknown address, no redirect"}), None);
        }
        let code = token::<24>();
        let grant = Rc::new(Grant { user: "asha", scope: q["scope"].clone(), alive: Cell::new(true) });
        //@ The fingerprint is stored beside the code.
        let (client, uri, challenge) = (q["client_id"].clone(), q["redirect_uri"].clone(), q["code_challenge"].clone());
        self.codes.insert(code.clone(), Code { client, uri, challenge, used: false, grant });
        let to = format!("{}?{}", q["redirect_uri"], form(&[("code", &code), ("state", &q["state"])]));
        (302, Value::Null, Some(to))
    }

    // the photo server
    fn photos(&self, path: &str, bearer: &str) -> Answer {
        match self.access.get(bearer.trim_start_matches("Bearer ")) {
            Some(grant) if !grant.alive.get() => (401, json!({"error": "invalid_token"}), None),
            None => (401, json!({"error": "invalid_token"}), None),
            Some(grant) if path == "/photos" && grant.scope.split(' ').any(|scope| scope == "photos.read") => {
                (200, json!({"photos of": grant.user, "files": 3}), None)
            }
            Some(_) => (403, json!({"error": "insufficient_scope"}), None),
        }
    }

    // called by the server of the print shop
    fn token(&mut self, q: &Form) -> Answer {
        let refuse = |why: &str| (400, json!({"error": "invalid_grant", "why": why}), None);
        if q["grant_type"] == "authorization_code" {
            let Some(c) = self.codes.get_mut(&q["code"]) else { return refuse("unknown code") };
            //@ Two people have the same code. We do not know which one is honest, so both lose.
            if c.used {
                c.grant.alive.set(false); // a code came twice: somebody has a copy, so end everything
                return refuse("code used twice");
            }
            //@ This is all of PKCE.
            if c.client != q["client_id"] || c.uri != q["redirect_uri"] || s256(&q["code_verifier"]) != c.challenge {
                return refuse("wrong verifier");
            }
            c.used = true;
            let grant = c.grant.clone();
            return self.new_tokens(grant);
        }
        let Some(f) = self.refresh.get_mut(&q["refresh_token"]) else { return refuse("unknown refresh token") };
        if f.used || !f.grant.alive.get() {
            f.grant.alive.set(false);
            return refuse("refresh token used twice");
        }
        //@ A refresh token works once and is replaced by a new one. This is called rotation.
        f.used = true;
        let grant = f.grant.clone();
        self.new_tokens(grant)
    }

    fn serve(&mut self, line: TcpStream) -> Res<()> {
        let mut reader = BufReader::new(&line);
        let mut head = vec![];
        for text in reader.by_ref().lines() {
            let text = text?;
            if text.is_empty() {
                break;
            }
            head.push(text);
        }
        let header = |name: &str| head.iter().find_map(|text| text.strip_prefix(name)).unwrap_or("");
        let mut body = vec![0; header("Content-Length: ").parse().unwrap_or(0)];
        reader.read_exact(&mut body)?;
        let target = head.first().and_then(|first| first.split(' ').nth(1)).ok_or("an empty request")?;
        let (status, body, to) = match target.split_once('?').unwrap_or((target, "")) {
            ("/authorize", query) => self.authorize(&parse(query)),
            ("/token", _) => self.token(&parse(&String::from_utf8(body)?)),
            (path, _) => self.photos(path, header("Authorization: ")),
        };
        let body = if body.is_null() { String::new() } else { body.to_string() };
        let to = to.map(|to| format!("Location: {to}\r\n")).unwrap_or_default();
        write!(&line, "HTTP/1.1 {status} Answer\r\n{to}Content-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len())?;
        Ok(())
    }
}

struct PrintShop {
    port: u16,
}

impl PrintShop {
    fn call(&self, method: &str, path: &str, form: &str, token: &str) -> Res<(u16, String)> {
        let mut line = TcpStream::connect(("127.0.0.1", self.port))?;
        let size = form.len();
        write!(line, "{method} {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer {token}\r\nContent-Length: {size}\r\n\r\n{form}")?;
        let mut text = String::new();
        line.read_to_string(&mut text)?;
        let (head, body) = text.split_once("\r\n\r\n").ok_or("no answer")?;
        let to = head.lines().find_map(|text| text.strip_prefix("Location: "));
        Ok((head.split(' ').nth(1).ok_or("no status")?.parse()?, to.unwrap_or(body).into()))
    }

    // the print shop sends the browser away
    fn begin(&self, uri: &str) -> Res<(u16, String, String)> {
        let (verifier, state) = (token::<32>(), token::<16>());
        let challenge = s256(&verifier);
        let question = form(&[
            ("response_type", "code"),
            ("client_id", "print-shop"),
            ("redirect_uri", uri),
            ("scope", "photos.read"),
            ("state", &state),
            ("code_challenge", &challenge),
            ("code_challenge_method", "S256"),
        ]);
        let (status, to) = self.call("GET", &format!("/authorize?{question}"), "", "")?;
        if status != 302 {
            return Ok((status, to, verifier));
        }
        let mut back = parse(to.split_once('?').ok_or("no answer in the address")?.1);
        //@ The return belongs to our journey.
        if back.get("state") != Some(&state) {
            return Err("this answer belongs to the question of another browser".into());
        }
        Ok((status, back.remove("code").ok_or("no code")?, verifier))
    }

    fn swap(&self, code: &str, verifier: &str) -> Res<(u16, String)> {
        let parts = [("grant_type", "authorization_code"), ("code", code), ("code_verifier", verifier), ("client_id", "print-shop"), ("redirect_uri", BACK)];
        self.call("POST", "/token", &form(&parts), "")
    }

    fn again(&self, refresh: &str) -> Res<(u16, String)> {
        self.call("POST", "/token", &form(&[("grant_type", "refresh_token"), ("refresh_token", refresh)]), "")
    }
}

fn tokens(text: &str) -> serde_json::Result<BTreeMap<String, Value>> {
    serde_json::from_str(text)
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").map_or(Ok(8601), |text| text.parse())?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        let clients = HashMap::from([("print-shop", Client { redirect_uris: vec![BACK] })]);
        let mut servers = Servers { clients, codes: HashMap::new(), access: HashMap::new(), refresh: HashMap::new() };
        for line in listener.incoming().flatten() {
            if let Err(problem) = servers.serve(line) {
                eprintln!("{problem}");
            }
        }
    });

    let shop = PrintShop { port };
    let show = |what: &str, (status, text): (u16, String)| println!("{what} {status} {text}");
    println!("the example of RFC 7636: {}", s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"));
    let (status, code, verifier) = shop.begin(BACK)?;
    println!("1 back in the browser:   {status} with a code of {} characters", code.len());
    let (status, text) = shop.swap(&code, &verifier)?;
    let t = tokens(&text)?;
    println!("2 code for tokens:       {status} {:?}", t.keys().collect::<Vec<_>>());
    let access = t["access_token"].as_str().ok_or("no token")?;
    let refresh = t["refresh_token"].as_str().ok_or("no token")?;
    show("3 the photos:           ", shop.call("GET", "/photos", "", access)?);
    show("  the mails:            ", shop.call("GET", "/mails", "", access)?);
    let (status, text) = shop.again(refresh)?;
    let t2 = tokens(&text)?;
    println!("4 a fresh pair:          {status} | new refresh token: {}", t2["refresh_token"] != t["refresh_token"]);
    show("  the old one again:    ", shop.again(refresh)?);
    show("  the photos now:       ", shop.call("GET", "/photos", "", t2["access_token"].as_str().ok_or("no token")?)?);
    let (_, code, _) = shop.begin(BACK)?;
    show("stolen code, no verifier:", shop.swap(&code, &token::<32>())?);
    let (status, text, _) = shop.begin("https://evil.example/back")?;
    println!("a foreign address:        {status} {text}");
    Ok(())
}
