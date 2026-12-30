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
<h3>The way to the flat</h3>
<p>&ldquo;Third floor, second door on the left&rdquo; is a description of a way. It is not the flat. You can write it down, correct it, extend it with &ldquo;and then the room at the back&rdquo;, all without ever going there. Whether there really is a door there you find out only when you are standing in front of it.</p>
<p>A path in a program is such a description. <code>photos/2026/diwali/lamp.jpeg</code> is a text that means something, and nothing has been opened yet.</p>
<p>One could take an ordinary <code>String</code> for it. But a path has parts, and the parts have a meaning. In addition, Windows writes the separator the other way round. That is why Rust has two types of its own: <code>Path</code> for looking at and <code>PathBuf</code> for building. They stand in the same relationship as <code>&amp;str</code> and <code>String</code>.</p>
{run('paths')}
<h3>Taking a path apart</h3>
<p>The last part is <code>lamp.jpeg</code>. Without its ending it is <code>lamp</code>, and the ending is <code>jpeg</code>. Everything before that is the folder. All of these answers are in a box, an <code>Option</code>, because they may be missing. A file named <code>README</code> has no ending.</p>
<p>Then a new path is built, part by part with <code>push</code>, and the ending is exchanged. Out comes <code>backup/2026/lamp.webp</code>. You never wrote a slash. On Windows the right one would have been put in.</p>
<p>At the end there are two questions: does the path begin right at the top, and is it a picture. With the second, note the <code>eq_ignore_ascii_case</code>. Cameras like to write <code>.JPEG</code>.</p>
{table(['Method', 'Gives', 'For photos/2026/diwali/lamp.jpeg'], [
    ['<code>file_name()</code>', 'The last part', '<code>lamp.jpeg</code>'],
    ['<code>file_stem()</code>', 'The name without extension', '<code>lamp</code>'],
    ['<code>extension()</code>', 'The text after the last dot', '<code>jpeg</code>'],
    ['<code>parent()</code>', 'Everything before the last part', '<code>photos/2026/diwali</code>'],
    ['<code>join(p)</code>, <code>push(p)</code>', 'A longer path with the right separator', '<code>backup/2026</code>'],
    ['<code>display()</code>', 'Something printable', 'for println!'],
])}
<h3>Relative to what</h3>
<p>A path without a slash at the front is relative. It counts from the folder in which the program was started, and not from the folder in which the program lies. This is the most common reason for &ldquo;it works on my computer&rdquo;. You start it from the project folder, somebody else starts it from their home folder, and <code>data/list.csv</code> is not there.</p>
<p>There are three ways out. Have the path given to you as an argument. Take a folder that is meant for it, and for this there is the package <code>directories</code>, which knows where settings belong on each system. Or, if the file belongs to the program and never changes, build it in with <code>include_str!("list.csv")</code>. Then it can no longer be missing.</p>
{note('File names on Linux can contain bytes that are not valid UTF-8. That is why <code>file_name()</code> returns an OsStr, not a str. Use <code>to_string_lossy()</code> when you only need to show it.', 'tip')}
<h3>Paths that come from strangers</h3>
<p>If a visitor sends the name of a file, be careful. With <code>join</code> a name that begins with a slash replaces everything that was there before, and two dots lead one floor up. So do not put a foreign name into a path as it is. Take only the last part with <code>file_name()</code>, check that it contains only letters, digits and a dot, or even better, give the file a name of your own and remember the other one in the database.</p>
''', kw=['Path', 'PathBuf', 'join', 'push', 'extension', 'file_stem', 'components', 'OsStr', 'to_string_lossy', 'cross platform'])

K.lesson('readwrite', 'Reading and writing files', f'''
<h3>Shopping with a basket</h3>
<p>You need twelve things from the shop at the corner. You can go twelve times and bring back one each time. Or you take a basket, collect, and go once. The shop is the same distance away both times.</p>
<p>For a program the way to the disk is the way to the shop. Each time it has to ask the operating system. This takes perhaps half a millionth of a second, and writing 20 letters into memory takes a hundredth of that.</p>
{viz('rsbufio')}
<h3>Four trips and not twelve</h3>
<p>In the animation twelve lines with 20 letters each are written, and the basket holds 64. After three lines there are 60 in it, the fourth no longer fits, so it is emptied. In the end there are four trips. Take away the tick for the buffer, and there are twelve.</p>
<p>In reality the basket holds 8,192. With lines of 20 letters each this is about 400 lines per trip. If you write a million lines, these are 2,500 trips and not a million. In time this is around 20 thousandths of a second against half a second.</p>
{run('readwrite')}
<h3>The five ways in the program</h3>
<p><code>fs::write</code> writes everything in one go, and if there was already something there, it is gone. <code>read_to_string</code> fetches everything in one go. For small files you need nothing else.</p>
<p><code>OpenOptions</code> with <code>append</code> hangs something on at the end. &ldquo;Chennai,90&rdquo; is added, and the two other lines remain. For a log that is right.</p>
<p><code>BufWriter</code> is the basket, here for a thousand lines. 8,890 bytes, so two trips. And <code>BufReader</code> is the basket in the other direction. It hands out line after line, and there are never more than 8 kilobytes in memory, even if the file has 20 gigabytes. 250 plus 120 plus 90 is 460.</p>
{note('Call <code>flush()</code> on a BufWriter before it goes away. Dropping it also flushes, but any error is then silently ignored, so a full disk could lose your last lines without a word.', 'warn')}
<h3>Emptied is not yet safe</h3>
<p>After <code>flush</code> the letters are with the operating system. It has its own basket, and it brings it to the disk when it suits it, often only after some seconds. If your program crashes, nothing happens. If the power goes out, the last seconds may be gone.</p>
<p>For things that must not be lost there is <code>file.sync_all()</code>. It waits until the disk says &ldquo;I have it&rdquo;. This takes a few thousandths of a second. So not after each line, but after each thing that counts, such as a completed order. It is one of the reasons why it pays to leave such data to a database. It has been doing exactly this for you all along.</p>
''', kw=['fs::read_to_string', 'fs::write', 'OpenOptions', 'append', 'BufReader', 'lines', 'BufWriter', 'flush', 'system call', 'fs::exists'])

K.lesson('folders', 'Folders, walking a tree and safe saves', f'''
<h3>The box within the box</h3>
<p>When you clear out an attic you open a box, and inside there are things and further boxes. With each of these you do the same. The job description contains itself: &ldquo;Add up what is in it. If it is a box, do the same with it.&rdquo;</p>
{run('folders')}
<h3>The size of a shop</h3>
<p><code>total_size</code> goes through a folder. If an entry is a file, it adds the size. If it is a folder, it calls itself with it. 13 bytes for the name of the shop, 17 for January, 10 for February, 40 in all.</p>
<p>The names are sorted before they are shown, and there is a reason for this. <code>read_dir</code> gives them in whatever order the disk has them. On your computer this may be alphabetical by accident, and on the server it is not. If a test then sometimes fails, this is often why.</p>
<p>For real trees take the package <code>walkdir</code>. It thinks of things that are missing here: links that lead round in a circle, folders that you may not read, and ten thousand levels.</p>
<h3>Saving without a gap</h3>
<p><code>fs::write</code> first empties the file and then writes the new content. If in between the power goes out or the disk is full, the old one is gone and the new one is not there yet. For the readme of a shop that is a pity. For the list of all the bookings it is a disaster.</p>
<p><code>save_atomic</code> does it differently. It writes the new content next to it, under a different name. Only when this has worked is it renamed, and renaming is a single step. At each moment there is a complete file with the right name, either the old one or the new one. You know this pattern from the database: both or none.</p>
<p>This only works on the same disk. So put the temporary file in the same folder and not in <code>/tmp</code>. And whoever wants to be very safe calls <code>sync_all</code> before the renaming.</p>
{steps('Safe file habits', ['Build paths with join, never with string slashes.', 'Sort read_dir results before showing them.', 'Save important files with write then rename.', 'Use remove_dir_all only on folders your program created, and double check the path first.', 'Lock files that two copies of a program might write at the same time.'])}
<h3>Before you delete</h3>
<p><code>remove_dir_all</code> does not ask and does not know a wastebasket. If the path is wrong, the wrong thing is gone, all of it. The worst case is a path that is put together from an empty variable: from <code>join("")</code> the folder above it remains. So before deleting, check that the path is not empty, that it lies in the folder you expect, and print it at least once. A good habit is moving things to a folder <code>_trash</code> first and emptying it after a week.</p>
''', kw=['create_dir_all', 'read_dir', 'metadata', 'recursion', 'du', 'atomic save', 'rename', 'copy', 'remove_dir_all'])

K.lesson('errors', 'When files go wrong', f'''
<h3>Why the door does not open</h3>
<p>You are standing in front of a door and it does not open. Perhaps it is locked. Perhaps you are on the wrong floor and there is no such flat. Perhaps somebody is holding it shut from inside. &ldquo;It does not work&rdquo; is true in all three cases and does not help in any of them.</p>
{run('errors')}
<h3>Distinguishing instead of guessing</h3>
<p><code>load_settings</code> asks which reason it was. If the file does not exist, this is no accident but the first start. So the defaults are written, and it goes on. Everything else is passed on, for there something is really wrong. The second time the file exists, and both times the same content comes out.</p>
<p>It would be a mistake to treat every error like this. Imagine that the file is there but may not be read at the moment. If the program then writes the defaults over it, the user&rsquo;s settings have been wiped out, by the program that was supposed to protect them.</p>
<p>The kind is an enum, and so you can distinguish with <code>match</code>. Do not compare the text of the message. It is different on every system and in every language.</p>
{table(['ErrorKind', 'Usually means'], [
    ['<code>NotFound</code>', 'The file or folder does not exist'],
    ['<code>PermissionDenied</code>', 'You may not read or write it'],
    ['<code>AlreadyExists</code>', 'create_new or create_dir found something there'],
    ['<code>IsADirectory</code>', 'You tried to read a folder as a file'],
    ['<code>StorageFull</code>', 'The disk is full'],
    ['<code>WouldBlock</code>', 'try_lock or a non blocking call could not finish now'],
])}
<h3>Ask or simply do</h3>
<p>There is a temptation to ask first, &ldquo;does the file exist&rdquo;, and then to open it. Between the question and the opening something can happen. Another program deletes it. And you have to handle the error when opening anyway.</p>
<p>So simply open it and look at the answer. If you want to create a file only if it does not exist yet, there is <code>File::create_new</code>. It does both in one step, and if two programs try at the same moment, exactly one of them succeeds. Ask with <code>exists</code> only if you want to show something to a person.</p>
<h3>Say which file it was</h3>
<p>&ldquo;No such file or directory (os error 2)&rdquo; is what the operating system says. Which file, it does not say. In a program with twelve files somebody has to guess. Wrap the error up with the name, for instance with <code>anyhow</code> and <code>.with_context(|| format!("opening {{}}", path.display()))</code>. This is the most useful line in the whole chapter for the person who gets the call at night.</p>
''', kw=['io::Result', 'ErrorKind', 'NotFound', 'PermissionDenied', 'IsADirectory', 'default settings', '? operator'])

K.lesson('process', 'Running other programs', f'''
<h3>Sending somebody</h3>
<p>You do not have to be able to do everything yourself. For the lock there is a locksmith. You call them, tell them what to do, wait or do something else meanwhile, and in the end ask whether it worked.</p>
<p>A program can start other programs. This is useful if there is already a tool that does it well, <code>git</code>, <code>ffmpeg</code> or <code>sort</code>.</p>
{run('process')}
<h3>Five little jobs</h3>
<p><code>echo</code> says something, and we collect it. The second one ends with the number 3, and we see it. You know from the chapter on command line tools that everything except 0 means &ldquo;something was wrong&rdquo;.</p>
<p><code>sort</code> gets three fruits handed in through a pipe and gives them back sorted. Look at the <code>take()</code>: with it the pipe is closed after writing. If you forget this, <code>sort</code> waits for more, you wait for <code>sort</code>, and both are still sitting there tomorrow.</p>
<p>The fourth is given a variable for its own use. And the fifth does not exist, for which there is an error that you can deal with.</p>
{versus('output, status or spawn', ['Method', 'Waits?', 'You get', 'Use it for'], [
    ['<code>output()</code>', 'Yes', 'Exit status, stdout and stderr as bytes', 'Short commands whose output you need'],
    ['<code>status()</code>', 'Yes', 'Exit status only, output goes to your terminal', 'Running a tool for the user'],
    ['<code>spawn()</code>', 'No', 'A Child with pipes', 'Feeding input, long running jobs, many children at once'],
], 'Prefer Command with args over <code>sh -c</code> with a built string. It avoids shell injection.')}
<h3>Arguments are not a sentence</h3>
<p><code>Command::new("echo").args(["namaste", "duniya"])</code> passes on two words. Nobody cuts anything apart, nobody interprets spaces or special characters. This is safe, even if a word comes from a visitor.</p>
<p>It is different with <code>sh -c "..."</code>. There the text is read like a command line, and with it all the characters that have a meaning in it. If you glue something from a visitor into it, you have the same problem as with SQL in chapter 4.4. So call programs directly, with a list of words. You need the shell almost never.</p>
<h3>Limits and leftovers</h3>
<p>Programs that you start can hang. The standard library has no time limit for <code>output()</code>. With <code>spawn</code> and <code>try_wait</code> in a loop you can build one, and in tokio there is <code>tokio::process</code> together with <code>timeout</code>.</p>
<p>And a started program does not end by itself when yours ends. If you leave the <code>Child</code> lying around, it goes on. With <code>kill()</code> and <code>wait()</code> you clear up. The second is necessary too, since otherwise an empty entry remains in the list of the operating system, and this is really called a zombie.</p>
''', kw=['std::process::Command', 'output', 'status', 'spawn', 'Stdio::piped', 'exit code', 'env', 'shell injection', 'wait_with_output'])

K.lesson('lock', 'Locking a file', f'''
<h3>The sign &ldquo;occupied&rdquo;</h3>
<p>A bathroom shared by two flats has a bolt. If it is closed, a red field appears outside. Nobody has to know who is in there. It is enough to know that somebody is.</p>
<p>If two programs work on the same file, they do not know each other. They do not share any memory, so a <code>Mutex</code> is of no use. But they both see the same disk, and there you can put up a sign.</p>
{run('lock')}
<h3>Only one backup at a time</h3>
<p>A backup starts every night at two. One night it takes longer, and it is still running when the next one begins. Both write to the same place.</p>
<p>With the lock the second one asks and gets the answer &ldquo;would block&rdquo;. It can then say &ldquo;still running&rdquo; and go home. After the <code>unlock</code> it would work.</p>
<p>The nice thing is that the operating system looks after it. If the first program crashes, the lock is released by itself. The old way was to create a file called <code>running.lock</code> and to delete it at the end. If the program crashed in between, the file remained, and from then on no backup ran any more, until somebody noticed, often after months.</p>
<p>One limit: this sign is a polite one. A program that does not ask can write to the file nevertheless. It only protects among those who keep to it.</p>
<h3>A second example: the parish registers of Hallstatt</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Leopold is digitising old church registers in a village in Austria. 212 books, 340 pages on average, that is about 72,000 pictures. A program sorts them, makes small versions and writes a list.</p>
<p>On the first evening it runs for three hours and then stops: disk full. The list, which was written anew after each picture, has 0 bytes. It had just been emptied when the last bit of space ran out. Leopold begins from the start. After that the list is written next to it and renamed.</p>
<p>The second evening it is slow. For each picture the program opens the list, appends a line, and closes it. In the third book Leopold gets a <code>BufWriter</code>. Now it is fast, and when it crashes in book 9 because of a broken picture, the last 60 lines are missing. A compromise is found: after each page of a book into the basket, after each book <code>flush</code> and <code>sync_all</code>. At most one book has to be done again.</p>
<p>The next thing is the names. The files are called <code>Taufbuch_ä.tif</code>, and somewhere on the way from an old computer the ä has become a byte that is no valid text. <code>to_str()</code> gives <code>None</code>, and there was an <code>unwrap()</code> behind it. They take <code>to_string_lossy()</code> for displaying, and for opening the original path, untouched.</p>
<p>For the small versions Leopold calls a tool that everyone knows. With one picture it hangs, for a whole night. After that there is a limit of 30 seconds, and whatever exceeds it goes onto a list for a person. In the end there are 41 on it, and they really are all damaged.</p>
<p>And one Sunday the parish priest starts the program too, on the same disk, because it had been said that anyone may help. Since then the first line has been a lock, and the message says: &ldquo;Leopold&rsquo;s computer is already working on it. Please have a coffee.&rdquo;</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Path and PathBuf, fs::read_to_string and fs::write.</p>',
    '<p>OpenOptions for append, BufReader for lines, BufWriter with flush, read_dir and create_dir_all.</p>',
    '<p>Match ErrorKind, save with write then rename, run programs with Command and pipes.</p>',
    '<p>File locks, walking huge trees in parallel, watching folders with the notify crate, and memory mapped files with memmap2.</p>')}
{files('Three tasks: change a file extension, count words line by line, and parse key=value settings while skipping comments.')}
<h3>A wrong belief: files are the simple part</h3>
<p>A list in memory does what you say. A file is out there, in the world. The disk is full, somebody pulls out the stick, another program is writing in it, the name contains a character that you did not think of. That is why almost every function in this chapter gives back a <code>Result</code>. This is not pedantry on the part of the language. It is a fairly exact description of what it is like out there.</p>
''', kw=['File::lock', 'try_lock', 'unlock', 'Rust 1.89', 'single instance', 'cron job'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: think about what would happen if the power went out right now while you were saving something. Which programs would still have the old version, which the new one, and which neither. Some editors create a file with a tilde or with the ending <code>.tmp</code> next to yours. Have a look in your folder while one is open. Now you know what it is for.</p>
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
