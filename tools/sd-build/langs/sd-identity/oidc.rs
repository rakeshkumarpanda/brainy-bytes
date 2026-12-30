//@note The crate aws-lc-rs makes the RSA keys and signatures. The function check returns a Result whose Err carries the reason, and the question mark ends it at the first problem. In a project take the crate openidconnect.
// OpenID Connect: the login server signs an ID token, and the shop checks every part of it before it believes a word.
use aws_lc_rs::rand::SystemRandom;
use aws_lc_rs::rsa::{KeyPair, KeySize};
use aws_lc_rs::signature::{KeyPair as _, RSA_PKCS1_2048_8192_SHA256, RSA_PKCS1_SHA256, UnparsedPublicKey};
use base64::{Engine, prelude::BASE64_URL_SAFE_NO_PAD};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use std::collections::HashMap;
use std::error::Error;

type Res<T> = Result<T, Box<dyn Error>>;

const ISSUER: &str = "https://login.example";
const CLIENT: &str = "tea-shop";
const NOW: u64 = 1_000_000;

#[derive(Serialize, Deserialize)]
struct Head {
    alg: String,
    kid: String,
}

#[derive(Serialize, Deserialize)]
struct Claims {
    iss: String,
    aud: String,
    sub: String,
    email: String,
    email_verified: bool,
    iat: u64,
    exp: u64,
    nonce: String,
}

fn b64(data: impl AsRef<[u8]>) -> String {
    BASE64_URL_SAFE_NO_PAD.encode(data)
}

fn read<T: DeserializeOwned>(part: &str) -> Result<T, String> {
    let data = BASE64_URL_SAFE_NO_PAD.decode(part).map_err(|_| "not a token")?;
    serde_json::from_slice(&data).map_err(|_| "not a token".into())
}

#[derive(Default)]
struct LoginServer {
    keys: HashMap<String, KeyPair>,
    current: String,
}

impl LoginServer {
    fn new() -> Res<Self> {
        let mut server = Self::default();
        server.rotate("2026-11")?;
        Ok(server)
    }

    fn rotate(&mut self, kid: &str) -> Res<()> {
        self.keys.insert(kid.into(), KeyPair::generate(KeySize::Rsa2048)?);
        self.current = kid.into();
        Ok(())
    }

    //@ Public keys at a public address. In real life this is a JSON document.
    // a public address, everybody may read it
    fn jwks(&self) -> HashMap<String, Vec<u8>> {
        self.keys.iter().map(|(kid, pair)| (kid.clone(), pair.public_key().as_ref().to_vec())).collect()
    }

    fn id_token(&self, nonce: &str, change: impl Fn(&mut Claims)) -> Res<String> {
        let mut claims = Claims {
            iss: ISSUER.into(),
            aud: CLIENT.into(),
            sub: "u-81723".into(),
            email: "asha@mail.example".into(),
            email_verified: true,
            iat: NOW,
            exp: NOW + 300,
            nonce: nonce.into(),
        };
        change(&mut claims);
        let head = Head { alg: "RS256".into(), kid: self.current.clone() };
        let body = b64(serde_json::to_vec(&head)?) + "." + &b64(serde_json::to_vec(&claims)?);
        let pair = &self.keys[&self.current];
        let mut sig = vec![0; pair.public_modulus_len()];
        pair.sign(&RSA_PKCS1_SHA256, &SystemRandom::new(), body.as_bytes(), &mut sig)?;
        Ok(format!("{body}.{}", b64(sig)))
    }
}

#[derive(Default)]
struct Shop {
    known: HashMap<String, Vec<u8>>,
    fetched: u32,
    accounts: HashMap<(String, String), usize>,
}

impl Shop {
    fn key(&mut self, login: &LoginServer, kid: &str) -> Option<&Vec<u8>> {
        //@ This is how a change of keys arrives at the shop without anybody typing anything.
        // an unknown key: look once at the address of the issuer
        if !self.known.contains_key(kid) {
            self.known = login.jwks();
            self.fetched += 1;
        }
        self.known.get(kid)
    }

    fn check(&mut self, login: &LoginServer, token: &str, nonce: &str) -> Result<Claims, String> {
        let (body, sig) = token.rsplit_once('.').ok_or("not a token")?;
        let (head, payload) = body.split_once('.').ok_or("not a token")?;
        let (head, payload): (Head, Claims) = (read(head)?, read(payload)?);
        let key = self.key(login, &head.kid).filter(|_| head.alg == "RS256").ok_or("method or key")?;
        let sig = BASE64_URL_SAFE_NO_PAD.decode(sig).map_err(|_| "signature")?;
        UnparsedPublicKey::new(&RSA_PKCS1_2048_8192_SHA256, key).verify(body.as_bytes(), &sig).map_err(|_| "signature")?;
        if payload.iss != ISSUER {
            return Err("issuer".into());
        }
        //@ The question that access tokens could not answer.
        if payload.aud != CLIENT {
            return Err(format!("made for {}", payload.aud));
        }
        if NOW >= payload.exp {
            return Err("too old".into());
        }
        //@ The token must belong to the journey that this browser has begun.
        if payload.nonce != nonce {
            return Err("belongs to another login".into());
        }
        Ok(payload)
    }

    fn enter(&mut self, login: &LoginServer, token: &str, nonce: &str) -> String {
        let payload = match self.check(login, token, nonce) {
            Ok(payload) => payload,
            Err(reason) => return format!("refused: {reason}"),
        };
        //@ The one key that stays the same.
        let who = (payload.iss, payload.sub); // this pair is the person, not the mail address
        let next = self.accounts.len() + 1;
        let number = *self.accounts.entry(who).or_insert(next);
        format!("account {number}{}", if number == next { " (new)" } else { "" })
    }
}

fn main() -> Res<()> {
    let mut login = LoginServer::new()?;
    let mut shop = Shop::default();
    let n = b64(rand::random::<[u8; 16]>());
    let mut show = |what: &str, login: &LoginServer, token: String| println!("{what:23} {}", shop.enter(login, &token, &n));
    show("first visit:", &login, login.id_token(&n, |_| ())?);
    show("new mail address:", &login, login.id_token(&n, |c| c.email = "asha.new@mail.example".into())?);
    show("same mail, other person:", &login, login.id_token(&n, |c| c.sub = "u-99001".into())?);
    show("made for another shop:", &login, login.id_token(&n, |c| c.aud = "photo-app".into())?);
    show("another login attempt:", &login, login.id_token("somebody-elses", |_| ())?);
    show("yesterday:", &login, login.id_token(&n, |c| c.exp = NOW - 86400)?);
    login.rotate("2026-12")?;
    let token = login.id_token(&n, |_| ())?;
    println!("after a key change:     {} | keys fetched {} times", shop.enter(&login, &token, &n), shop.fetched);
    let fake = LoginServer::new()?;
    println!("signed by somebody else: {}", shop.enter(&login, &fake.id_token(&n, |_| ())?, &n));
    Ok(())
}
