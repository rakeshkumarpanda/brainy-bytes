// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "passkey" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add aws-lc-rs hex rand serde_json and cargo add serde --features derive in it.
// Save the file as src/main.rs and run it with cargo run.

// A passkey in small: the device signs a random challenge together with the address of the page. The server keeps no secret.
use aws_lc_rs::error::Unspecified;
use aws_lc_rs::rand::{self, SystemRandom};
use aws_lc_rs::signature::{ECDSA_P256_SHA256_ASN1, ECDSA_P256_SHA256_ASN1_SIGNING, EcdsaKeyPair, KeyPair, UnparsedPublicKey};
use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet};
use std::error::Error;

#[derive(Serialize, Deserialize)]
struct Said {
    challenge: String,
    origin: String,
}

struct Answer {
    said: Vec<u8>,
    signature: Vec<u8>,
}

/// The phone and its browser.
#[derive(Default)]
struct Device {
    keys: HashMap<String, EcdsaKeyPair>,
}

impl Device {
    fn register(&mut self, site: &str) -> Result<Vec<u8>, Unspecified> {
        let pair = EcdsaKeyPair::generate(&ECDSA_P256_SHA256_ASN1_SIGNING)?;
        let public = pair.public_key().as_ref().to_vec();
        self.keys.insert(site.into(), pair);
        Ok(public) // only the public half leaves the device
    }

    fn sign(&self, page: &str, challenge: String) -> Result<Option<Answer>, Box<dyn Error>> {
        let site = page.trim_start_matches("https://");
        let Some(pair) = self.keys.get(site) else { return Ok(None) }; // there is no key for this address
        let said = serde_json::to_vec(&Said { challenge, origin: page.into() })?;
        let signature = pair.sign(&SystemRandom::new(), &said)?.as_ref().to_vec();
        Ok(Some(Answer { said, signature }))
    }
}

const PAGE: &str = "https://shop.example";

#[derive(Default)]
struct Server {
    public: HashMap<&'static str, Vec<u8>>,
    open: HashSet<String>,
}

impl Server {
    fn challenge(&mut self) -> Result<String, Unspecified> {
        let mut random = [0; 16];
        rand::fill(&mut random)?;
        let c = hex::encode(random);
        self.open.insert(c.clone());
        Ok(c)
    }

    fn login(&mut self, name: &str, answer: Option<&Answer>) -> Result<String, String> {
        let Answer { said, signature } = answer.ok_or("no key for this page")?;
        let key = UnparsedPublicKey::new(&ECDSA_P256_SHA256_ASN1, self.public.get(name).ok_or("refused: unknown name")?);
        key.verify(said, signature).map_err(|_| "refused: signature")?;
        let said: Said = serde_json::from_slice(said).map_err(|_| "refused: no JSON")?;
        if said.origin != PAGE {
            return Err(format!("refused: signed for {}", said.origin));
        }
        if !self.open.remove(&said.challenge) {
            return Err("refused: challenge unknown or used".into());
        }
        Ok(format!("welcome {name}"))
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let (mut shop, mut phone, mut other) = (Server::default(), Device::default(), Device::default());
    shop.public.insert("asha", phone.register("shop.example")?);
    other.register("shop.example")?;
    let show = |what: &str, shop: &mut Server, answer: Option<&Answer>| {
        let (Ok(text) | Err(text)) = shop.login("asha", answer);
        println!("{what:27} {text}");
    };

    let answer = phone.sign("https://shop.example", shop.challenge()?)?;
    show("her phone:", &mut shop, answer.as_ref());
    show("the same answer once more:", &mut shop, answer.as_ref());
    let answer = other.sign("https://shop.example", shop.challenge()?)?;
    show("another phone:", &mut shop, answer.as_ref());
    let answer = phone.sign("https://sh0p.example", shop.challenge()?)?;
    show("on a page that looks alike:", &mut shop, answer.as_ref());
    Ok(())
}
