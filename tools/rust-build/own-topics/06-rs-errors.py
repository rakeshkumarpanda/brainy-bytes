# Ownership and data 1.6: error handling. Follows The Rust Programming Language chapter 9 (unrecoverable errors with
# panic!, RUST_BACKTRACE, panic = 'abort' in Cargo profiles, Result<T, E>, matching on ErrorKind, unwrap and expect,
# propagating errors, the ? operator and From conversion, ? on Option, main returning Result, when to panic), the
# std::error::Error and std::num::ParseIntError docs, and the thiserror and anyhow crates (versions from crates.io,
# December 2026). The Cloudflare outage of 18 November 2025 is from Cloudflare's own post mortem: a Rust proxy called
# unwrap() on a Result when a feature file was larger than its limit. Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-errors')
K = RKit()

K.code('panic', r'''
fn main() {
    let v = vec![1, 2, 3];
    println!("about to read item 99");
    let x = v[99];
    println!("never printed {x}");
}
''', panic=True)

K.code('result', r'''
use std::fs::File;
use std::io::ErrorKind;

fn main() {
    match File::open("hello.txt") {
        Ok(_) => println!("opened"),
        Err(e) => match e.kind() {
            ErrorKind::NotFound => println!("hello.txt does not exist yet: {e}"),
            other => println!("some other problem: {other:?}"),
        },
    }

    let good: Result<i32, std::num::ParseIntError> = "42".parse();
    let bad: Result<i32, std::num::ParseIntError> = "4x2".parse();
    println!("{good:?}");
    println!("{bad:?}");
    if let Err(e) = &bad {
        println!("as text: {e}");
    }
}
''')

K.code('unwrap', r'''
fn main() {
    let port: u16 = "8080".parse().unwrap();           // fine: it is Ok
    println!("port {port}");
    let level: u8 = "9".parse().expect("level must be a number 0 to 255");
    println!("level {level}");
    let retries: u8 = "lots".parse().unwrap_or(3);     // a default instead of a panic
    println!("retries {retries}");
    let broken: u8 = "300".parse().expect("level must be a number 0 to 255");
    println!("never printed {broken}");
}
''', panic=True)

K.code('question', r'''
use std::num::ParseIntError;

fn not_empty(text: &str) -> Result<&str, String> {
    let t = text.trim();
    if t.is_empty() { Err(String::from("empty input")) } else { Ok(t) }
}

fn check_age(n: u8) -> Result<(), String> {
    if n > 130 { Err(format!("{n} is not a real age")) } else { Ok(()) }
}

fn read_age(text: &str) -> Result<u8, String> {
    let trimmed = not_empty(text)?;
    let n: u8 = trimmed.parse().map_err(|e: ParseIntError| e.to_string())?;
    check_age(n)?;
    Ok(n)
}

fn main() {
    for input in [" 42 ", "forty", "   ", "300", "150"] {
        println!("{input:>7} -> {:?}", read_age(input));
    }
}
''')

K.code('qopt', r'''
fn last_char_of_first_line(text: &str) -> Option<char> {
    text.lines().next()?.chars().last()
}

fn main() {
    println!("{:?}", last_char_of_first_line("Hello, world\nHow are you today?"));
    println!("{:?}", last_char_of_first_line(""));
    println!("{:?}", last_char_of_first_line("\nhi"));
}
''')

K.code('mainresult', r'''
use std::error::Error;

fn total(prices: &[&str]) -> Result<u32, Box<dyn Error>> {
    let mut sum = 0;
    for p in prices {
        sum += p.parse::<u32>()?;     // ParseIntError becomes Box<dyn Error> through From
    }
    Ok(sum)
}

fn main() -> Result<(), Box<dyn Error>> {
    println!("total: {}", total(&["10", "25", "7"])?);
    println!("total: {}", total(&["10", "oops"])?);
    println!("never printed");
    Ok(())
}
''', panic=True)

K.code('custom', r'''
use std::fmt;

#[derive(Debug)]
enum BankError {
    NotEnoughMoney { needed: u32, have: u32 },
    AccountLocked,
}

impl fmt::Display for BankError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            BankError::NotEnoughMoney { needed, have } => write!(f, "need {needed} but only have {have}"),
            BankError::AccountLocked => write!(f, "the account is locked"),
        }
    }
}

impl std::error::Error for BankError {}

struct Account {
    balance: u32,
    locked: bool,
}

impl Account {
    fn withdraw(&mut self, amount: u32) -> Result<u32, BankError> {
        if self.locked {
            return Err(BankError::AccountLocked);
        }
        if amount > self.balance {
            return Err(BankError::NotEnoughMoney { needed: amount, have: self.balance });
        }
        self.balance -= amount;
        Ok(self.balance)
    }
}

fn main() {
    let mut acc = Account { balance: 100, locked: false };
    println!("{:?}", acc.withdraw(30));
    match acc.withdraw(500) {
        Ok(left) => println!("left {left}"),
        Err(e) => println!("refused: {e}"),
    }
    acc.locked = true;
    if let Err(e) = acc.withdraw(1) {
        println!("refused: {e} ({e:?})");
    }
}
''')

K.code('thiserr', r'''
use anyhow::{Context, Result};
use thiserror::Error;

#[derive(Debug, Error)]
enum ConfigError {
    #[error("missing key {0}")]
    Missing(String),
    #[error("bad number for {key}")]
    BadNumber { key: String, source: std::num::ParseIntError },
}

fn get_port(text: &str) -> std::result::Result<u16, ConfigError> {
    let line = text
        .lines()
        .find(|l| l.starts_with("port="))
        .ok_or_else(|| ConfigError::Missing("port".into()))?;
    line[5..].parse().map_err(|source| ConfigError::BadNumber { key: "port".into(), source })
}

fn start(text: &str) -> Result<u16> {
    let port = get_port(text).context("could not read the server settings")?;
    Ok(port)
}

fn main() {
    println!("{:?}", start("host=local\nport=8080"));
    for bad in ["host=local", "port=80x"] {
        if let Err(e) = start(bad) {
            println!("error: {e:#}");
        }
    }
}
''', deps={'thiserror': '2', 'anyhow': '1'})

K.lesson('kinds', 'Two kinds of error', f'''
<h3>The burnt fuse and the closed shop</h3>
<p>You want to bake a cake. In the first case you drive to the shop, and there are no eggs. This is annoying but nothing unusual. You drive to another one, or you bake something without eggs. In the second case you switch on the oven, there is a bang, and the whole kitchen is dark. Now you do not go on baking. You stop and look for what is broken.</p>
<p>Both are errors, but they need completely different answers. The first is a part of life and you can plan for it. The second should never have happened.</p>
<p>Rust makes a clear distinction here. For the first kind there is <code>Result</code>, a value that says whether something worked. For the second there is <code>panic!</code>, which stops the program at that point.</p>
{run('panic')}
<h3>What a panic is</h3>
<p>The list has three entries, and somebody asks for number 99. There is no sensible answer to this. A 0 would be a lie. So the program stops, says where it was and what the matter is, and the line after it, &ldquo;never printed&rdquo;, does not appear.</p>
<p>While it stops, everything is tidied up. All the owners go, from the inside to the outside, files are closed, connections ended. This is called unwinding, like rolling a ball of wool back up. A panic is an orderly departure and not a crash in the way you know it from C.</p>
{table(['', 'panic!', 'Result&lt;T, E&gt;'], [
    ['Meaning', 'A bug, a broken promise in the code', 'An expected failure the caller can handle'],
    ['Examples', 'Index out of bounds, unwrap on Err, overflow in debug', 'File not found, bad input, network down'],
    ['What happens', 'The thread stops and unwinds (or the process aborts)', 'A value is returned, nothing stops'],
    ['Visible in the type?', 'No', 'Yes, the signature says it can fail'],
])}
<h3>The question that decides</h3>
<p>Imagine that you have to explain the error to somebody. If you say &ldquo;I made a mistake there, that must not happen&rdquo;, it is a panic. If you say &ldquo;well, that can happen, the file just was not there&rdquo;, it is a <code>Result</code>.</p>
<p>Nearly everything that comes from outside belongs to the second kind: input from people, files, the network, dates from other programs. The world outside does not have to stick to your ideas.</p>
{note('Set RUST_BACKTRACE=1 to see the chain of function calls that led to a panic. In Cargo.toml, <code>panic = "abort"</code> under a profile stops the process at once instead of unwinding, which makes the binary smaller.', 'tip')}
''', kw=['panic!', 'unrecoverable', 'recoverable', 'RUST_BACKTRACE', 'unwinding', 'abort'])

K.lesson('result', 'Result: Ok or Err', f'''
<h3>The delivery note</h3>
<p>A supplier brings a pallet. Before anybody unpacks, they look at the delivery note. It either says &ldquo;delivered: 40 boxes&rdquo; or &ldquo;not delivered, reason: lorry broken down&rdquo;. There is no third possibility, and nobody unpacks an imaginary pallet.</p>
<p><code>Result</code> is this note. It has two forms: <code>Ok</code> with the goods and <code>Err</code> with the reason.</p>
{run('result')}
<h3>Three deliveries</h3>
<p>First a file is to be opened that does not exist. <code>File::open</code> gives back an <code>Err</code>, and in it there is a precise reason. The inner <code>match</code> asks for the kind. <code>NotFound</code> is something that you can deal with, for example by creating the file. For all others there is a second line, since &ldquo;no permission&rdquo; needs a different answer.</p>
<p>Then &ldquo;42&rdquo; is turned into a number, and <code>Ok(42)</code> comes out. With &ldquo;4x2&rdquo; it is <code>Err</code>, and the reason is <code>InvalidDigit</code>, an invalid digit. The last line shows the same error once more in a form for people: &ldquo;invalid digit found in string&rdquo;. So an error too has a packing list and a label, <code>Debug</code> and <code>Display</code>.</p>
{wwh('<code>enum Result&lt;T, E&gt; {{ Ok(T), Err(E) }}</code>, in the prelude like Option.',
     'Failure becomes a normal value in the type, so no caller can forget that a call may fail. The compiler warns about an unused Result.',
     'Handle it with match, if let, the ? operator, or helpers such as map_err, unwrap_or, unwrap_or_else and ok().')}
<h3>Why not exceptions</h3>
<p>In Java, Python and many others an error flies up through the program until somebody catches it. This has one advantage: you can forget about it at first. And that is the disadvantage as well. You cannot tell from a line of code whether something can fly out of it. You notice when it happens for the first time.</p>
<p>In Rust it is on the sign at the hatch: <code>-&gt; Result&lt;i32, ParseIntError&gt;</code>. Whoever calls the function sees that it can go wrong, and with what. And whoever ignores the result gets a warning from the compiler. Nothing flies. An error is a value like any other, and you can put it into a list, count it or pass it on.</p>
''', kw=['Result', 'Ok', 'Err', 'ErrorKind', 'File::open', 'parse'])

K.lesson('unwrap', 'unwrap, expect and safe defaults', f'''
<h3>Opening the parcel without shaking it</h3>
<p>Sometimes you want to skip the looking. Just give me the goods, it will be all right. There is a function for this, <code>unwrap</code>, and it does precisely what you ask: if it is <code>Ok</code>, you have the value. If it is <code>Err</code>, the program stops.</p>
{run('unwrap')}
<h3>Four times the same question</h3>
<p>&ldquo;8080&rdquo; is a number, <code>unwrap</code> hands it out. &ldquo;9&rdquo; as well, here with <code>expect</code>, which does the same but prints a sentence of yours in case of an accident. &ldquo;lots&rdquo; is not a number, but there was a plan B: <code>unwrap_or(3)</code>, and it goes on with 3. &ldquo;300&rdquo; would be a number but does not fit into a <code>u8</code>. And here it ends: &ldquo;level must be a number 0 to 255: ParseIntError {{ kind: PosOverflow }}&rdquo;.</p>
<p>Look at how much more the third variant gives you. The program is still running.</p>
{scene('One unwrap and a global outage', '<p>On 18 November 2025 a large part of the web went down for hours. Cloudflare’s post mortem explained that a database permissions change filled a bot detection feature file with duplicate rows, so it suddenly held more than 200 features. Normal use was about 60. Their new proxy, written in Rust, had room for 200 and called <code>unwrap()</code> on the Result that reported the file was too big. The panic took down the proxy on servers around the world. Rust prevented memory corruption, but it cannot stop a program from choosing to crash. That is a design choice you make each time you write unwrap.</p>')}
<h3>What can be learned from this outage</h3>
<p>The people at Cloudflare are not beginners. The place with the <code>unwrap</code> rested on an assumption: there will never be more than 200. For a long time this was true. Then something changed in a completely different place, in a database, and the assumption was wrong.</p>
<p>Three things are worth taking away. An <code>unwrap</code> is an assumption written down, and assumptions grow old. What comes from a file, even one of your own, is input from outside. And a fallback, for example &ldquo;keep the old file and sound the alarm&rdquo;, would have made a worldwide outage into a note in a log.</p>
<p>Rust behaved correctly here, by the way. It stopped instead of writing past the end of the memory. In C++ the same mistake might have led to something worse and much quieter.</p>
{table(['Method', 'On Ok(v)', 'On Err(e)'], [
    ['<code>unwrap()</code>', 'v', 'Panics with the error'],
    ['<code>expect("msg")</code>', 'v', 'Panics with msg and the error'],
    ['<code>unwrap_or(d)</code>', 'v', 'd'],
    ['<code>unwrap_or_else(|e| ...)</code>', 'v', 'Runs the closure'],
    ['<code>unwrap_or_default()</code>', 'v', 'The type’s default, like 0 or ""'],
    ['<code>ok()</code>', 'Some(v)', 'None'],
])}
<h3>When unwrap is in order</h3>
<p>In a test, because there a crash is precisely the result you want. In a sketch that you throw away in the evening. And if you can prove that it cannot go wrong, for instance because the text is written two lines above. Then take <code>expect</code> and write the reason into it: not &ldquo;failed&rdquo; but &ldquo;the port was checked in line 12&rdquo;. Whoever finds this message at three in the morning will be grateful to you.</p>
''', kw=['unwrap', 'expect', 'unwrap_or', 'unwrap_or_else', 'Cloudflare outage'])

K.lesson('question', 'The ? operator', f'''
<h3>The chain of signatures</h3>
<p>An application goes through three offices. At each one it is either stamped and passed on or it comes back with a reason. If the first office refuses, the second never sees it. And the reason arrives with you, the one who sent it in, not in some folder on the way.</p>
<p>A function with several steps, each of which can fail, is just like this. Written out by hand you would need a <code>match</code> with four lines for each step, always the same: if good, go on, if not, back with it. In Rust this is a single character: <code>?</code>.</p>
{viz('rsq')}
<h3>Following an age through three offices</h3>
<p>With the text &ldquo; 42 &rdquo; all three checks go well: not empty, a number, not older than 130. At the end there is <code>Ok(42)</code>.</p>
<p>Then choose the tip with &ldquo;forty&rdquo;. The first office lets it through, since it is not empty. At the second it ends, and the third is never asked. Use the empty text and it already ends at the first. With 150 it only ends at the last one. Type in something yourself, for example <code>12.5</code>, and say beforehand where it will get stuck.</p>
{run('question')}
<h3>The five outputs</h3>
<p>Read the function <code>read_age</code> once more. Four lines, and three of them end or continue with a question mark. It reads like the good case, from top to bottom. And yet each error is dealt with. The five lines of output show five different ends, each with a reason that you could show to a person.</p>
<p>The part with <code>map_err</code> turns one kind of error into another. The function has promised that its errors are texts, but <code>parse</code> delivers a <code>ParseIntError</code>. So it is translated before the question mark passes it on.</p>
{steps('What <code>expr?</code> does', [
    'Evaluate expr, which gives a Result.',
    'If it is <code>Ok(v)</code>, the whole expression becomes v.',
    'If it is <code>Err(e)</code>, run <code>return Err(From::from(e))</code>.',
    'On an Option it works the same: Some(v) gives v, None returns None.',
])}
{run('qopt')}
<h3>The same with empty boxes</h3>
<p>The question mark also works with <code>Option</code>. <code>text.lines().next()?</code> takes the first line or leaves with <code>None</code>. &ldquo;Hello, world&rdquo; ends in d. The empty text has no first line. And with the third there is a first line, but it is empty and has no last letter, so <code>None</code> as well.</p>
<p>What does not work is mixing. In a function that gives back a <code>Result</code>, you cannot use a question mark on an <code>Option</code>, since there would be no reason to pass on. With <code>ok_or("no first line")</code> you turn an empty box into an error with a reason, and then it fits.</p>
<h3>A whole basket of results</h3>
<p>A common case: you have ten texts and want to turn all of them into numbers. Each one can fail. There are two sensible answers, and you have to choose.</p>
<p>The strict one says: all or nothing. If you collect into <code>Result&lt;Vec&lt;i32&gt;, _&gt;</code>, you either get the complete list or the first error. That is right for an invoice, because an invoice with a missing line is wrong.</p>
<p>The generous one says: take what is good and put the rest aside. With <code>filter_map(|t| t.parse().ok())</code> only the numbers remain. That is right for a search field in which people type in all sorts of things. But then count how many were thrown away, and say so. A list that silently lost 300 of 1,000 lines is a trap.</p>
<p>Both take one line. The difference is not in the code but in the question of what a missing piece means for the people who use the result.</p>
''', kw=['? operator', 'question mark', 'propagate errors', 'early return', 'From'])

K.lesson('mainres', 'main can return Result', f'''
<h3>Reporting at the front door</h3>
<p>If each function passes its errors on, where does it end. At the very top, in <code>main</code>. And <code>main</code> too may give back a <code>Result</code>. Then Rust prints the error and tells the operating system that something went wrong.</p>
{run('mainresult')}
<h3>Two sums</h3>
<p>The first call adds 10, 25 and 7 and gives 42. In the second, &ldquo;oops&rdquo; is in the middle. <code>parse</code> fails, the question mark leaves <code>total</code>, the next one leaves <code>main</code>, and Rust writes <code>Error: ParseIntError {{ kind: InvalidDigit }}</code>. &ldquo;never printed&rdquo; keeps its word.</p>
<p>The return type has <code>Box&lt;dyn Error&gt;</code> in it. Read it as &ldquo;some error or other&rdquo;. This is practical if several different kinds can occur in one function: one from reading the file, one from the number, one of your own. The question mark packs each of them into the same box by itself.</p>
<p>What you do not see on the screen is a number that the program leaves behind when it ends. 0 means that everything is fine, and here it is 1. Other programs read this number. A script that first makes a backup and then deletes the old one looks at precisely this. So it matters that a program that has failed also says so.</p>
{note('Box&lt;dyn Error&gt; accepts any error type through From, so ? can mix ParseIntError, io::Error and your own errors in one function. Libraries usually define their own error enum instead, so callers can match on the cases.', 'exam')}
''', kw=['main Result', 'Box<dyn Error>', 'exit code', 'Termination'])

K.lesson('custom', 'Your own error types', f'''
<h3>The form for complaints</h3>
<p>&ldquo;Something went wrong&rdquo; is of no use to anybody. In a good workshop there is a form for complaints with different reasons, and behind each one a place for what is needed: spare part missing, which one. Customer not reached, when tried. With this somebody can go on working.</p>
<p>For your own programs you make such reasons yourself. An error type is an enum, as in chapter 1.4, with the word error in its name.</p>
{run('custom')}
<h3>The bank with two reasons</h3>
<p><code>BankError</code> knows two cases. If there is too little money, two numbers go with it: how much would be needed and how much is there. If the account is locked, there is nothing more to say.</p>
<p>The first withdrawal of 30 works, and 70 are left. The second of 500 is refused, and the message gives both numbers. The third fails because the account has been locked in the meantime.</p>
<p>The important thing is that the calling program can react differently. With too little money it offers to withdraw the 70. With a locked account it shows a telephone number. If the error were only a text, somebody would have to search the sentence for the word &ldquo;locked&rdquo;, and this breaks as soon as somebody improves the wording.</p>
<p>The block with <code>Display</code> writes the sentence for people. The empty line <code>impl std::error::Error for BankError {{}}</code> says: this is an official error, and the box from the last lesson may take it.</p>
{run('thiserr')}
<h3>Less typing with two packages</h3>
<p><code>thiserror</code> writes the sentences for you. You put them directly above each case, and the rest is generated.</p>
<p><code>anyhow</code> adds an explanation at each level. Look at the last line of the output: &ldquo;could not read the server settings: bad number for port: invalid digit found in string&rdquo;. Read from left to right it goes from the large to the small. What did not work, why, and why that. Without the first part you would have an &ldquo;invalid digit&rdquo; and would search through the entire program for a digit.</p>
{versus('Two popular crates', ['Crate', 'Use it in', 'What it gives'], [
    ['thiserror', 'Libraries', 'A derive that writes Display, Error and From for your error enum'],
    ['anyhow', 'Applications', 'One easy error type, plus .context() to add a sentence at each level'],
], 'A common rule: thiserror for code other people call, anyhow for the main program that just reports errors.')}
<h3>How many cases an error type should have</h3>
<p>You can overdo it. An enum with 40 cases, one for each line that could fail, does not help anyone. Ask yourself what the caller would do differently. If the answer is the same for five cases, then they are one case with a text in it.</p>
<p>For a small program of your own two or three are often enough, or <code>anyhow</code> alone. For a library that strangers use you should take more care, because they cannot look into your head. There a case that you remove later breaks their programs. With <code>#[non_exhaustive]</code> above the enum you can keep the possibility of adding more.</p>
<h3>A second example: the kiosk at the Drava</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Nenad has a kiosk with ice cream and newspapers by the river Drava in Osijek. In the evening a small program is to read the takings of the day from a file that the till writes and send them to the tax adviser.</p>
<p>The first version had 30 lines and nine <code>unwrap</code>. It ran for three weeks. Then one evening there was only a red line on the screen, &ldquo;called Option::unwrap() on a None value&rdquo;, and nobody knew what to do. The next day neither.</p>
<p>A friend goes through the nine places with Nenad and asks the same question each time: what should happen if this goes wrong.</p>
<p>If the file is not there, the till was probably not closed. So the message is &ldquo;please close the till first&rdquo;. That is not a mistake in the program but an instruction. If there is an empty line in it, skip it, the till sometimes does that. If in one line there is no number, then stop and give the line number, as takings must not be guessed. If the internet is missing, try it again three times at intervals, and then put the file in a folder &ldquo;still to be sent&rdquo;. And with one of the nine Nenad says: that really can never happen, the till always writes a heading. There an <code>expect</code> with precisely this sentence stays.</p>
<p>From this an enum with four cases comes about, and at the top a <code>match</code> that has a sentence for each one. The program is now 70 lines long. Half of it deals with things that go wrong, and that is quite a usual share.</p>
<p>Since then the red line has not come any more. The sentence &ldquo;please close the till first&rdquo; comes about twice a month.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Some errors are bugs and stop the program (panic). Others are expected and come back as a Result for you to handle.</p>',
    '<p>Result is Ok(T) or Err(E). unwrap and expect panic on Err. ? returns the error early. main can return Result.</p>',
    '<p>? converts errors with From. Box&lt;dyn Error&gt; holds any error. Custom error enums implement Display and Error. map_err and ok_or turn one kind into another.</p>',
    '<p>thiserror builds library errors with a source chain, anyhow adds context for applications. Panics unwind by default and can be caught at thread boundaries. In no_std, a #[panic_handler] decides what a panic does.</p>')}
<h3>A wrong belief: good programs have no errors</h3>
<p>Beginners often hide errors, because they feel like something embarrassing. They write <code>unwrap_or(0)</code> everywhere, and the program always runs through. But then there is a 0 in the tax return, and nobody knows that it is not a real one.</p>
<p>A plan B is only good if it is right. For the brightness of a display you may take a default value. For an amount of money you may not. In such a case the honest answer is a visible error. A program that says &ldquo;I do not know&rdquo; can be repaired. One that quietly calculates on with something wrong will only be noticed when it is expensive.</p>
<p>Let us estimate it. Suppose each of 200 files a day has a chance of one in a thousand of being damaged. That is one every five days, about 73 in a year. If they are reported, somebody has five minutes of work with each, together about six hours. If they are swallowed, there are 73 wrong days in the books, and finding only one of them afterwards takes longer than six hours.</p>
''', kw=['custom error', 'Display', 'Error trait', 'thiserror', 'anyhow', 'context'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take a program or an app that you use and provoke a harmless error. Switch off the internet, enter a date in the wrong form. Look at the message. Does it say what happened, why, and what you can do now? Those three things are the measure for the messages in your own programs.</p>
{recap([
    '<b>panic!</b> is for bugs. It stops the thread with a message. RUST_BACKTRACE=1 shows the call chain.',
    '<b>Result&lt;T, E&gt;</b> is Ok(T) or Err(E) for failures you expect. Handle it with match or helpers.',
    '<b>unwrap / expect</b> panic on Err. Use them in tests and prototypes, not on input you do not control.',
    '<b>?</b> gives the Ok value or returns the error at once, converting it with From. Works on Option too.',
    '<b>Custom errors</b>: an enum plus Display and Error, or thiserror. anyhow for applications.'],
    'Building abstractions 2.1: packages, crates and modules.')}
{files('Three tasks: parse a list of numbers with ?, a checked withdraw, and turn a missing value into an error.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which is used for errors the program can recover from?', ['panic!', 'Result', 'unreachable!', 'abort'], 1, 'A value.', 'panic is for bugs.')
K.quiz('e', 'What are the variants of Result?', ['Some and None', 'Ok and Err', 'Yes and No', 'Pass and Fail'], 1, 'In the prelude.', 'Option has Some and None.')
K.quiz('e', 'What does <code>unwrap()</code> do on an Err?', ['Returns 0', 'Panics', 'Returns None', 'Retries'], 1, 'Stops the program.', 'expect adds your message.')
K.quiz('m', 'What does ? do when the Result is Err(e)?', ['Panics', 'Returns Err(e) from the current function, converted with From', 'Ignores it', 'Retries'], 1, 'Early return.', 'Ok gives the value.')
K.quiz('m', 'Where can you use ? on a Result?', ['Anywhere', 'Only in a function that returns Result (or a compatible type)', 'Only in main', 'Only in tests'], 1, 'It returns.', 'main may return Result.')
K.quiz('m', 'What does <code>"abc".parse::&lt;i32&gt;()</code> give?', ['Ok(0)', 'Err(ParseIntError { kind: InvalidDigit })', 'A panic', 'None'], 1, 'Letters are not digits.', 'parse returns a Result.')
K.quiz('m', 'Which gives a default instead of panicking?', ['unwrap()', 'expect()', 'unwrap_or(d)', 'panic!()'], 2, 'or.', 'unwrap_or_else takes a closure.')
K.quiz('h', 'If main returns Err, what exit code does the process use?', ['0', '1', '101', '-1'], 1, 'Failure.', 'A panic in main exits with 101.')
K.quiz('h', 'Which crate is usually picked for error types in a library?', ['anyhow', 'thiserror', 'serde', 'tokio'], 1, 'Derive.', 'anyhow suits applications.')
K.quiz('h', 'What does ? on an Option do for None?', ['Panics', 'Returns None from the function', 'Gives 0', 'Does not compile'], 1, 'Same idea.', 'The function must return Option.')
K.quiz('x', 'What caused the Cloudflare outage of 18 November 2025 inside their Rust proxy?', ['A data race', 'An unwrap() on an Err when a feature file exceeded its limit', 'A use after free', 'A compiler bug'], 1, 'A chosen panic.', 'Memory safety does not stop a deliberate crash.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'total(&amp;["10", "25", "7"]) adds the parsed prices. What is the Ok value?', '42', 'Add them.', ['10 + 25 + 7.', 'Every parse is Ok.', eq('Ok(42)')], check=42)
K.calc('e', 'What exit code does a Rust program use after a panic in main?', '101', 'A special code.', ['Rust uses 101 for a panic.', 'Returning Err from main uses 1.', eq('101')], check=101)
K.calc('m', 'read_age is called on " 42 ", "forty", "   ", "300" and "150". How many calls return Ok?', '1', 'Only one is a real age.', ['forty: invalid digit. Empty: empty input.', '300 overflows u8, 150 fails the check.', eq('1 Ok')], check=1)
K.calc('m', 'A u8 holds values 0 to 255. How many three digit numbers (100 to 999) fail to parse as u8?', '744', 'Above 255.', ['256 to 999 overflow.', '999 minus 256 plus 1.', eq('744 numbers')], check=744)
K.calc('h', 'An account has 100. withdraw(30) succeeds, then withdraw(500) fails. What is the balance?', '70', 'Failures change nothing.', ['100 minus 30 = 70.', 'The Err path returns before subtracting.', eq('70')], check=70)
K.calc('h', 'sum_all(&amp;["5", "x", "7"]) stops at the first bad part. How many parse calls run before it returns?', '2', '? returns at once.', ['"5" parses fine.', '"x" fails and ? returns, so "7" is never parsed.', eq('2 parse calls')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sum', 'e', 'Add numbers from text with ?',
         '<p>Write <code>sum_all(parts: &amp;[&amp;str]) -&gt; Result&lt;i32, std::num::ParseIntError&gt;</code> that parses each part and returns the sum. Use ? so the first bad part returns its error.</p>',
         '''
fn sum_all(parts: &[&str]) -> Result<i32, std::num::ParseIntError> {
    todo!()
}
''', [('sum_all(&["1", "2", "3"])', 'Ok(6)'), ('sum_all(&[])', 'Ok(0)'), ('sum_all(&["1", "x"]).is_err()', 'true')],
         '''
fn sum_all(parts: &[&str]) -> Result<i32, std::num::ParseIntError> {
    let mut total = 0;
    for p in parts {
        total += p.trim().parse::<i32>()?;
    }
    Ok(total)
}
''', 'Inside the loop: <code>total += p.parse::&lt;i32&gt;()?</code>.', '<p>The ? stops at the first bad part. Collecting into Result&lt;Vec&lt;_&gt;, _&gt; is another neat way.</p>')
K.assign('withdraw', 'm', 'A checked withdraw',
         '<p>Write <code>withdraw(balance: u32, amount: u32) -&gt; Result&lt;u32, String&gt;</code>. Return Err("amount must be more than 0") for 0, Err("not enough money") if amount is bigger than balance, else Ok(new balance).</p>',
         '''
fn withdraw(balance: u32, amount: u32) -> Result<u32, String> {
    todo!()
}
''', [('withdraw(100, 30)', 'Ok(70)'), ('withdraw(10, 50)', 'Err("not enough money")'), ('withdraw(10, 0)', 'Err("amount must be more than 0")')],
         '''
fn withdraw(balance: u32, amount: u32) -> Result<u32, String> {
    if amount == 0 {
        return Err(String::from("amount must be more than 0"));
    }
    if amount > balance {
        return Err(String::from("not enough money"));
    }
    Ok(balance - amount)
}
''', 'Check the zero case first, then the balance.', '<p>u32 cannot go negative, so checking before subtracting also avoids an overflow panic.</p>')
K.assign('find', 'h', 'Missing value to error',
         '<p>Write <code>price_of(item: &amp;str) -&gt; Result&lt;u32, String&gt;</code> that looks up the item in the given list. If it is missing, return Err("no price for ITEM") with the item name. Use <code>find</code> and <code>ok_or_else</code>.</p>',
         '''
const PRICES: [(&str, u32); 3] = [("tea", 20), ("coffee", 35), ("cake", 60)];

fn price_of(item: &str) -> Result<u32, String> {
    todo!()
}
''', [('price_of("coffee")', 'Ok(35)'), ('price_of("juice")', 'Err("no price for juice")')],
         '''
const PRICES: [(&str, u32); 3] = [("tea", 20), ("coffee", 35), ("cake", 60)];

fn price_of(item: &str) -> Result<u32, String> {
    PRICES
        .iter()
        .find(|(name, _)| *name == item)
        .map(|(_, p)| *p)
        .ok_or_else(|| format!("no price for {item}"))
}
''', 'find gives an Option. ok_or_else turns None into an Err.', '<p>ok_or_else builds the message only when it is needed, unlike ok_or which builds it every time.</p>')

K.must('panic vs Result', 'panic! for bugs, Result for expected failures. Rust has no exceptions.')
K.must('Result', 'Ok(T) or Err(E). Handle with match, if let, ?, map_err, unwrap_or.')
K.must('unwrap and expect', 'Panic on Err. Fine in tests and prototypes, risky on real input.')
K.must('?', 'Gives the Ok value or returns the error early, converting it with From. Works on Option too.')
K.must('Error types', 'Box&lt;dyn Error&gt; for any error. Custom enums with Display and Error, or thiserror. anyhow for apps.')

T = K.topic(
    slug='rs-errors', topic='rs-errors', step=(3, 'Collections and errors', 'rs-o3', 'Lists, text, maps, and handling things that go wrong.', 'Beginner'),
    title='Error handling: panic and Result', short='Errors', badge='1.6', minutes=60,
    lead='When to panic and when to return a Result, unwrap and expect, the ? operator, main returning Result, custom error types, and the thiserror and anyhow crates.',
    desc='Rust error handling, panic!, RUST_BACKTRACE, Result Ok Err, unwrap, expect, unwrap_or, ? operator, propagating errors, From, Box dyn Error, main returns Result, custom error enum, Display, std::error::Error, thiserror, anyhow, context, Cloudflare outage unwrap',
    summary='panic, Result, unwrap, the ? operator and custom errors.',
    keywords=['Result', 'panic', '?', 'unwrap', 'thiserror', 'anyhow'],
    recap='<p>Bugs panic, expected failures return a Result. The ? operator passes errors up in one character, and custom error types tell callers exactly what went wrong.</p>',
    added='2026-12-03')
