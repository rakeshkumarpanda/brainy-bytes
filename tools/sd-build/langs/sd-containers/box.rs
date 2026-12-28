//@note The program inside is this same program, started again with the word look. The walls come from the command unshare, as in Python. The standard library of Rust has no call for the name of the machine, so we read it from /proc. Linux keeps only the first 15 letters of the name of a program.
// A container without Docker: one ordinary program, started behind walls that Linux itself offers.
use std::process::{self, Command};
use std::{env, fs, io};

fn hostname() -> io::Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/hostname")?.trim().to_string())
}

fn names(folder: &str) -> io::Result<Vec<String>> {
    let mut names = fs::read_dir(folder)?
        .map(|entry| Ok(entry?.file_name().display().to_string()))
        .collect::<io::Result<Vec<_>>>()?;
    names.sort();
    Ok(names)
}

//@ The program inside. It only asks and prints.
fn look() -> io::Result<()> {
    let programs: Vec<String> = names("/proc")?
        .iter()
        .filter(|name| name.parse::<u32>().is_ok())
        //@ In Linux every process has a folder in /proc, so this lists all that can be seen.
        .filter_map(|p| fs::read_to_string(format!("/proc/{p}/comm")).ok()) // a program may have ended in the meantime
        .map(|name| name.trim().to_string())
        .collect();
    let seen = if programs.len() > 9 { programs.len().to_string() } else { format!("{programs:?}") };
    println!("   my name for this machine: {}", hostname()?);
    println!("   my process number: {}  programs I can see: {seen}", process::id());
    println!("   network cards: {:?}", names("/sys/class/net")?);
    Ok(())
}

fn start(title: &str, walls: &[&str]) -> io::Result<()> {
    println!("{title}");
    let me = env::current_exe()?;
    let done = match walls {
        [] => Command::new(&me).arg("look").output()?,
        [first, rest @ ..] => Command::new(first).args(rest).arg(&me).arg("look").output()?,
    };
    //@ We hide the real name of the build machine in the output.
    print!("{}", String::from_utf8_lossy(&done.stdout).replace(&hostname()?, "(the real name)"));
    Ok(())
}

fn main() -> io::Result<()> {
    if env::args().len() > 1 {
        return look();
    }
    start("without walls", &[])?;
    //@ Inside we show the new network, give the box a name and then become the real program.
    let inside = r#"mount -t sysfs none /sys; hostname tea-shop; exec "$@""#;
    //@ New namespaces for the name, the process numbers, the files and the network.
    let walls = ["unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net", "sh", "-c", inside, "sh"];
    start("behind walls", &walls)?;
    println!("outside, afterwards");
    //@ Outside, nothing has been renamed.
    println!("   the name of the machine is unchanged: {}", hostname()? != "tea-shop");
    Ok(())
}
