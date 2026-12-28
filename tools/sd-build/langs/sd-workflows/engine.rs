//@note Each worker is this same program, started again as a new process with std::process::Command. The enum Stop lists the reasons why a run ends early, and the operator ? hands such a reason up through trip.
// A small engine for durable execution on Postgres. Workers die, the trip goes on.
use postgres::{Client, NoTls};
use serde::{Serialize, de::DeserializeOwned};
use std::process::{self, Command};
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use std::{env, error::Error, fmt::Display, thread};

enum Stop {
    Asleep,
    OtherStory(String),
    Broken(Box<dyn Error>),
}

/// Lets the operator ? turn every ordinary error into Stop::Broken.
impl<E: Error + 'static> From<E> for Stop {
    fn from(error: E) -> Self {
        Stop::Broken(error.into())
    }
}

/// Every result goes into the journal. A new run reads what is there and does only what is missing.
struct Flow {
    db: Client,
    name: &'static str,
    nr: i32,
}

impl Flow {
    //@ The heart of the engine.
    fn step<T: Serialize + DeserializeOwned + Display>(
        &mut self,
        what: &str,
        work: impl FnOnce(&mut Client, &str) -> Result<T, postgres::Error>,
    ) -> Result<T, Stop> {
        self.nr += 1;
        let sql = "SELECT what, result::text FROM journal WHERE flow = $1 AND nr = $2";
        if let Some(row) = self.db.query_opt(sql, &[&self.name, &self.nr])? {
            let before: &str = row.get(0);
            //@ The journal and the program must tell the same story.
            if before != what {
                let text = format!("step {} was '{before}' in the journal, the code says '{what}'", self.nr);
                return Err(Stop::OtherStory(text));
            }
            let result: T = serde_json::from_str(row.get(1))?;
            println!("  {what:12} from the journal: {result}");
            return Ok(result);
        }
        //@ The key is made from the flow and the number of the step, so it is the same in every run.
        let result = work(&mut self.db, &format!("{}/{}", self.name, self.nr))?; // the key for the other company
        if env::var("CRASH_AT").is_ok_and(|step| step == what) {
            println!("  {what:12} done, and the worker dies");
            //@ The worst moment: booked, and not noted.
            process::exit(1);
        }
        let text = serde_json::to_string(&result)?;
        self.db.execute("INSERT INTO journal VALUES ($1, $2, $3, $4::text::jsonb)", &[&self.name, &self.nr, &what, &text])?;
        println!("  {what:12} done now: {result}");
        Ok(result)
    }

    fn sleep(&mut self, seconds: f64) -> Result<(), Stop> {
        let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs_f64();
        let wake: i64 = self.step("timer", |_, _| Ok((now + seconds).round() as i64))?;
        //@ No process waits. The trip exists only as rows until the timer rings.
        if now < wake as f64 { Err(Stop::Asleep) } else { Ok(()) }
    }
}

/// Another company. It knows idempotency keys, as every good one does.
fn company(what: &str, rupees: i32) -> impl FnOnce(&mut Client, &str) -> Result<i32, postgres::Error> {
    move |db, key| {
        //@ The other company recognises the key.
        db.execute("INSERT INTO booking VALUES ($1, $2, $3) ON CONFLICT DO NOTHING", &[&key, &what, &rupees])?;
        Ok(db.query_one("SELECT rupees FROM booking WHERE key = $1", &[&key])?.get(0))
    }
}

fn trip(flow: &mut Flow, new_code: bool) -> Result<&'static str, Stop> {
    //@ A random number must be the same in the replay, so it goes through the journal.
    let code: i32 = flow.step("code", |_, _| Ok(rand::random_range(1000..10_000)))?; // chance only inside a step
    if new_code {
        flow.step("insurance", company("insurance", 300))?;
    }
    let mut price = flow.step("flight", company("flight", 5200))?;
    price += flow.step("hotel", company("hotel", 3100))?;
    //@ Two seconds here. For the engine there is no difference.
    flow.sleep(2.0)?; // in real life: three days before the trip
    flow.step("reminder", |_, _| Ok(format!("trip {code}, {price} rupees")))?;
    Ok("finished")
}

fn worker(title: &str, how: &str, crash_at: Option<&str>) -> Result<(), Box<dyn Error>> {
    println!("{title}");
    //@ Each worker is a new process with an empty memory.
    Command::new(env::current_exe()?).arg(how).envs(crash_at.map(|step| ("CRASH_AT", step))).status()?;
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut db = Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)?;
    if let Some(how) = env::args().nth(1) {
        match trip(&mut Flow { db, name: "trip-7", nr: 0 }, how == "new") {
            Ok(result) => println!("  result: {result}"),
            Err(Stop::Asleep) => println!("  nothing to do until the timer rings, the worker ends"),
            Err(Stop::OtherStory(text)) => println!("  stopped: {text}"),
            Err(Stop::Broken(error)) => return Err(error),
        }
        return Ok(());
    }

    db.batch_execute(
        "CREATE TABLE journal (flow text, nr int, what text, result jsonb, PRIMARY KEY (flow, nr));
         CREATE TABLE booking (key text PRIMARY KEY, what text, rupees int)",
    )?;
    worker("worker 1", "old", Some("hotel"))?;
    worker("worker 2", "old", None)?;
    thread::sleep(Duration::from_secs(3));
    worker("worker 3, with changed code", "new", None)?;
    worker("worker 4", "old", None)?;
    let rows = db.query("SELECT what, rupees FROM booking ORDER BY key", &[])?;
    let bookings: Vec<(String, i32)> = rows.iter().map(|row| (row.get(0), row.get(1))).collect();
    println!("bookings: {bookings:?}");
    Ok(())
}
