//@note The standard library of Rust cannot mount a file system, so the program starts the commands mount and umount of Linux.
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
    //@ Two layers that nobody can write to, and one empty top layer for each container.
    let options = format!("lowerdir={at}/app:{at}/base,upperdir={at}/{name}/top,workdir={at}/{name}/work");
    //@ Linux shows all of them as one folder.
    run(Command::new("mount").args(["-t", "overlay", "overlay", "-o", &options]).arg(home.join(name).join("view")))
}

fn look(home: &Path) -> io::Result<()> {
    //@ The lower layer, like the image of Python.
    put(&home.join("base"), "python", "version 3")?;
    put(&home.join("base"), "readme", "from the base")?;
    put(&home.join("app"), "shop.py", "print('tea')")?;
    //@ The upper layer has a file of the same name. It covers the lower one.
    put(&home.join("app"), "readme", "from the app")?; // hides the file of the same name below

    container(home, "one")?;
    container(home, "two")?;
    println!("container one sees: {:?}", show(home.join("one/view"))?);
    //@ Container one changes a file from the image.
    fs::write(home.join("one/view/shop.py"), "print('coffee')")?;
    //@ And it deletes a file that lies in the lowest layer.
    fs::remove_file(home.join("one/view/python"))?;
    println!("after a change and a delete in container one");
    println!("  one sees:        {:?}", show(home.join("one/view"))?);
    println!("  two still sees:  {:?}", show(home.join("two/view"))?);
    println!("  the image has:   {:?} {:?}", show(home.join("app"))?, show(home.join("base"))?);
    //@ We look at what is really in the top layer of container one.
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
