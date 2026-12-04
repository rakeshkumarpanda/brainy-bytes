# Real world Rust 4.1: command line tools. Follows The Rust Programming Language chapter 12 (the minigrep project:
# std::env::args, reading files, separating logic into lib, errors to stderr with eprintln!, case insensitive search
# from an environment variable), the Command Line Applications in Rust book (clap, exit codes, BufReader for big
# files, testing CLIs), the clap 4 derive tutorial (Parser, #[arg(short, long, default_value_t)], automatic --help
# and --version), and std::process::ExitCode. Real tools named: ripgrep (VS Code's search box runs it), fd, bat,
# Ruff and uv for Python. Outputs below are real runs with rustc 1.100.1 and clap 4.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-cli')
K = RKit()
CLAP = {'clap': '{ version = "4", features = ["derive"] }'}

K.code('args', r'''
use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    println!("{} words were typed after the program name", args.len() - 1);
    for (i, a) in args.iter().enumerate().skip(1) {
        println!("  args[{i}] = {a}");
    }
    let file = args.get(1).map(String::as_str).unwrap_or("(none)");
    let loud = args.iter().any(|a| a == "--loud");
    println!("file: {file}, loud: {loud}");
}
''', args=['notes.txt', '--loud'], trace=False)

K.code('clap', r'''
use clap::Parser;

/// Greets someone a few times
#[derive(Parser, Debug)]
#[command(version, about)]
struct Cli {
    /// Who to greet
    name: String,

    /// How many times
    #[arg(short, long, default_value_t = 1)]
    times: u8,

    /// Use capital letters
    #[arg(long)]
    shout: bool,
}

fn main() {
    let cli = Cli::parse();          // reads env::args, checks types, prints help or errors
    for _ in 0..cli.times {
        let text = format!("Hello, {}!", cli.name);
        println!("{}", if cli.shout { text.to_uppercase() } else { text });
    }
}
''', deps=CLAP, args=['Asha', '--times', '2', '--shout'])

K.code('claphelp', r'''
use clap::Parser;

/// Greets someone a few times
#[derive(Parser, Debug)]
#[command(version, about)]
struct Cli {
    /// Who to greet
    name: String,

    /// How many times
    #[arg(short, long, default_value_t = 1)]
    times: u8,

    /// Use capital letters
    #[arg(long)]
    shout: bool,
}

fn main() {
    let cli = Cli::parse();
    println!("{cli:?}");
}
''', deps=CLAP, args=['--help'])

K.code('clapbad', r'''
use clap::Parser;

/// Greets someone a few times
#[derive(Parser, Debug)]
struct Cli {
    /// Who to greet
    name: String,

    /// How many times
    #[arg(short, long, default_value_t = 1)]
    times: u8,
}

fn main() {
    let cli = Cli::parse();
    println!("{cli:?}");
}
''', deps=CLAP, args=['Asha', '--times', 'many'], panic=True)

K.code('files', r'''
use std::fs;
use std::io::{BufRead, BufReader};

fn main() -> std::io::Result<()> {
    fs::write("poem.txt", "Roses are red\nViolets are blue\nRust is fast\nAnd safe too\n")?;
    let text = fs::read_to_string("poem.txt")?;           // small files: read it all
    println!("{} bytes, {} lines", text.len(), text.lines().count());

    let file = fs::File::open("poem.txt")?;               // big files: one line at a time
    for (n, line) in BufReader::new(file).lines().enumerate() {
        let line = line?;
        if line.contains("are") {
            println!("line {}: {line}", n + 1);
        }
    }
    match fs::read_to_string("missing.txt") {
        Ok(_) => println!("found it"),
        Err(e) => println!("could not read missing.txt: {e}"),
    }
    Ok(())
}
''', trace=False)

K.code('minigrep', r'''
use std::env;
use std::io::{self, BufRead};

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let ignore_case = args.iter().any(|a| a == "-i");
    let query = args.iter().find(|a| !a.starts_with('-')).expect("give a word to search for");
    let needle = if ignore_case { query.to_lowercase() } else { query.clone() };
    let mut found = 0;
    for line in io::stdin().lock().lines() {     // read whatever is piped in
        let line = line.unwrap();
        let hay = if ignore_case { line.to_lowercase() } else { line.clone() };
        if hay.contains(&needle) {
            println!("{line}");
            found += 1;
        }
    }
    eprintln!("{found} matching lines");         // counts go to stderr, results to stdout
}
''', args=['-i', 'rust'], stdin='Rust is fast\nGo is simple\nI trust rust\nPython is friendly\n', trace=False)

K.code('exitcode', r'''
use std::fs;
use std::process::ExitCode;

fn main() -> ExitCode {
    match fs::read_to_string("settings.toml") {
        Ok(text) => {
            println!("loaded {} bytes", text.len());
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: cannot open settings.toml: {e}");
            ExitCode::from(2)               // scripts and CI can check this number
        }
    }
}
''', panic=True, trace=False)

K.lesson('why', 'Why Rust is great for command line tools', f'''
{talk('A command line tool is a program you run by typing its name in a terminal, like git or ls. Rust has become a favourite for these. A Rust tool is one small file with no runtime to install, it starts instantly, and it is very fast. When you search a whole project in VS Code, the search box is running ripgrep, a Rust tool, behind the scenes. Python developers now use Ruff and uv, both written in Rust, because they are often ten to a hundred times faster than older tools.')}
{stack([
    ['ripgrep (rg)', 'Searches text in files, very fast', 'Instead of grep for code'],
    ['fd', 'Finds files by name', 'Instead of find'],
    ['bat', 'Shows files with colours and line numbers', 'Instead of cat'],
    ['Ruff and uv', 'Python linter and package manager', 'Speeding up Python projects'],
    ['clap', 'The crate that parses arguments', 'Almost every Rust CLI'],
])}
{run('args')}
{note('args[0] is the program’s own path, so the words you typed start at index 1. That is why the example uses skip(1).', 'tip')}
''', kw=['command line', 'CLI', 'env::args', 'ripgrep', 'terminal', 'arguments'])

K.lesson('clap', 'Parsing arguments with clap', f'''
{talk('Parsing arguments by hand gets messy fast: short and long names, default values, numbers that must be numbers, a help page. The clap crate does all of it. You describe the arguments as a struct, derive Parser, and call parse. Doc comments become the help text. If the user types something wrong, clap prints a clear error and exits for you.')}
{setup('a clap project', [
    ('Create it', '<code>cargo new greet</code> then <code>cd greet</code>'),
    ('Add clap', '<code>cargo add clap --features derive</code>'),
    ('Run with arguments', 'Everything after <code>--</code> goes to your program: <code>cargo run -- Asha --times 2 --shout</code>'),
    ('Install it', '<code>cargo install --path .</code> puts <code>greet</code> on your PATH so you can run it from anywhere'),
])}
{run('clap')}
{run('claphelp')}
{run('clapbad')}
{viz('rsargs')}
''', kw=['clap', 'Parser', 'derive', '#[arg]', '--help', 'default_value_t', 'cargo install'])

K.lesson('io', 'Files, stdin and pipes', f'''
{talk('Most tools read text, change it, and write text. For a small file, read to string loads it all at once. For a big log file of many gigabytes, read it one line at a time with a BufReader, so memory stays small. Tools also read standard input, which lets you join programs with a pipe, like cat file then pipe into your tool. Results go to standard output, while messages and counts go to standard error, so piping the results into another tool stays clean.')}
{run('files')}
{run('minigrep')}
{term(['$ cat notes.txt | minigrep -i rust > found.txt', '2 matching lines', '$ cat found.txt', 'Rust is fast', 'I trust rust'], 'Using it with pipes')}
{table(['Stream', 'Rust', 'Used for'], [
    ['Standard input', '<code>io::stdin().lock().lines()</code>', 'Data piped in'],
    ['Standard output', '<code>println!</code>', 'Results'],
    ['Standard error', '<code>eprintln!</code>', 'Errors, progress, counts'],
])}
''', kw=['fs::read_to_string', 'BufReader', 'lines', 'stdin', 'stdout', 'stderr', 'eprintln!', 'pipe', 'minigrep'])

K.lesson('exit', 'Exit codes and good manners', f'''
{talk('When a program ends it hands a number back to whoever started it. 0 means success, anything else means something went wrong. Scripts, CI pipelines and the shell check this number. Returning ExitCode from main lets you pick it cleanly. Good tools also print errors to stderr, explain what to do next, and never panic on bad user input.')}
{run('exitcode')}
{term(['$ ./myapp', 'error: cannot open settings.toml: No such file or directory (os error 2)', '$ echo $?', '2'], 'Checking the exit code in a shell')}
{table(['Habit', 'Why'], [
    ['Errors to stderr, results to stdout', 'Pipes stay clean'],
    ['A non zero exit code on failure', 'Scripts and CI can react'],
    ['--help and --version', 'clap gives them for free'],
    ['Read big files line by line', 'Memory stays small'],
    ['Respect NO_COLOR and pipes', 'Turn colours off when output is not a terminal'],
])}
{lab('build your own wc', '<p>Make a project with <code>cargo new mywc</code>. Read a file name with clap, count lines, words and bytes, and print them like <code>4 13 61 poem.txt</code>. Compare with the real <code>wc</code> command on Linux or macOS. Then let it read from stdin when no file is given.</p>')}
{ladder(
    '<p>env::args gives the typed words. println! writes results.</p>',
    '<p>clap turns a struct into a full argument parser with help. read_to_string and BufReader read files.</p>',
    '<p>Read stdin to work in pipes, send errors to stderr, return an ExitCode.</p>',
    '<p>Split the logic into a library crate and test it, use anyhow for errors, indicatif for progress bars, and assert_cmd to test the finished binary.</p>')}
''', kw=['ExitCode', 'exit code', 'stderr', 'NO_COLOR', 'wc', 'assert_cmd', 'indicatif'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>env::args</b> holds the typed words, args[0] is the program itself.',
    '<b>clap</b> with derive(Parser) gives parsing, types, defaults, help and errors.',
    '<b>read_to_string</b> for small files, <b>BufReader</b> lines for big ones.',
    'Read <b>stdin</b>, results to <b>stdout</b>, messages to <b>stderr</b>.',
    'Return an <b>ExitCode</b>: 0 for success, anything else for failure.'],
    'Real world Rust 4.2: serde, JSON and config files.')}
{files('Three tasks: find an option value, a small grep, and your own wc.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is in args[0]?', ['The first word you typed', 'The program’s own path', 'Nothing', 'The current folder'], 1, 'Program.', 'Your words start at 1.')
K.quiz('e', 'Which crate is the usual choice for parsing arguments?', ['serde', 'clap', 'tokio', 'rand'], 1, 'clap.', 'With derive(Parser).')
K.quiz('e', 'Where should error messages go?', ['stdout', 'stderr', 'A file only', 'Nowhere'], 1, 'stderr.', 'Use eprintln!.')
K.quiz('m', 'What does an exit code of 0 mean?', ['Failure', 'Success', 'Crash', 'Timeout'], 1, 'Success.', 'Anything else signals a problem.')
K.quiz('m', 'How do you pass arguments through cargo run?', ['cargo run Asha', 'cargo run -- Asha', 'cargo Asha', 'cargo run --args Asha'], 1, 'Double dash.', 'Everything after -- goes to your program.')
K.quiz('m', 'Why use BufReader for a 5 GB log?', ['It is shorter', 'It reads a line at a time, so memory stays small', 'It is the only way', 'It sorts lines'], 1, 'Memory.', 'read_to_string would load all 5 GB.')
K.quiz('m', 'In clap derive, what becomes the help text of an argument?', ['Its name', 'The doc comment above it', 'Nothing', 'The type'], 1, 'Doc comment.', 'Three slashes.')
K.quiz('h', 'What does clap do when --times gets the word many for a u8?', ['Uses 0', 'Prints an error saying the value is invalid and exits with a non zero code', 'Panics with a backtrace', 'Ignores it'], 1, 'A clear error.', 'Exit code 2.')
K.quiz('h', 'Why print counts with eprintln! in minigrep?', ['It is faster', 'So piping the results into a file keeps only the matching lines', 'It adds colour', 'No reason'], 1, 'Clean pipes.', 'stderr is not piped by |.')
K.quiz('h', 'Which crate tests a finished binary by running it?', ['assert_cmd', 'serde', 'rayon', 'syn'], 0, 'assert_cmd.', 'It checks output and exit code.')
K.quiz('x', 'Which search tool runs behind the VS Code search box?', ['grep', 'ripgrep', 'ack', 'find'], 1, 'ripgrep.', 'Written in Rust.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'You run <code>greet Asha --times 2 --shout</code>. How many words after the program name?', '4', 'Count them.', ['Asha, --times, 2, --shout.', 'args.len() would be 5.', eq('4')], check=4)
K.calc('e', 'The poem file has 4 lines. Each ends with a newline. How many newline bytes?', '4', 'One per line.', ['Each line ends with one newline byte.', '4 lines.', eq('4')], check=4)
K.calc('m', 'minigrep -i rust over 4 lines finds lines 1 and 3. How many lines are printed to stdout?', '2', 'Matches only.', ['The count goes to stderr.', 'Two matching lines.', eq('2')], check=2)
K.calc('m', 'A u8 option can hold values 0 to what?', '255', '8 bits.', ['2 to the power 8 = 256 values.', 'Starting at 0.', eq('255')], check=255)
K.calc('h', 'A 6 GB log read with read_to_string needs at least how many GB of memory for the text?', '6', 'All of it.', ['The whole file becomes one String.', 'BufReader needs only a small buffer.', eq('6 GB')], check=6)
K.calc('h', 'BufReader’s default buffer is 8 KiB. How many bytes is that?', '8192', '1 KiB = 1024 bytes.', ['8 × 1024.', 'A fixed small buffer.', eq('8192 bytes')], check=8192)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('option', 'e', 'Find an option value',
         '<p>Write <code>get_option(args: &amp;[&amp;str], key: &amp;str) -&gt; Option&lt;String&gt;</code>. For key "times" it looks for the word <code>--times</code> and returns the word after it. Return None if the option or its value is missing.</p>',
         '''
fn get_option(args: &[&str], key: &str) -> Option<String> {
    todo!()
}
''', [('get_option(&["Asha", "--times", "3"], "times")', 'Some("3")'), ('get_option(&["Asha"], "times")', 'None'), ('get_option(&["--times"], "times")', 'None')],
         '''
fn get_option(args: &[&str], key: &str) -> Option<String> {
    let flag = format!("--{key}");
    let pos = args.iter().position(|a| *a == flag)?;
    args.get(pos + 1).map(|v| v.to_string())
}
''', 'Build "--key" with format!, find its position, then get(pos + 1).', '<p>get returns None when the value is missing, and ? passes the None from position straight out.</p>')
K.assign('grep', 'm', 'A small grep',
         '<p>Write <code>grep(text: &amp;str, query: &amp;str, ignore_case: bool) -&gt; Vec&lt;(usize, String)&gt;</code> that returns every matching line with its line number, counting from 1.</p>',
         '''
fn grep(text: &str, query: &str, ignore_case: bool) -> Vec<(usize, String)> {
    todo!()
}
''', [('grep("Rust\\ngo\\nrusty", "rust", true)', '[(1, "Rust"), (3, "rusty")]'), ('grep("Rust\\ngo\\nrusty", "rust", false)', '[(3, "rusty")]'), ('grep("", "x", true)', '[]')],
         '''
fn grep(text: &str, query: &str, ignore_case: bool) -> Vec<(usize, String)> {
    let q = if ignore_case { query.to_lowercase() } else { query.to_string() };
    text.lines()
        .enumerate()
        .filter(|(_, line)| {
            if ignore_case { line.to_lowercase().contains(&q) } else { line.contains(&q) }
        })
        .map(|(i, line)| (i + 1, line.to_string()))
        .collect()
}
''', 'lines, enumerate, filter on contains, then map i to i + 1.', '<p>Lowercasing both sides is the simple way to ignore case. ripgrep uses smarter Unicode aware matching.</p>')
K.assign('wc', 'h', 'Your own wc',
         '<p>Write <code>wc(text: &amp;str) -&gt; (usize, usize, usize)</code> returning lines, words and bytes, like the Unix wc command. Lines are counted as the number of newline characters.</p>',
         '''
fn wc(text: &str) -> (usize, usize, usize) {
    todo!()
}
''', [('wc("Roses are red\\nViolets are blue\\n")', '(2, 6, 31)'), ('wc("")', '(0, 0, 0)'), ('wc("no newline")', '(0, 2, 10)')],
         '''
fn wc(text: &str) -> (usize, usize, usize) {
    let lines = text.bytes().filter(|&b| b == b'\\n').count();
    let words = text.split_whitespace().count();
    (lines, words, text.len())
}
''', 'Count newline bytes, use split_whitespace for words, and len for bytes.', '<p>len counts bytes, not characters, which is exactly what wc -c reports. For characters use chars().count().</p>')

K.must('Arguments', 'env::args, with args[0] the program. clap derive(Parser) for real tools.')
K.must('Files', 'read_to_string for small files, BufReader lines for big ones. Handle the io::Error.')
K.must('Streams', 'stdin for piped input, stdout for results, stderr (eprintln!) for messages.')
K.must('Exit codes', 'Return ExitCode. 0 is success, anything else is failure.')
K.must('Install', 'cargo run -- args to test, cargo install --path . to put it on your PATH.')

T = K.topic(
    slug='rs-cli', topic='rs-cli', step=(1, 'Tools and data', 'rs-r1', 'Command line programs, files and data formats.', 'Advanced'),
    title='Command line tools', short='CLI tools', badge='4.1', minutes=55,
    lead='Build real command line tools: read arguments by hand and with clap, read files and stdin, write to stdout and stderr, and return proper exit codes.',
    desc='Rust command line, CLI, env::args, clap, derive Parser, --help, files, read_to_string, BufReader, stdin, stdout, stderr, eprintln!, pipes, ExitCode, cargo install, ripgrep, minigrep, wc',
    summary='Arguments, clap, files, pipes and exit codes.',
    keywords=['CLI', 'clap', 'args', 'stdin', 'ExitCode', 'files'],
    recap='<p>Rust tools read arguments with clap, read files and stdin line by line, keep results and messages on separate streams, and report success with exit codes.</p>',
    added='2026-12-03')
