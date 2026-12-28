//@note The strange programs are functions of this file, and each one runs in a new process that is this program started again with a name. A real judge would first compile the text that a stranger has sent. The standard library cannot set limits for a new process, so a tiny shell sets them with ulimit and then turns itself into the strange program with exec. The crate nix would do it without a shell.
// A tiny judge: run small programs of strangers with limits and compare their output. Linux or macOS, for learning only.
use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::os::unix::process::ExitStatusExt;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};
use std::{env, thread};

//@ One second of work, three seconds on the clock.
const CPU: u32 = 1; // seconds of work
const WALL: Duration = Duration::from_secs(3); // time on the clock
const MEMORY: u32 = 512 * 1024; // kilobytes
const OUTPUT: usize = 100 * 1024; // bytes

fn number() -> usize {
    let mut line = String::new();
    io::stdin().read_line(&mut line).expect("an input");
    line.trim().parse().expect("a number")
}

fn right() {
    let n = number();
    println!("{}", n * (n + 1) / 2);
}

fn wrong() {
    let n = number();
    println!("{}", n * n / 2);
}

fn never_ends() {
    loop {
        std::hint::spin_loop();
    }
}

fn sleeps() {
    thread::sleep(Duration::from_secs(60));
}

fn too_hungry() {
    let x = vec![1_u8; 2 << 30];
    println!("{}", x.len());
}

fn crashes() {
    let list: Vec<i32> = Vec::new();
    println!("{}", list[number()]);
}

fn talks_too_much() {
    loop {
        println!("{}", "la".repeat(1000));
    }
}

const SENT: [(&str, fn()); 7] = [
    ("right", right),
    ("wrong", wrong),
    ("never ends", never_ends),
    ("sleeps", sleeps),
    ("too hungry", too_hungry),
    ("crashes", crashes),
    ("talks too much", talks_too_much),
];
const TESTS: [(&str, &str); 2] = [("10", "55"), ("1", "1")];

fn judge(name: &str) -> io::Result<String> {
    //@ Set in the new process, so the limits hold for the stranger and not for us. A file may have 200 blocks of 512 bytes.
    let limits = format!("ulimit -t {CPU}; ulimit -v {MEMORY}; ulimit -f {}; exec \"$0\" \"$1\"", OUTPUT / 512);
    let room = env::temp_dir().join(format!("judge-{}", std::process::id()));
    fs::create_dir_all(&room)?;
    for (given, wanted) in TESTS {
        let mut child = Command::new("sh")
            .args(["-c", &limits])
            .arg(env::current_exe()?)
            .arg(name)
            .current_dir(&room)
            .env_clear()
            .stdin(Stdio::piped())
            .stdout(File::create(room.join("out"))?)
            .stderr(Stdio::piped())
            .spawn()?;
        if let Some(mut input) = child.stdin.take() {
            input.write_all(given.as_bytes())?;
        }
        let start = Instant::now();
        let status = loop {
            if let Some(status) = child.try_wait()? {
                break status;
            }
            //@ The clock on the wall is watched from outside.
            if start.elapsed() > WALL {
                child.kill()?;
                child.wait()?;
                return Ok("time on the clock is over".into());
            }
            thread::sleep(Duration::from_millis(10));
        };
        let mut errors = String::new();
        if let Some(mut pipe) = child.stderr.take() {
            pipe.read_to_string(&mut errors)?;
        }
        let said = fs::read_to_string(room.join("out"))?;
        if said.len() >= OUTPUT {
            // before the next one, because an endless talker also works too long
            return Ok("too much output".into());
        }
        //@ The system ended the process because the work took too long.
        if matches!(status.signal(), Some(9 | 24)) {
            return Ok("time of the processor is over".into());
        }
        if errors.contains("memory allocation") {
            return Ok("memory is over".into());
        }
        if !status.success() {
            return Ok("stopped with an error".into());
        }
        //@ Compare only after all limits are checked.
        if said.trim() != wanted {
            return Ok(format!("wrong answer for {given}"));
        }
    }
    fs::remove_dir_all(room)?;
    Ok("accepted".into())
}

fn main() -> io::Result<()> {
    if let Some(name) = env::args().nth(1) {
        // we are the strange program
        if let Some((_, program)) = SENT.iter().find(|(known, _)| *known == name) {
            program();
        }
        return Ok(());
    }
    let start = Instant::now();
    for (name, _) in SENT {
        println!("{name:15} {}", judge(name)?);
    }
    println!("the judge itself is still alive: {}", start.elapsed().as_secs() < 30);
    Ok(())
}
