// 7.6 Containers and Kubernetes from zero
// Program "layers" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 layers.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// An image is a pile of thin layers. We build such a pile with the overlay file system of Linux.
use std::collections::BTreeMap;
use std::os::unix::fs::FileTypeExt;
use std::path::{Path, PathBuf};
use std::process::{self, Command};
use std::{env, fs, io};

fn put(folder: &Path, name: &str, text: &str) -> io::Result<()> {
    fs::create_dir_all(folder)?;
    fs::write(folder.join(name), text)
}

fn show(folder: PathBuf) -> io::Result<BTreeMap<String, String>> {
    let mut texts = BTreeMap::new();
    for entry in fs::read_dir(folder)? {
        let entry = entry?;
        texts.insert(entry.file_name().display().to_string(), fs::read_to_string(entry.path())?);
    }
    Ok(texts)
}

fn run(command: &mut Command) -> io::Result<()> {
    let status = command.status()?;
    if status.success() { Ok(()) } else { Err(io::Error::other(status.to_string())) }
}

fn container(home: &Path, name: &str) -> io::Result<()> {
    for part in ["top", "work", "view"] {
        fs::create_dir_all(home.join(name).join(part))?;
    }
    let at = home.display();
    let options = format!("lowerdir={at}/app:{at}/base,upperdir={at}/{name}/top,workdir={at}/{name}/work");
    run(Command::new("mount").args(["-t", "overlay", "overlay", "-o", &options]).arg(home.join(name).join("view")))
}

fn look(home: &Path) -> io::Result<()> {
    put(&home.join("base"), "python", "version 3")?;
    put(&home.join("base"), "readme", "from the base")?;
    put(&home.join("app"), "shop.py", "print('tea')")?;
    put(&home.join("app"), "readme", "from the app")?; // hides the file of the same name below

    container(home, "one")?;
    container(home, "two")?;
    println!("container one sees: {:?}", show(home.join("one/view"))?);
    fs::write(home.join("one/view/shop.py"), "print('coffee')")?;
    fs::remove_file(home.join("one/view/python"))?;
    println!("after a change and a delete in container one");
    println!("  one sees:        {:?}", show(home.join("one/view"))?);
    println!("  two still sees:  {:?}", show(home.join("two/view"))?);
    println!("  the image has:   {:?} {:?}", show(home.join("app"))?, show(home.join("base"))?);
    let mut top = fs::read_dir(home.join("one/top"))?.collect::<io::Result<Vec<_>>>()?;
    top.sort_by_key(|entry| entry.file_name());
    for entry in top {
        let kind = if entry.file_type()?.is_char_device() { "a marker that says deleted" } else { "a changed copy" };
        println!("  top layer of one: {}, {kind}", entry.file_name().display());
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let home = env::temp_dir().join(format!("layers-{}", process::id()));
    let result = look(&home);
    for name in ["one", "two"] {
        Command::new("umount").arg(home.join(name).join("view")).output()?;
    }
    fs::remove_dir_all(&home)?;
    result
}
