//@note Kafka runs in a Java machine of its own, and the program only starts its scripts. The other programs of this chapter that need several brokers carry the same type with them, so that each file runs on its own. The servers are stopped in drop, which Rust calls at the end, also after an error.
// Starts and stops a small family of Kafka servers on this machine.
use std::collections::HashMap;
use std::fs::{self, File};
use std::process::{self, Child, Command};
use std::time::Duration;
use std::{env, error::Error, thread};

type Res<T> = Result<T, Box<dyn Error>>;

struct Family {
    dir: String,
    address: String,
    running: HashMap<i32, Child>,
}

impl Family {
    //@ A server can be a broker, a controller or both.
    /// roles: [(1, "controller"), (2, "broker"), (3, "broker,controller")]
    fn new(roles: &[(i32, &str)]) -> Res<Family> {
        let ports = env::var("SD_KAFKA_PORTS").unwrap_or("9192 9193 9194 9195 9196 9197".to_string());
        let ports: Vec<&str> = ports.split(' ').collect();
        let cports = if roles.len() < 4 { &ports[3..] } else { &ports[..] };
        let join = |parts: Vec<String>| parts.join(",");
        let having = |word| roles.iter().enumerate().filter(move |(_, (_, role))| role.contains(word));
        let address = join(having("broker").map(|(i, _)| format!("127.0.0.1:{}", ports[i])).collect());
        //@ The servers that decide together who leads.
        let voters = join(having("controller").map(|(i, (n, _))| format!("{n}@127.0.0.1:{}", cports[i])).collect());
        let dir = env::temp_dir().join(format!("kafka-family-{}", process::id())).to_string_lossy().to_string();
        fs::create_dir(&dir)?;
        let mut family = Family { dir: dir.clone(), address, running: HashMap::new() };
        for (i, (n, role)) in roles.iter().enumerate() {
            let mut listeners = vec![];
            if role.contains("broker") {
                listeners.push(format!("PLAINTEXT://127.0.0.1:{}", ports[i]));
            }
            if role.contains("controller") {
                listeners.push(format!("CONTROLLER://127.0.0.1:{}", cports[i]));
            }
            let listeners = join(listeners);
            //@ The last setting means that we want crashes, no polite goodbyes.
            let settings = format!(
                "process.roles={role}\nnode.id={n}\ncontroller.quorum.voters={voters}\n\
                 listeners={listeners}\ncontroller.listener.names=CONTROLLER\n\
                 log.dirs={dir}/data-{n}\ncontrolled.shutdown.enable=false\n"
            );
            fs::write(family.conf(*n), settings)?;
            //@ Each server gets an empty data folder with the same cluster id.
            family.tool("kafka-storage.sh", &["format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", &family.conf(*n)])?;
        }
        for (n, _) in roles {
            family.start(*n)?;
        }
        for (n, _) in roles {
            family.ready(*n)?;
        }
        Ok(family)
    }

    fn conf(&self, n: i32) -> String {
        format!("{}/server-{n}.properties", self.dir)
    }

    fn script(name: &str, logs: &str) -> Res<Command> {
        let home = env::var("SD_KAFKA_HOME").or(env::var("HOME").map(|h| h + "/kafka"))?;
        let mut command = Command::new(format!("{home}/bin/{name}"));
        command.env("KAFKA_HEAP_OPTS", "-Xmx384m -Xms128m").env("LOG_DIR", logs);
        Ok(command)
    }

    fn tool(&self, name: &str, args: &[&str]) -> Res<String> {
        let out = Family::script(name, &self.dir)?.args(args).output()?;
        let text = String::from_utf8_lossy(&out.stdout).to_string();
        if out.status.success() { Ok(text) } else { Err(text.into()) }
    }

    fn start(&mut self, n: i32) -> Res<()> {
        let out = File::create(format!("{}/out-{n}.log", self.dir))?;
        let mut command = Family::script("kafka-server-start.sh", &format!("{}/logs-{n}", self.dir))?;
        let child = command.arg(self.conf(n)).stdout(out.try_clone()?).stderr(out).spawn()?;
        self.running.insert(n, child);
        Ok(())
    }

    fn ready(&self, n: i32) -> Res<()> {
        while !fs::read_to_string(format!("{}/out-{n}.log", self.dir))?.contains("Kafka Server started") {
            thread::sleep(Duration::from_millis(200));
        }
        Ok(())
    }

    fn kill(&mut self, n: i32) -> Res<()> {
        if let Some(mut server) = self.running.remove(&n) {
            //@ The process is ended from outside and cannot tidy up.
            server.kill()?; // like pulling the plug
            server.wait()?;
        }
        Ok(())
    }
}

impl Drop for Family {
    fn drop(&mut self) {
        for n in self.running.keys().copied().collect::<Vec<_>>() {
            let _ = self.kill(n);
        }
        let _ = fs::remove_dir_all(&self.dir);
    }
}

fn main() -> Res<()> {
    let family = Family::new(&[(1, "broker,controller")])?;
    println!("a Kafka server is ready at {}", family.address);
    drop(family);
    println!("stopped, and its files are gone");
    Ok(())
}
