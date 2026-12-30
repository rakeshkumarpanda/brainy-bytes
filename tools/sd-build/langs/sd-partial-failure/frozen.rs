//@note The program starts itself once more as a child process and reads what the child prints. The standard library cannot send signals, so the command kill does it. An Instant cannot be handed to another process, so both use the time of day.
// A program checks that it may work, is frozen by the operating system, and then works on without noticing.
use std::io::{BufRead, BufReader};
use std::process::{Child, Command, Stdio};
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use std::{env, error::Error, hint, thread};

type Outcome<T> = Result<T, Box<dyn Error>>;

/// The time of day in seconds.
fn clock() -> Outcome<f64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs_f64())
}

/// May work until a moment on the shared clock. Checks first, then writes.
fn worker(until: f64, careful: bool) -> Outcome<()> {
    //@ The check. This clock counts on during a freeze.
    if clock()? < until {
        println!("checked");
        let a = clock()?;
        //@ Stands for preparing the data. It keeps the processor busy for 0.3 seconds.
        while clock()? - a < 0.3 {
            hint::spin_loop(); // prepares the write. The freeze happens in here
        }
        let late = clock()? - until;
        //@ The second look, for the careful version only.
        if careful && late >= 0.0 {
            println!("checked once more, {late:.1} s too late, and did not write");
        } else if late > 0.0 {
            println!("wrote {late:.1} s after its right had ended");
        } else {
            println!("wrote in time");
        }
    }
    Ok(())
}

fn signal(name: &str, child: &Child) -> Outcome<()> {
    Command::new("kill").arg(name).arg(child.id().to_string()).status()?;
    Ok(())
}

fn trial(freeze: u64, careful: bool) -> Outcome<String> {
    let until = clock()? + 1.0; // the right lasts one second
    let mut child = Command::new(env::current_exe()?)
        .args([until.to_string(), careful.to_string()])
        .stdout(Stdio::piped())
        .spawn()?;
    let mut lines = BufReader::new(child.stdout.take().ok_or("no output")?).lines();
    lines.next().ok_or("the child said nothing")??; // it has checked
    if freeze > 0 {
        //@ From here on, not a single instruction of the child is carried out.
        signal("-STOP", &child)?; // as a full garbage collection or a paused VM would do
        thread::sleep(Duration::from_secs(freeze));
        //@ It goes on in the middle of the line where it stood.
        signal("-CONT", &child)?;
    }
    let said = lines.next().ok_or("the child said nothing")??;
    child.wait()?;
    Ok(said)
}

fn main() -> Outcome<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    if let [until, careful] = args.as_slice() {
        return worker(until.parse()?, careful.parse()?);
    }
    println!("not frozen:              {}", trial(0, false)?);
    println!("frozen for 2 s:          {}", trial(2, false)?);
    println!("frozen, checks again:    {}", trial(2, true)?);
    Ok(())
}
