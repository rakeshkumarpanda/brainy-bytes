//@note The encryption comes from the crate aes-gcm. The function random of the crate rand gives secure random bytes.
// Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
use aes_gcm::aead::{Aead, Error, Payload};
use aes_gcm::{Aes256Gcm, KeyInit};
use std::collections::HashMap;

type Key = [u8; 32];

fn lock(key: &Key, text: &[u8], label: &str) -> Result<Vec<u8>, Error> {
    //@ A fresh random number for each locking. With GCM, using one twice under the same key destroys the protection.
    let nonce: [u8; 12] = rand::random(); // never the same number twice for one key
    //@ The label is not secret, but it is sealed with the text.
    let sealed = Aes256Gcm::new(&(*key).into()).encrypt(&nonce.into(), Payload { msg: text, aad: label.as_bytes() })?;
    Ok([nonce.as_slice(), &sealed].concat())
}

fn unlock(key: &Key, sealed: &[u8], label: &str) -> Result<Vec<u8>, Error> {
    let (nonce, text) = sealed.split_first_chunk::<12>().ok_or(Error)?;
    Aes256Gcm::new(&(*key).into()).decrypt(&(*nonce).into(), Payload { msg: text, aad: label.as_bytes() })
}

struct Wrapped {
    version: u32,
    sealed: Vec<u8>,
}

/// Stands for a key service. The master keys are never given out.
struct Safe {
    masters: HashMap<u32, Key>,
    current: u32,
    log: Vec<(String, String)>,
}

impl Safe {
    fn new() -> Safe {
        Safe { masters: HashMap::from([(1, rand::random())]), current: 1, log: Vec::new() }
    }

    fn wrap(&self, key: &Key, label: &str) -> Result<Wrapped, Error> {
        Ok(Wrapped { version: self.current, sealed: lock(&self.masters[&self.current], key, label)? })
    }

    fn unwrap(&self, wrapped: &Wrapped, label: &str) -> Result<Key, Error> {
        let master = self.masters.get(&wrapped.version).ok_or(Error)?;
        unlock(master, &wrapped.sealed, label)?.try_into().map_err(|_| Error)
    }

    fn new_data_key(&self, label: &str) -> Result<(Key, Wrapped), Error> {
        let key = rand::random();
        //@ The caller gets the key open for use at once, and locked for storing.
        Ok((key, self.wrap(&key, label)?))
    }

    fn open(&mut self, wrapped: &Wrapped, label: &str, who: &str) -> Result<Key, Error> {
        //@ Every opening is written down with the name of the caller.
        self.log.push((who.to_string(), label.to_string()));
        self.unwrap(wrapped, label)
    }

    fn rotate(&mut self) {
        self.current += 1;
        self.masters.insert(self.current, rand::random());
    }

    fn rewrap(&self, wrapped: &Wrapped, label: &str) -> Result<Wrapped, Error> {
        //@ The small key is opened and locked again inside the safe.
        self.wrap(&self.unwrap(wrapped, label)?, label)
    }
}

struct Row {
    key: Wrapped,
    text: Vec<u8>,
}

struct Shop {
    safe: Safe,
    table: HashMap<String, Row>,
}

impl Shop {
    fn save(&mut self, name: &str, text: &str) -> Result<(), Error> {
        let (key, wrapped) = self.safe.new_data_key(name)?; // the name ties the box to its place in the table
        let row = Row { key: wrapped, text: lock(&key, text.as_bytes(), name)? };
        self.table.insert(name.to_string(), row);
        Ok(())
    }

    fn read(&mut self, name: &str, who: &str) -> Result<String, Error> {
        let row = &self.table[name];
        let key = self.safe.open(&row.key, name, who)?;
        String::from_utf8(unlock(&key, &row.text, name)?).map_err(|_| Error)
    }

    fn swap(&mut self, one: &str, other: &str) {
        if let [Some(a), Some(b)] = self.table.get_disjoint_mut([one, other]) {
            std::mem::swap(a, b);
        }
    }
}

fn main() -> Result<(), Error> {
    let mut shop = Shop { safe: Safe::new(), table: HashMap::new() };
    shop.save("asha", "12 Lake Road, Pune")?;
    shop.save("ben", "4 Hill Street, Leeds")?;
    println!("read by the app:    {}", shop.read("asha", "shop")?);
    let stolen = &shop.table["asha"].text;
    let visible = stolen.windows(4).any(|part| part == b"Lake");
    println!("seen by a thief:    {} ({} bytes)", if visible { "the address is visible" } else { "only noise" }, stolen.len());

    //@ Two valid boxes change places.
    shop.swap("asha", "ben"); // somebody with write access swaps two rows
    match shop.read("asha", "shop") {
        Ok(text) => println!("after a swap:       {text}"),
        Err(_) => println!("after a swap:       refused, the box does not belong to this row"),
    }
    shop.swap("asha", "ben");

    for i in 0..1000 {
        shop.save(&format!("customer {i}"), &"x".repeat(5000))?;
    }
    let before: Vec<Vec<u8>> = shop.table.values().map(|row| row.text.clone()).collect();
    shop.safe.rotate();
    for (name, row) in &mut shop.table {
        //@ Only the small keys pass through the safe. The data is not touched.
        row.key = shop.safe.rewrap(&row.key, name)?;
    }
    //@ If anything still needed the old master key, it would now be lost.
    shop.safe.masters.remove(&1); // the old master key is gone
    let changed = shop.table.values().zip(&before).any(|(row, old)| row.text != *old);
    println!("new master key:     {} small keys wrapped again, data changed: {changed}", shop.table.len());
    println!("still readable:     {}", shop.read("ben", "support desk")?);
    println!("who opened what:    {:?}", shop.safe.log);
    Ok(())
}
