//@note The worker is this same program, started again with the word worker. The visitors of a crowd are threads, and a Mutex protects the list of free processes.
// A tiny function platform: it starts a process when no free one is there, keeps it warm, and uses it again.
use std::io::{self, BufRead, BufReader, ErrorKind, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::{Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};
use std::{env, thread};

/// One environment. This part runs in a process of its own.
fn worker() -> io::Result<()> {
    //@ The work at the top of a function file. It runs once for each environment.
    thread::sleep(Duration::from_millis(400)); // load libraries, open connections: the start that somebody must wait for
    println!("ready");
    //@ After that the environment serves one request after another.
    for request in io::stdin().lines() {
        request?;
        thread::sleep(Duration::from_millis(100));
        println!("done");
    }
    Ok(())
}

struct Environment {
    process: Child,
    requests: ChildStdin,
    answers: BufReader<ChildStdout>,
}

impl Environment {
    fn start() -> io::Result<Environment> {
        let me = env::current_exe()?;
        let mut process = Command::new(me).arg("worker").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
        let requests = process.stdin.take().ok_or(ErrorKind::BrokenPipe)?;
        let answers = BufReader::new(process.stdout.take().ok_or(ErrorKind::BrokenPipe)?);
        let mut environment = Environment { process, requests, answers };
        environment.wait_for_line()?; // wait until it says ready
        Ok(environment)
    }

    fn wait_for_line(&mut self) -> io::Result<()> {
        self.answers.read_line(&mut String::new()).map(|_| ())
    }
}

struct Platform {
    free: Mutex<Vec<Environment>>,
    started: AtomicUsize,
}

impl Platform {
    fn new(prepared: usize) -> io::Result<Platform> {
        //@ Environments that are made before anybody asks.
        let free = (0..prepared).map(|_| Environment::start()).collect::<io::Result<Vec<_>>>()?;
        Ok(Platform { free: Mutex::new(free), started: AtomicUsize::new(prepared) })
    }

    fn free(&self) -> MutexGuard<'_, Vec<Environment>> {
        self.free.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Answers one request and says whether it met a cold start.
    fn call(&self) -> io::Result<bool> {
        //@ Is there a free one that is warm.
        let warm = self.free().pop(); // one request in one process at a time
        let cold = warm.is_none();
        let mut environment = match warm {
            Some(environment) => environment,
            None => {
                self.started.fetch_add(1, Relaxed);
                //@ This request pays for the start.
                Environment::start()?
            }
        };
        writeln!(environment.requests, "go")?;
        environment.wait_for_line()?;
        //@ The process is kept for the next request.
        self.free().push(environment);
        Ok(cold)
    }

    fn close(self) -> io::Result<()> {
        for Environment { mut process, requests, .. } in self.free.into_inner().unwrap_or_else(PoisonError::into_inner) {
            drop(requests); // no more requests will come, so the worker ends
            process.wait()?;
        }
        Ok(())
    }
}

fn crowd(platform: &Platform, n: usize) -> io::Result<(usize, Duration)> {
    let visitor = || {
        let start = Instant::now();
        platform.call().map(|cold| (cold, start.elapsed()))
    };
    let results = thread::scope(|scope| {
        let visitors: Vec<_> = (0..n).map(|_| scope.spawn(visitor)).collect();
        visitors
            .into_iter()
            .map(|v| v.join().unwrap_or_else(|_| Err(io::Error::other("a visitor panicked"))))
            .collect::<io::Result<Vec<_>>>()
    })?;
    let cold = results.iter().filter(|(cold, _)| *cold).count();
    Ok((cold, results.iter().map(|(_, took)| *took).max().unwrap_or_default()))
}

fn main() -> io::Result<()> {
    if env::args().len() > 1 {
        return worker();
    }
    //@ The same five situations, without and with preparation.
    let crowds =
        [("a first visitor", 1), ("the next one", 1), ("a crowd of 4", 4), ("the same crowd again", 4), ("a crowd of 6", 6)];
    for prepared in [0, 4] {
        let platform = Platform::new(prepared)?;
        println!("{prepared} processes were started beforehand");
        for (name, n) in crowds {
            let (cold, slowest) = crowd(&platform, n)?;
            let answer = if slowest > Duration::from_millis(400) { "above" } else { "below" };
            println!("   {name:21} cold starts: {cold}, slowest answer {answer} 0.4 s");
        }
        println!("   processes started in all: {}", platform.started.load(Relaxed));
        platform.close()?;
    }
    Ok(())
}
