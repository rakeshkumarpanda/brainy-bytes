//@note The hash comes from the crate sha2 and the signature from the crate ed25519-dalek. The crate serde_json writes and reads the note.
// The live system accepts an image only with a signed note that names exactly this image, this source and our build server.
use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

fn finger(data: &str) -> String {
    hex::encode(Sha256::digest(data))
}

type Libraries<'a> = [(&'a str, &'a str)];

struct Delivery {
    image: String,
    note: String,
    signature: Signature,
}

/// The lock is the list of names and fingerprints.
fn build(source: &str, libraries: &Libraries, lock: &[(&str, String)], key: &SigningKey) -> Result<Delivery, String> {
    let mut image = source.to_string();
    //@ Before anything is built, the ingredients are compared.
    for (name, content) in libraries {
        if !lock.contains(&(name, finger(content))) {
            return Err(format!("library {name} has another fingerprint than the list"));
        }
        image = image + "\n" + content;
    }
    //@ What was built, from which source, by whom.
    let note = json!({"image": finger(&image), "repository": "tea-shop", "branch": "main", "builder": "build-server"});
    let note = note.to_string();
    Ok(Delivery { signature: key.sign(note.as_bytes()), image, note })
}

fn admit(d: &Delivery, trusted: &VerifyingKey) -> &'static str {
    //@ First: is the note itself genuine.
    if trusted.verify_strict(d.note.as_bytes(), &d.signature).is_err() {
        return "refused: the note was not signed by our build server";
    }
    let Ok(says) = serde_json::from_str::<Value>(&d.note) else {
        return "refused: the note cannot be read";
    };
    //@ Then: does it belong to exactly this image.
    if says["image"] != finger(&d.image) {
        return "refused: the note belongs to another image";
    }
    //@ Last: do we want programs from this source.
    if says["repository"] != "tea-shop" || says["branch"] != "main" {
        return "refused: built from another source";
    }
    "started"
}

fn main() -> Result<(), String> {
    //@ The lock file: the content that we have once looked at.
    let lock = [("tea-lib 2.1", finger("def brew(): return 'tea'"))]; // written when we last read this library
    //@ In real life this key lives in a key service, and nobody can read it, not even the build.
    let build_key = SigningKey::from_bytes(&rand::random()); // only the build server has it
    let trusted = build_key.verifying_key(); // the live system knows this half

    let library = [("tea-lib 2.1", "def brew(): return 'tea'")];
    let Delivery { image, note, signature } = build("print(brew())", &library, &lock, &build_key)?;
    let changed = format!("{image}\nprint('hello')");
    //@ The changed note no longer fits the signature.
    let edited = note.replace(&finger(&image), &finger(&changed));
    println!("our image:               {}", admit(&Delivery { image, note: note.clone(), signature }, &trusted));
    println!("changed in the registry: {}", admit(&Delivery { image: changed.clone(), note, signature }, &trusted));
    let laptop = SigningKey::from_bytes(&rand::random());
    println!("built on a laptop:       {}", admit(&build("print(brew())", &library, &lock, &laptop)?, &trusted));
    println!("note edited by hand:     {}", admit(&Delivery { image: changed, note: edited, signature }, &trusted));
    let replaced = [("tea-lib 2.1", "def brew(): return 'tea with a surprise'")];
    if let Err(problem) = build("print(brew())", &replaced, &lock, &build_key) {
        println!("library replaced:        build stopped, {problem}");
    }
    Ok(())
}
