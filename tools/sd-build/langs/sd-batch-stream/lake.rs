//@note The function fs::hard_link gives a second name to a file and fails with ErrorKind::AlreadyExists if the name is taken. The two writers are threads, and a Barrier lets both of them look before anybody commits.
// A table made of files. A commit swaps one small pointer, and readers never see half of a change.
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use std::io::ErrorKind;
use std::path::PathBuf;
use std::sync::Barrier;
use std::{env, error::Error, fs, process, thread};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;

#[derive(Serialize, Deserialize)]
struct DataFile {
    file: String,
    rows: usize,
    min: i32,
    max: i32,
}

/// A table in one folder.
struct Lake {
    home: PathBuf,
}

impl Lake {
    fn write(&self, name: &str, data: &impl Serialize) -> Res<PathBuf> {
        let path = self.home.join(name);
        fs::write(&path, serde_json::to_string(data)?)?;
        Ok(path)
    }

    fn load<T: DeserializeOwned>(&self, name: &str) -> Res<T> {
        Ok(serde_json::from_str(&fs::read_to_string(self.home.join(name))?)?)
    }

    /// The highest version that exists. Real tables ask a catalog for this.
    fn newest(&self) -> u32 {
        (1..).take_while(|n| self.home.join(format!("v{n}.json")).exists()).last().unwrap_or(0)
    }

    fn files(&self, version: u32) -> Res<Vec<DataFile>> {
        if version == 0 { Ok(vec![]) } else { self.load(&format!("v{version}.json")) }
    }

    /// Make version based_on + 1. The answer is false if somebody else has made it.
    fn commit(&self, based_on: u32, files: &[DataFile]) -> Res<bool> {
        let draft = self.write(&format!("draft-{:x}", rand::random::<u128>()), &files)?;
        //@ One step that either works or fails. Two writers cannot both make version 4.
        match fs::hard_link(draft, self.home.join(format!("v{}.json", based_on + 1))) {
            Ok(()) => Ok(true),
            //@ Somebody else was quicker.
            Err(error) if error.kind() == ErrorKind::AlreadyExists => Ok(false), // the name is taken
            Err(error) => Err(error.into()),
        }
    }

    /// Add rows. Another writer may be quicker, then look again and try again.
    fn add(&self, name: &str, rows: &[i32], gate: Option<&Barrier>) -> Res<u32> {
        self.write(name, &rows)?;
        let (min, max) = (rows.iter().min().ok_or("no rows")?, rows.iter().max().ok_or("no rows")?);
        let mut tries = 0;
        loop {
            tries += 1;
            let version = self.newest();
            let mut files = self.files(version)?;
            if let Some(gate) = gate.filter(|_| tries == 1) {
                gate.wait(); // both have seen the same version
            }
            //@ For each data file the list keeps the smallest and the largest value.
            files.push(DataFile { file: name.into(), rows: rows.len(), min: *min, max: *max });
            //@ After a conflict only the small list must be written again, not the data.
            if self.commit(version, &files)? {
                return Ok(tries);
            }
        }
    }

    fn read(&self, version: u32, at_least: i32) -> Res<(Vec<i32>, String)> {
        let files = self.files(version)?;
        //@ Files that cannot contain a match are not even opened.
        let chosen: Vec<_> = files.iter().filter(|f| f.max >= at_least).collect();
        let mut rows = vec![];
        for f in &chosen {
            rows.extend(self.load::<Vec<i32>>(&f.file)?);
        }
        rows.retain(|&row| row >= at_least);
        rows.sort();
        Ok((rows, format!("{} of {} files opened", chosen.len(), files.len())))
    }

    fn describe(&self, version: u32, at_least: i32) -> Res<String> {
        let (rows, said) = self.read(version, at_least)?;
        Ok(format!("{rows:?} {said}"))
    }
}

fn main() -> Res<()> {
    let lake = Lake { home: env::temp_dir().join(format!("lake-{}", process::id())) };
    fs::create_dir(&lake.home)?;
    lake.add("a.data", &[3, 8, 12], None)?;
    lake.add("b.data", &[20, 25, 31], None)?;
    //@ The file is there, and no list names it.
    lake.write("c.data", &[99, 98])?; // a writer that died before its commit
    println!("version {} {}", lake.newest(), lake.describe(lake.newest(), 0)?);

    //@ Both writers read version 2 before either commits.
    let gate = Barrier::new(2);
    let (one, two) = thread::scope(|s| {
        let other = s.spawn(|| lake.add("40.data", &[40], Some(&gate)));
        (lake.add("50.data", &[50], Some(&gate)), other.join().expect("the writer ended in a panic"))
    });
    let mut tries = [one?, two?];
    tries.sort();
    println!("two writers at once, tries: {tries:?}  version {}", lake.newest());
    println!("now:        {}", lake.describe(lake.newest(), 0)?);
    //@ Old lists still exist, so the past can be read.
    println!("version 2:  {}", lake.describe(2, 0)?);
    println!("above 30:   {}", lake.describe(lake.newest(), 30)?);
    let version = lake.newest();
    lake.write("big.data", &lake.read(version, 0)?.0)?;
    //@ Compaction is only another commit.
    lake.commit(version, &[DataFile { file: "big.data".into(), rows: 8, min: 3, max: 50 }])?; // many small files become one
    println!("compacted:  {}  version {}", lake.describe(lake.newest(), 0)?, lake.newest());
    fs::remove_dir_all(&lake.home)?;
    Ok(())
}
