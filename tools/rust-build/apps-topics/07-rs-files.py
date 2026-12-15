# Real world Rust 4.7: files, folders and processes. Follows the std docs for std::path (Path, PathBuf, components,
# extension, join, set_extension), std::fs (read_to_string, write, OpenOptions, read_dir, create_dir_all, metadata,
# rename, copy, remove_dir_all, exists since Rust 1.81, File::lock, try_lock and unlock since Rust 1.89), std::io
# (BufReader, BufWriter with its 8 KiB default buffer, ErrorKind) and std::process (Command, output, status, spawn,
# Stdio::piped, env, ExitStatus::code). Outputs below are real runs with rustc 1.100.1 on Linux.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, see

chapter('rs-files')
K = RKit()

K.code('paths', r'''
use std::path::{Path, PathBuf};

fn main() {
    let p = Path::new("photos/2026/diwali/lamp.jpeg");
    println!("file name: {:?}", p.file_name());
    println!("stem:      {:?}", p.file_stem());
    println!("extension: {:?}", p.extension());
    println!("parent:    {:?}", p.parent());

    let parts: Vec<_> = p.components().map(|c| c.as_os_str().to_string_lossy().into_owned()).collect();
    println!("parts:     {parts:?}");

    let mut out = PathBuf::from("backup");
    out.push("2026");
    out.push("lamp.jpeg");
    out.set_extension("webp");
    println!("new path:  {}", out.display());

    println!("joined:    {}", Path::new("/home/asha").join("notes.txt").display());
    println!("absolute?  {} {}", Path::new("/etc/hosts").is_absolute(), p.is_absolute());
    println!("is jpeg?   {}", p.extension().is_some_and(|e| e.eq_ignore_ascii_case("jpeg") || e == "jpg"));
}
''')

K.code('readwrite', r'''
use std::fs::{self, File, OpenOptions};
use std::io::{self, BufRead, BufReader, BufWriter, Write};

fn main() -> io::Result<()> {
    // Write a whole file in one call, then read it back
    fs::write("sales.csv", "city,amount\nPune,250\nDelhi,120\n")?;
    let text = fs::read_to_string("sales.csv")?;
    print!("{text}");

    // Append without wiping what is there
    let mut f = OpenOptions::new().append(true).open("sales.csv")?;
    writeln!(f, "Chennai,90")?;

    // Many small writes: BufWriter collects them and writes in big pieces
    let mut w = BufWriter::new(File::create("big.csv")?);
    for i in 0..1000 {
        writeln!(w, "row{i},{}", i % 7)?;
    }
    w.flush()?;                                   // push the last bytes out, and see any error

    // Read line by line without loading the file into memory
    let reader = BufReader::new(File::open("sales.csv")?);
    let mut total = 0;
    for line in reader.lines().skip(1) {
        let line = line?;
        let amount: u32 = line.split(',').nth(1).unwrap().parse().unwrap();
        total += amount;
    }
    println!("total of sales.csv: {total}");
    println!("big.csv: {} bytes, {} lines", fs::metadata("big.csv")?.len(), fs::read_to_string("big.csv")?.lines().count());
    println!("exists: {} {}", fs::exists("big.csv")?, fs::exists("missing.csv")?);
    Ok(())
}
''', trace=False)

K.code('folders', r'''
use std::fs;
use std::io;
use std::path::Path;

// Walk a folder tree and add up file sizes, like `du`
fn total_size(dir: &Path) -> io::Result<u64> {
    let mut sum = 0;
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let meta = entry.metadata()?;
        sum += if meta.is_dir() { total_size(&entry.path())? } else { meta.len() };
    }
    Ok(sum)
}

// Save safely: write a temporary file, then rename it over the old one
fn save_atomic(path: &Path, data: &str) -> io::Result<()> {
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, data)?;
    fs::rename(&tmp, path)                        // a rename is all or nothing on the same disk
}

fn main() -> io::Result<()> {
    fs::create_dir_all("shop/bills/2026")?;
    fs::write("shop/readme.txt", "Sharma Sweets")?;
    fs::write("shop/bills/2026/jan.txt", "ladoo 4\nsamosa 2\n")?;
    fs::write("shop/bills/2026/feb.txt", "jalebi 10\n")?;

    let mut names: Vec<String> = fs::read_dir("shop/bills/2026")?
        .map(|e| e.map(|e| e.file_name().to_string_lossy().into_owned()))
        .collect::<io::Result<_>>()?;
    names.sort();                                 // read_dir gives no fixed order
    println!("bills: {names:?}");
    println!("total size: {} bytes", total_size(Path::new("shop"))?);

    save_atomic(Path::new("shop/readme.txt"), "Sharma Sweets, Pune")?;
    println!("readme: {}", fs::read_to_string("shop/readme.txt")?);
    println!("tmp left behind: {}", Path::new("shop/readme.tmp").exists());

    fs::copy("shop/bills/2026/jan.txt", "shop/jan-copy.txt")?;
    fs::remove_dir_all("shop/bills")?;
    println!("bills folder gone: {}", !Path::new("shop/bills").exists());
    Ok(())
}
''')

K.code('errors', r'''
use std::fs;
use std::io::{self, ErrorKind};

fn load_settings(path: &str) -> io::Result<String> {
    match fs::read_to_string(path) {
        Ok(text) => Ok(text),
        Err(e) if e.kind() == ErrorKind::NotFound => {
            println!("{path} not found, writing the defaults");
            let defaults = "theme=light\nlang=hi\n".to_string();
            fs::write(path, &defaults)?;
            Ok(defaults)
        }
        Err(e) => Err(e),                         // anything else is a real problem
    }
}

fn main() {
    let first = load_settings("settings.ini").unwrap();
    let second = load_settings("settings.ini").unwrap();
    println!("same both times: {}", first == second);

    match fs::read_to_string("/no/such/folder/x.txt") {
        Ok(_) => println!("found it"),
        Err(e) => println!("kind: {:?}, message: {e}", e.kind()),
    }

    fs::create_dir_all("data").unwrap();
    let e = fs::read_to_string("data").unwrap_err();
    println!("reading a folder as text: {:?}", e.kind());
}
''')

K.code('process', r'''
use std::io::Write;
use std::process::{Command, Stdio};

fn main() -> std::io::Result<()> {
    // Run a program and collect what it prints
    let out = Command::new("echo").args(["namaste", "duniya"]).output()?;
    println!("echo said: {:?}, success: {}", String::from_utf8_lossy(&out.stdout).trim(), out.status.success());

    // Exit codes: 0 means fine, anything else is an error code chosen by the program
    let status = Command::new("sh").args(["-c", "exit 3"]).status()?;
    println!("exit code: {:?}", status.code());

    // Feed input through a pipe and read the result
    let mut child = Command::new("sort").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
    child.stdin.take().unwrap().write_all(b"mango\napple\nbanana\n")?;  // dropping stdin closes the pipe
    let sorted = child.wait_with_output()?;
    println!("sorted: {:?}", String::from_utf8_lossy(&sorted.stdout).lines().collect::<Vec<_>>());

    // Environment variables for the child only
    let env = Command::new("sh").args(["-c", "echo $CITY"]).env("CITY", "Pune").output()?;
    println!("child saw CITY={}", String::from_utf8_lossy(&env.stdout).trim());

    // A program that does not exist is an error from spawn, not a panic
    match Command::new("no-such-tool").output() {
        Ok(_) => println!("ran"),
        Err(e) => println!("could not start: {:?}", e.kind()),
    }
    Ok(())
}
''', trace=False)

K.code('lock', r'''
use std::fs::File;

fn main() -> std::io::Result<()> {
    // Only one copy of a nightly job may run at a time (File::lock, stable since Rust 1.89)
    let first = File::create("backup.lock")?;
    first.lock()?;                                   // waits until no one else holds the lock
    println!("first run holds the lock");

    let second = File::open("backup.lock")?;         // a second run of the program would do this
    match second.try_lock() {
        Ok(()) => println!("second run got the lock"),
        Err(e) => println!("second run must wait: {e}"),
    }

    first.unlock()?;
    println!("after unlock, second run: {:?}", second.try_lock().is_ok());
    Ok(())
}
''')

K.lesson('paths', 'Paths that work on every computer', f'''
{talk('A path is the address of a file, like a postal address with country, city, street and house. Windows writes it with backslashes and Linux and macOS with forward slashes, and file names are not always valid text. Rust gives you Path, a borrowed path like a str, and PathBuf, an owned path you can change like a String. Use join and push instead of gluing strings with slashes, and the same code works on Windows, Linux and macOS.')}
{run('paths')}
{table(['Method', 'Gives', 'For photos/2026/diwali/lamp.jpeg'], [
    ['<code>file_name()</code>', 'The last part', '<code>lamp.jpeg</code>'],
    ['<code>file_stem()</code>', 'The name without extension', '<code>lamp</code>'],
    ['<code>extension()</code>', 'The text after the last dot', '<code>jpeg</code>'],
    ['<code>parent()</code>', 'Everything before the last part', '<code>photos/2026/diwali</code>'],
    ['<code>join(p)</code>, <code>push(p)</code>', 'A longer path with the right separator', '<code>backup/2026</code>'],
    ['<code>display()</code>', 'Something printable', 'for println!'],
])}
{note('File names on Linux can contain bytes that are not valid UTF-8. That is why <code>file_name()</code> returns an OsStr, not a str. Use <code>to_string_lossy()</code> when you only need to show it.', 'tip')}
''', kw=['Path', 'PathBuf', 'join', 'push', 'extension', 'file_stem', 'components', 'OsStr', 'to_string_lossy', 'cross platform'])

K.lesson('readwrite', 'Reading and writing files', f'''
{talk('For small files, fs read to string and fs write do everything in one line. For a log or a CSV that keeps growing, open it with OpenOptions and append. For big files, read line by line with BufReader, so a 2 GB file never has to fit in memory, and write through BufWriter. Every write to a plain File is a trip into the operating system, a system call. BufWriter collects bytes in memory and makes one trip when its 8 KB buffer is full, like a postman who carries a full bag instead of walking to the post office for every letter. Try the animation to count the trips.')}
{viz('rsbufio')}
{run('readwrite')}
{note('Call <code>flush()</code> on a BufWriter before it goes away. Dropping it also flushes, but any error is then silently ignored, so a full disk could lose your last lines without a word.', 'warn')}
''', kw=['fs::read_to_string', 'fs::write', 'OpenOptions', 'append', 'BufReader', 'lines', 'BufWriter', 'flush', 'system call', 'fs::exists'])

K.lesson('folders', 'Folders, walking a tree and safe saves', f'''
{talk('create dir all makes a whole chain of folders at once, like mkdir minus p. read dir lists a folder, but in no fixed order, so sort the names if order matters. A function that calls itself can walk a whole tree and add up sizes, the way the du command does. The safest way to save a file is to write a temporary file and then rename it over the old one. A rename on the same disk happens all at once, so a power cut leaves either the old file or the new one, never half of each.')}
{run('folders')}
{steps('Safe file habits', ['Build paths with join, never with string slashes.', 'Sort read_dir results before showing them.', 'Save important files with write then rename.', 'Use remove_dir_all only on folders your program created, and double check the path first.', 'Lock files that two copies of a program might write at the same time.'])}
''', kw=['create_dir_all', 'read_dir', 'metadata', 'recursion', 'du', 'atomic save', 'rename', 'copy', 'remove_dir_all'])

K.lesson('errors', 'When files go wrong', f'''
{talk('Files fail all the time: the file is missing, the folder is read only, the disk is full, or the path is a folder. Every fs function returns an io Result, and the error has a kind you can match on. A common pattern is to treat NotFound as a normal case, for example by writing default settings the first time a program runs, and to pass every other error up with the question mark.')}
{run('errors')}
{table(['ErrorKind', 'Usually means'], [
    ['<code>NotFound</code>', 'The file or folder does not exist'],
    ['<code>PermissionDenied</code>', 'You may not read or write it'],
    ['<code>AlreadyExists</code>', 'create_new or create_dir found something there'],
    ['<code>IsADirectory</code>', 'You tried to read a folder as a file'],
    ['<code>StorageFull</code>', 'The disk is full'],
    ['<code>WouldBlock</code>', 'try_lock or a non blocking call could not finish now'],
])}
''', kw=['io::Result', 'ErrorKind', 'NotFound', 'PermissionDenied', 'IsADirectory', 'default settings', '? operator'])

K.lesson('process', 'Running other programs', f'''
{talk('Programs often need to start other programs: a build tool runs the compiler, a backup tool runs tar, a deploy script runs git. std process Command does this without a shell. output waits and collects everything the child printed. status only waits for the exit code, where zero means success. spawn starts the child and gives you its pipes, so you can feed it input and read its answer while it runs. Passing arguments as a list, not as one string for a shell, means a file name with spaces or a semicolon cannot be turned into an extra command.')}
{run('process')}
{versus('output, status or spawn', ['Method', 'Waits?', 'You get', 'Use it for'], [
    ['<code>output()</code>', 'Yes', 'Exit status, stdout and stderr as bytes', 'Short commands whose output you need'],
    ['<code>status()</code>', 'Yes', 'Exit status only, output goes to your terminal', 'Running a tool for the user'],
    ['<code>spawn()</code>', 'No', 'A Child with pipes', 'Feeding input, long running jobs, many children at once'],
], 'Prefer Command with args over <code>sh -c</code> with a built string. It avoids shell injection.')}
''', kw=['std::process::Command', 'output', 'status', 'spawn', 'Stdio::piped', 'exit code', 'env', 'shell injection', 'wait_with_output'])

K.lesson('lock', 'Locking a file', f'''
{talk('A nightly backup job started by a timer might still be running when the next one starts. Two copies writing the same files can corrupt them. Since Rust 1.89, File has lock, try lock and unlock. The first run takes the lock. A second run calls try lock, sees that the file is locked, and can wait or quit politely. The operating system releases the lock when the file is closed or the program ends, even after a crash.')}
{run('lock')}
{ladder(
    '<p>Path and PathBuf, fs::read_to_string and fs::write.</p>',
    '<p>OpenOptions for append, BufReader for lines, BufWriter with flush, read_dir and create_dir_all.</p>',
    '<p>Match ErrorKind, save with write then rename, run programs with Command and pipes.</p>',
    '<p>File locks, walking huge trees in parallel, watching folders with the notify crate, and memory mapped files with memmap2.</p>')}
{files('Three tasks: change a file extension, count words line by line, and parse key=value settings while skipping comments.')}
''', kw=['File::lock', 'try_lock', 'unlock', 'Rust 1.89', 'single instance', 'cron job'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Path</b> and <b>PathBuf</b> build addresses with join and push, on every operating system.',
    '<b>fs::read_to_string</b> and <b>fs::write</b> for small files, <b>BufReader</b> and <b>BufWriter</b> for big ones.',
    '<b>read_dir</b> has no fixed order. <b>create_dir_all</b> makes a chain. Save with write then <b>rename</b>.',
    'Match <b>ErrorKind</b> for missing files and pass the rest up with ?.',
    '<b>Command</b> runs programs with output, status or spawn. <b>File::lock</b> keeps one copy of a job running.'],
    'Real world Rust 4.1: command line tools.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which type is an owned path you can change?', ['Path', 'PathBuf', 'String', 'OsStr'], 1, 'Like String.', 'Path is the borrowed one, like str.')
K.quiz('e', 'Which call reads a whole small file into a String?', ['fs::read_dir', 'fs::read_to_string', 'File::create', 'fs::metadata'], 1, 'One line.', 'It returns io::Result<String>.')
K.quiz('e', 'What does an exit code of 0 mean?', ['Error', 'Success', 'Still running', 'Killed'], 1, 'Zero is good.', 'Any other number is an error code.')
K.quiz('m', 'Why use BufWriter for many small writes?', ['It compresses', 'It turns many system calls into a few', 'It is required', 'It encrypts'], 1, 'Fewer trips.', 'The default buffer is 8 KB.')
K.quiz('m', 'In what order does read_dir return entries?', ['Alphabetical', 'No fixed order', 'Newest first', 'By size'], 1, 'Sort them yourself.', 'It depends on the file system.')
K.quiz('m', 'How do you add lines to the end of an existing file?', ['File::create', 'OpenOptions::new().append(true).open(path)', 'fs::write', 'fs::copy'], 1, 'Append.', 'File::create would empty it first.')
K.quiz('m', 'Which ErrorKind means the file does not exist?', ['PermissionDenied', 'NotFound', 'InvalidData', 'Other'], 1, 'NotFound.', 'Often handled by creating defaults.')
K.quiz('h', 'Why save with write to a temp file then rename?', ['Speed', 'A rename is all or nothing, so a crash never leaves half a file', 'Rename compresses', 'To change the date'], 1, 'Atomic.', 'On the same file system.')
K.quiz('h', 'Why pass arguments with .args([...]) instead of building a string for sh -c?', ['Shorter', 'A name with ; or spaces cannot become an extra command', 'Faster', 'Required on Linux'], 1, 'Shell injection.', 'No shell reads the arguments.')
K.quiz('h', 'Since which Rust version does File have lock and try_lock?', ['1.0', '1.81', '1.89', '1.100'], 2, 'August 2025.', 'Along with lock_shared and unlock.')
K.quiz('x', 'Interview: your tool reads a 20 GB log. What do you use?', ['fs::read_to_string', 'BufReader::lines or a streaming parser, never the whole file at once', 'A bigger server', 'Vec<u8> of the whole file'], 1, 'Stream it.', 'Memory stays small.')

K.calc('e', 'sales.csv has amounts 250 and 120 before Chennai is appended. What total does the program print?', '460', 'Count all rows.', ['The append adds Chennai,90 before the read.', '250 + 120 + 90.', eq('460')], check=460)
K.calc('e', 'Writing 1,000 lines with a plain File and one writeln! each makes about how many system calls?', '1000', 'One per write.', ['Each writeln! goes straight to the OS.', 'There are 1,000 lines.', eq('1000')], check=1000)
K.calc('m', 'big.csv is 8,890 bytes. With an 8,192 byte BufWriter, how many system calls write it?', '2', 'Round up.', ['The first call writes 8,192 bytes.', 'The flush writes the last 698 bytes.', eq('2 calls')], check=2)
K.calc('m', 'jan.txt has 17 bytes, feb.txt 10 and readme.txt 13. Total size?', '40', 'Add them.', ['17 + 10 = 27.', '27 + 13 = 40.', eq('40 bytes')], check=40)
K.calc('h', 'A tool runs 30 commands with output(), each taking 200 ms, one after another. Seconds in total?', '6', 'Multiply.', ['output() waits for each child.', '30 &times; 200 ms = 6,000 ms.', eq('6 seconds')], check=6)
K.calc('h', 'With spawn() and 6 children at a time, how many seconds for the same 30 commands?', '1', 'Rounds of six.', ['30 / 6 = 5 rounds.', 'Each round takes 200 ms.', eq('5 &times; 200 ms = 1 second')], check=1)

K.assign('ext', 'e', 'Change the extension',
         '<p>Write <code>to_webp</code>: return the same path with the extension changed to <code>webp</code>, as a String.</p>',
         '''
use std::path::Path;

fn to_webp(p: &str) -> String {
    p.to_string() // replace this
}
''', [('to_webp("photos/lamp.jpeg")', '"photos/lamp.webp"'), ('to_webp("a/b/c.png")', '"a/b/c.webp"'), ('to_webp("notes")', '"notes.webp"')],
         '''
use std::path::Path;

fn to_webp(p: &str) -> String {
    Path::new(p).with_extension("webp").display().to_string()
}
''', 'Use <code>Path::new(p).with_extension("webp")</code>.', '<p>with_extension replaces the extension, or adds one if there was none.</p>')
K.assign('words', 'm', 'Count words line by line',
         '<p>Write <code>count_words</code> that reads text line by line with <code>BufRead::lines</code> and returns the number of words. It takes any reader, so tests can pass bytes.</p>',
         '''
use std::io::BufRead;

fn count_words<R: BufRead>(reader: R) -> usize {
    0 // replace this
}
''', [('count_words("chai is ready\\nsamosa too\\n".as_bytes())', '5'), ('count_words("".as_bytes())', '0'), ('count_words("  one   two  ".as_bytes())', '2')],
         '''
use std::io::BufRead;

fn count_words<R: BufRead>(reader: R) -> usize {
    reader.lines().map(|l| l.unwrap().split_whitespace().count()).sum()
}
''', 'Map each line to <code>split_whitespace().count()</code> and sum.', '<p>A &amp;[u8] is a BufRead, so the same function works on a file wrapped in BufReader.</p>')
K.assign('settings', 'h', 'Parse a settings file',
         '<p>Write <code>parse</code> that turns <code>key=value</code> lines into a sorted list of pairs. Skip empty lines and lines starting with <code>#</code>, and trim spaces around keys and values.</p>',
         '''
fn parse(text: &str) -> Vec<(String, String)> {
    Vec::new() // replace this
}
''', [('parse("theme = dark\\n# comment\\n\\nlang=hi\\n")', '[("lang", "hi"), ("theme", "dark")]'), ('parse("")', '[]')],
         '''
fn parse(text: &str) -> Vec<(String, String)> {
    let mut out: Vec<(String, String)> = text
        .lines()
        .map(str::trim)
        .filter(|l| !l.is_empty() && !l.starts_with('#'))
        .filter_map(|l| l.split_once('='))
        .map(|(k, v)| (k.trim().to_string(), v.trim().to_string()))
        .collect();
    out.sort();
    out
}
''', 'Trim each line, filter blanks and comments, then <code>split_once</code> on the equals sign.', '<p>For real projects, the toml crate with serde does this and much more.</p>')

K.must('Paths', 'Path::new, PathBuf::from, join, push, with_extension, file_name, extension, display().')
K.must('Read and write', 'fs::read_to_string, fs::write, OpenOptions::new().append(true), BufReader::lines, BufWriter plus flush.')
K.must('Folders', 'create_dir_all, read_dir (sort it), metadata, copy, rename for safe saves, remove_dir_all with care.')
K.must('Errors', 'match e.kind() { ErrorKind::NotFound => ..., _ => return Err(e) }, and ? for the rest.')
K.must('Processes and locks', 'Command::new(p).args([..]).output() or status() or spawn() with Stdio::piped(). File::lock, try_lock, unlock (1.89).')

T = K.topic(
    slug='rs-files', topic='rs-files', step=(4, 'Systems programming', 'rs-r4', 'Files, folders and other programs.', 'Advanced'),
    title='Files, folders and processes', short='Files and processes', badge='4.7', minutes=55,
    lead='Work with the file system the way real tools do: portable paths, reading and writing small and huge files, buffered I/O, folders and safe saves, file errors, running other programs with pipes, and file locks.',
    desc='Rust files and processes: Path, PathBuf, fs::read_to_string, fs::write, OpenOptions append, BufReader lines, BufWriter flush, read_dir, create_dir_all, metadata, atomic rename, remove_dir_all, io ErrorKind, std::process::Command output status spawn, Stdio piped, exit codes, File::lock try_lock (Rust 1.89), fs::exists (Rust 1.81)',
    summary='Paths, file reading and writing, buffering, folders, safe saves, file errors, Command and file locks.',
    keywords=['std::fs', 'Path', 'BufReader', 'Command', 'File::lock'],
    recap='<p>Build paths with join, read big files line by line, buffer your writes, save with rename, match ErrorKind, and run other programs with Command.</p>',
    added='2026-12-15')
