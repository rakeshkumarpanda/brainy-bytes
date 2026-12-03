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
{talk('Rust splits problems into two groups. Some are bugs that should never happen, like reading item 99 of a three item list. For those, the program stops with a panic, prints a message and the line, and cleans up. Others are normal things that can go wrong, like a missing file or a user typing letters where a number was expected. For those, functions return a Result, and the caller decides what to do. Rust has no exceptions.')}
{run('panic')}
{table(['', 'panic!', 'Result&lt;T, E&gt;'], [
    ['Meaning', 'A bug, a broken promise in the code', 'An expected failure the caller can handle'],
    ['Examples', 'Index out of bounds, unwrap on Err, overflow in debug', 'File not found, bad input, network down'],
    ['What happens', 'The thread stops and unwinds (or the process aborts)', 'A value is returned, nothing stops'],
    ['Visible in the type?', 'No', 'Yes, the signature says it can fail'],
])}
{note('Set RUST_BACKTRACE=1 to see the chain of function calls that led to a panic. In Cargo.toml, <code>panic = "abort"</code> under a profile stops the process at once instead of unwinding, which makes the binary smaller.', 'tip')}
''', kw=['panic!', 'unrecoverable', 'recoverable', 'RUST_BACKTRACE', 'unwinding', 'abort'])

K.lesson('result', 'Result: Ok or Err', f'''
{talk('Result is an enum with two variants, like Option. Ok holds the value when things worked. Err holds information about what went wrong. Opening a file returns a Result. Parsing text into a number returns a Result. You handle it with match, just like Option, and you can look inside the error to react differently, for example creating the file only when it was not found.')}
{run('result')}
{wwh('<code>enum Result&lt;T, E&gt; {{ Ok(T), Err(E) }}</code>, in the prelude like Option.',
     'Failure becomes a normal value in the type, so no caller can forget that a call may fail. The compiler warns about an unused Result.',
     'Handle it with match, if let, the ? operator, or helpers such as map_err, unwrap_or, unwrap_or_else and ok().')}
''', kw=['Result', 'Ok', 'Err', 'ErrorKind', 'File::open', 'parse'])

K.lesson('unwrap', 'unwrap, expect and safe defaults', f'''
{talk('unwrap says: I am sure this is Ok, give me the value, and panic if I am wrong. expect is the same but lets you write the panic message, which helps whoever reads the crash report. They are fine in tests, examples and quick scripts. In real programs, prefer to return the error with question mark, or use a default with unwrap or.')}
{run('unwrap')}
{scene('One unwrap and a global outage', '<p>On 18 November 2025 a large part of the web went down for hours. Cloudflare’s post mortem explained that a database permissions change filled a bot detection feature file with duplicate rows, so it suddenly held more than 200 features. Normal use was about 60. Their new proxy, written in Rust, had room for 200 and called <code>unwrap()</code> on the Result that reported the file was too big. The panic took down the proxy on servers around the world. Rust prevented memory corruption, but it cannot stop a program from choosing to crash. That is a design choice you make each time you write unwrap.</p>')}
{table(['Method', 'On Ok(v)', 'On Err(e)'], [
    ['<code>unwrap()</code>', 'v', 'Panics with the error'],
    ['<code>expect("msg")</code>', 'v', 'Panics with msg and the error'],
    ['<code>unwrap_or(d)</code>', 'v', 'd'],
    ['<code>unwrap_or_else(|e| ...)</code>', 'v', 'Runs the closure'],
    ['<code>unwrap_or_default()</code>', 'v', 'The type’s default, like 0 or ""'],
    ['<code>ok()</code>', 'Some(v)', 'None'],
])}
''', kw=['unwrap', 'expect', 'unwrap_or', 'unwrap_or_else', 'Cloudflare outage'])

K.lesson('question', 'The ? operator', f'''
{talk('Writing a match after every call that can fail gets long. The question mark operator does it for you. Put it after a Result. If the Result is Ok, it gives you the value and the function goes on. If it is Err, the function returns that error right away. It also converts the error type with the From trait when needed. You can only use question mark inside a function that itself returns a Result or an Option.')}
{viz('rsq')}
{run('question')}
{steps('What <code>expr?</code> does', [
    'Evaluate expr, which gives a Result.',
    'If it is <code>Ok(v)</code>, the whole expression becomes v.',
    'If it is <code>Err(e)</code>, run <code>return Err(From::from(e))</code>.',
    'On an Option it works the same: Some(v) gives v, None returns None.',
])}
{run('qopt')}
''', kw=['? operator', 'question mark', 'propagate errors', 'early return', 'From'])

K.lesson('mainres', 'main can return Result', f'''
{talk('main itself can return a Result. Then you can use question mark directly in main. If main returns an Err, Rust prints the error with debug formatting and the program exits with code 1, which scripts and CI systems treat as a failure. Box of dyn Error means any kind of error, which is handy in main and in small programs.')}
{run('mainresult')}
{note('Box&lt;dyn Error&gt; accepts any error type through From, so ? can mix ParseIntError, io::Error and your own errors in one function. Libraries usually define their own error enum instead, so callers can match on the cases.', 'exam')}
''', kw=['main Result', 'Box<dyn Error>', 'exit code', 'Termination'])

K.lesson('custom', 'Your own error types', f'''
{talk('For a library or a bigger program, make an enum with one variant per kind of failure. Implement Display so it prints a friendly message, and the Error trait so it works with the rest of the ecosystem. Then callers can match on exactly what went wrong, like a bank that says not enough money differently from account locked.')}
{run('custom')}
{run('thiserr')}
{versus('Two popular crates', ['Crate', 'Use it in', 'What it gives'], [
    ['thiserror', 'Libraries', 'A derive that writes Display, Error and From for your error enum'],
    ['anyhow', 'Applications', 'One easy error type, plus .context() to add a sentence at each level'],
], 'A common rule: thiserror for code other people call, anyhow for the main program that just reports errors.')}
{ladder(
    '<p>Some errors are bugs and stop the program (panic). Others are expected and come back as a Result for you to handle.</p>',
    '<p>Result is Ok(T) or Err(E). unwrap and expect panic on Err. ? returns the error early. main can return Result.</p>',
    '<p>? converts errors with From. Box&lt;dyn Error&gt; holds any error. Custom error enums implement Display and Error. map_err and ok_or turn one kind into another.</p>',
    '<p>thiserror builds library errors with a source chain, anyhow adds context for applications. Panics unwind by default and can be caught at thread boundaries. In no_std, a #[panic_handler] decides what a panic does.</p>')}
''', kw=['custom error', 'Display', 'Error trait', 'thiserror', 'anyhow', 'context'])

K.lesson('recap', 'Chapter summary', f'''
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
