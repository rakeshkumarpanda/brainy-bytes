// 7.6 Containers and Kubernetes from zero
// Program "box" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 box.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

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

fn look() -> io::Result<()> {
    let programs: Vec<String> = names("/proc")?
        .iter()
        .filter(|name| name.parse::<u32>().is_ok())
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
    print!("{}", String::from_utf8_lossy(&done.stdout).replace(&hostname()?, "(the real name)"));
    Ok(())
}

fn main() -> io::Result<()> {
    if env::args().len() > 1 {
        return look();
    }
    start("without walls", &[])?;
    let inside = r#"mount -t sysfs none /sys; hostname tea-shop; exec "$@""#;
    let walls = ["unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net", "sh", "-c", inside, "sh"];
    start("behind walls", &walls)?;
    println!("outside, afterwards");
    println!("   the name of the machine is unchanged: {}", hostname()? != "tea-shop");
    Ok(())
}
