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
<h3>The tool that fits in your trouser pocket</h3>
<p>In a workshop there is a large machine that can do everything, and there is a pocket knife. The machine has to be switched on, it has a manual, and it stands in one place. The knife you take out of your pocket, you cut the string, and put it back again. For a surprising number of things in a day you need the knife.</p>
<p>Command line tools are pocket knives. There is no window, no menu, and they start in the time that it takes to blink. You type a word, it does one thing, and it is finished. And since they all speak the same simple language, namely text, you can put them together with each other.</p>
<p>Rust is especially well suited for this, for three reasons. A finished program is one single file that you can give to somebody, and they do not have to install anything else for it. It starts in about a thousandth of a second, while some other languages first need a tenth to wake up. And it is fast when it has to read a lot.</p>
{stack([
    ['ripgrep (rg)', 'Searches text in files, very fast', 'Instead of grep for code'],
    ['fd', 'Finds files by name', 'Instead of find'],
    ['bat', 'Shows files with colours and line numbers', 'Instead of cat'],
    ['Ruff and uv', 'Python linter and package manager', 'Speeding up Python projects'],
    ['clap', 'The crate that parses arguments', 'Almost every Rust CLI'],
])}
<h3>What a word costs to start</h3>
<p>A tenth of a second does not sound like much. But such tools are often called from a script, for every file once. With 3,000 files a tenth each means five minutes, just for waking up. A thousandth each means three seconds. This is why several well known helpers around Python and JavaScript have been rewritten in Rust in the last few years.</p>
{run('args')}
<h3>What the program gets to see</h3>
<p>If somebody types <code>myprog notes.txt --loud</code>, the operating system cuts this line at the spaces and hands your program a list of texts. That is all. Whether <code>--loud</code> is a switch and <code>notes.txt</code> a file is a matter of agreement between people.</p>
<p>In the output there are two words, with the numbers 1 and 2. Under the number 0 stands the program itself. Then the program looks: is there something at the first place, yes, that is the file. Is there a <code>--loud</code> somewhere, yes.</p>
{note('args[0] is the program’s own path, so the words you typed start at index 1. That is why the example uses skip(1).', 'tip')}
<h3>Where this stops being pleasant</h3>
<p>With two words this is still quite nice. Now somebody types <code>--loud</code> first and the file after it, and suddenly the file is called &ldquo;--loud&rdquo;. Then there is to be a number, and somebody types &ldquo;three&rdquo;. Then somebody asks for help with <code>--help</code>. Each of these cases is a few lines, and all of them have been written by thousands of people before you. This is why there is a package for it.</p>
<h3>The words, the switches and what is missing</h3>
<p>Three names help when you read instructions. A plain word such as <code>notes.txt</code> is called an argument or a positional, because its place decides what it means. Something with dashes is an option. If it needs a value, as in <code>--times 2</code>, the value follows. If it does not need one, as in <code>--loud</code>, it is called a flag.</p>
<p>A short form has one dash and one letter, the long one has two dashes and a word. Short ones can be glued together: <code>-la</code> is the same as <code>-l -a</code>. And a pair of dashes on its own, <code>--</code>, says: from here on there are only plain words, even if one of them begins with a dash. You need this when a file is really called <code>-old.txt</code>.</p>
<p>If you keep to these habits, people can use your tool without reading anything, since it behaves like the other fifty that they know.</p>
''', kw=['command line', 'CLI', 'env::args', 'ripgrep', 'terminal', 'arguments'])

K.lesson('clap', 'Parsing arguments with clap', f'''
<h3>The form instead of the note</h3>
<p>You can take orders on a scrap of paper. Or you print a form with boxes: name, number, a cross for &ldquo;gift wrapping&rdquo;. Whoever fills it in can hardly do anything wrong, and if a box is empty, it is noticed at the counter and not in the kitchen.</p>
<p>With <code>clap</code> you describe the form as a struct. The boxes are the inputs, their types say what may be in them, and the comments become the help text.</p>
{setup('a clap project', [
    ('Create it', '<code>cargo new greet</code> then <code>cd greet</code>'),
    ('Add clap', '<code>cargo add clap --features derive</code>'),
    ('Run with arguments', 'Everything after <code>--</code> goes to your program: <code>cargo run -- Asha --times 2 --shout</code>'),
    ('Install it', '<code>cargo install --path .</code> puts <code>greet</code> on your PATH so you can run it from anywhere'),
])}
{run('clap')}
<h3>Three boxes, three kinds</h3>
<p><code>name</code> has nothing written above it. So it is required and has no switch in front of it, it simply stands there. <code>times</code> has <code>short, long</code>, so it can be given as <code>-t 2</code> or <code>--times 2</code>, and if it is missing, it is 1. <code>shout</code> is a <code>bool</code>, so it is a mere switch: there or not there.</p>
<p>The program itself then has three lines. It no longer deals with texts but with a finished struct in which <code>times</code> is a number between 0 and 255. If something was wrong, the program has not even got this far.</p>
{run('claphelp')}
<h3>The help that never goes out of date</h3>
<p>Nobody wrote this text. The sentence at the top comes from the comment above the struct, the explanations from the comments above the boxes, and the <code>[default: 1]</code> from the attribute. If you add a box, it is in the help. With tools in which somebody maintains the help by hand, at some point something is missing. Usually it is precisely what you are looking for.</p>
{run('clapbad')}
<h3>A good error message</h3>
<p>&ldquo;many&rdquo; is not a number. The message says which value, at which switch and why. Then it says how to get further. The program ends with the code 2, and what that means you will see further down.</p>
<p>You can go further here. If a number may only be between 1 and 10, write <code>value_parser = clap::value_parser!(u8).range(1..=10)</code>. If only three words are allowed, make an enum out of it with <code>#[derive(ValueEnum)]</code>. Then the help lists them, and with a typing mistake clap suggests the word that was probably meant.</p>
{viz('rsargs')}
<h3>Trying it out in the animation</h3>
<p>Type a command and look at how it is cut up. Take the example with the quotation marks, <code>greet "Asha Rao" -t 3</code>. The quotation marks hold the two words together, and the name arrives as one piece. Leave them out, and suddenly there is one word too many, and the form comes back.</p>
<p>It is not Rust that does this, by the way, but the shell in which you are typing. The same goes for the star: if you write <code>*.txt</code>, your program sees the list of files, not the star.</p>
<h3>Tools with several commands</h3>
<p><code>git commit</code>, <code>git push</code>, <code>cargo build</code>, <code>cargo test</code>: many tools have a second word that says what is to be done. In <code>clap</code> this is an enum, one variant for each command, and each can have its own boxes. You then do a <code>match</code> on it, and the compiler makes sure that no command is forgotten. As soon as your tool does two different things, this is tidier than five switches that exclude each other.</p>
''', kw=['clap', 'Parser', 'derive', '#[arg]', '--help', 'default_value_t', 'cargo install'])

K.lesson('io', 'Files, stdin and pipes', f'''
<h3>The kitchen with a hatch on each side</h3>
<p>A good station in a canteen kitchen has two hatches. Through the left one the plates come in, through the right one they go out. The person inside does not know who is standing at the left and who is waiting on the right. That is why one can put the stations in a row in any order.</p>
{run('files')}
<h3>Two ways of reading a file</h3>
<p>The first one fetches everything at once, <code>read_to_string</code>. 57 bytes, four lines. This is the simplest one, and for files up to a few megabytes also the right one.</p>
<p>The second one goes line by line with a <code>BufReader</code>. In doing so there is only ever one line in memory. With a log of 20 gigabytes on a computer with 16 this is the difference between &ldquo;works&rdquo; and &ldquo;does not work&rdquo;. The word &ldquo;buffered&rdquo; means that it fetches 8 kilobytes at a time from the disk and hands out the lines from there. Without this buffer each small reading would be a trip to the disk.</p>
<p>And the file that does not exist does not make the program crash. There is a <code>Result</code>, and the message says it in clear words.</p>
{run('minigrep')}
{term(['$ cat notes.txt | minigrep -i rust > found.txt', '2 matching lines', '$ cat found.txt', 'Rust is fast', 'I trust rust'], 'Using it with pipes')}
<h3>The two exits</h3>
<p>This little tool searches for a word in everything that flows in from the left. Out come two lines with &ldquo;rust&rdquo; in them. That &ldquo;I trust rust&rdquo; is among them is right, and &ldquo;trust&rdquo; also contains the word.</p>
<p>Now look at the last line of the program. The number of matches does not go out through <code>println!</code> but through <code>eprintln!</code>. Every program has two exits, one for results and one for remarks. In the example the results are led into the file <code>found.txt</code> with <code>&gt;</code>. The remark &ldquo;2 matching lines&rdquo; still appears on the screen, and in the file there are only the lines themselves.</p>
<p>If you mix the two, the next tool in the row will find a line with &ldquo;2 matching lines&rdquo; in its data and stumble over it.</p>
{table(['Stream', 'Rust', 'Used for'], [
    ['Standard input', '<code>io::stdin().lock().lines()</code>', 'Data piped in'],
    ['Standard output', '<code>println!</code>', 'Results'],
    ['Standard error', '<code>eprintln!</code>', 'Errors, progress, counts'],
])}
<h3>Read from a file or from the pipe</h3>
<p>Many tools can do both: with a file name they read the file, without one they read what flows in. This is a habit worth copying. If the file name is a single dash, <code>-</code>, by tradition it also means &ldquo;take what flows in&rdquo;.</p>
<p>One more trap: if you print a lot of lines, <code>println!</code> locks and releases the exit each time. With a million lines this is noticeable. Take <code>let mut out = BufWriter::new(io::stdout().lock());</code> once at the start, and write into it with <code>writeln!</code>. This easily turns two seconds into a quarter.</p>
<h3>Let the measuring decide</h3>
<p>Suppose you want to go through a log with 3 gigabytes. Reading alone, at 2 gigabytes per second from a fast disk, takes one and a half seconds. If your tool takes 40, then the time does not go into reading.</p>
<p>Often it is one of three things. For each line a new <code>String</code> is created, although you could reuse one with <code>read_line</code>. For each line the text is turned into small letters, although only one in a hundred has a chance of matching. Or every hit is written out on its own, without a buffer. Each of these three can be changed in two lines. Only when these are done does it make sense to think about several threads.</p>
<p>And always measure with <code>--release</code>. A draft version of a text tool can be twenty times slower than the finished one.</p>
''', kw=['fs::read_to_string', 'BufReader', 'lines', 'stdin', 'stdout', 'stderr', 'eprintln!', 'pipe', 'minigrep'])

K.lesson('exit', 'Exit codes and good manners', f'''
<h3>Nodding or shaking the head</h3>
<p>You ask somebody whether they have locked the door. They nod. You do not need more than that. When a program ends, it nods or shakes its head as well. This is a small number, the exit code. 0 means that all went well. Everything else means that something was wrong.</p>
<p>Nobody sees this number, and that is why it is often forgotten. But scripts live from it. <code>make-backup &amp;&amp; delete-old</code> deletes only if the first one has nodded. If your tool prints an error and still nods, the old backup is deleted, although there is no new one.</p>
{run('exitcode')}
{term(['$ ./myapp', 'error: cannot open settings.toml: No such file or directory (os error 2)', '$ echo $?', '2'], 'Checking the exit code in a shell')}
<h3>Why 2 and not 1</h3>
<p>You may choose which number you take. By habit 1 stands for &ldquo;the result is no&rdquo; or an ordinary error, and 2 for &ldquo;you used me incorrectly&rdquo; or &ldquo;I could not do it at all&rdquo;. <code>grep</code> does it like this: 0 found, 1 not found, 2 something went wrong. A script can distinguish between the three.</p>
<p>If <code>main</code> gives back a <code>Result</code>, as in many examples, then an error becomes the number 1, and the error is printed with <code>{{:?}}</code>, thus rather for programmers. For a tool that others use, take the way shown here and write a sentence that people can understand.</p>
{table(['Habit', 'Why'], [
    ['Errors to stderr, results to stdout', 'Pipes stay clean'],
    ['A non zero exit code on failure', 'Scripts and CI can react'],
    ['--help and --version', 'clap gives them for free'],
    ['Read big files line by line', 'Memory stays small'],
    ['Respect NO_COLOR and pipes', 'Turn colours off when output is not a terminal'],
])}
<h3>Manners that people notice</h3>
<p>Do not print anything if everything has gone well and nobody has asked. A tool that writes &ldquo;Done! Everything was successful!&rdquo; is annoying the hundredth time. If something takes longer than two seconds, show that something is happening, but on the second exit. If something is to be deleted, offer <code>--dry-run</code>, which only says what would happen.</p>
<p>And if colours are used, turn them off when the output goes into a file. Otherwise strange characters such as <code>[31m</code> stand there. <code>std::io::stdout().is_terminal()</code> tells you whether a person is looking.</p>
{lab('build your own wc', '<p>Make a project with <code>cargo new mywc</code>. Read a file name with clap, count lines, words and bytes, and print them like <code>4 13 61 poem.txt</code>. Compare with the real <code>wc</code> command on Linux or macOS. Then let it read from stdin when no file is given.</p>')}
<h3>Where the settings come from</h3>
<p>Some things nobody wants to type every time. For these there is an order that nearly all the tools keep to. What was typed wins over everything. If nothing was typed, a variable of the environment counts, such as <code>MYTOOL_COLOR</code>. If this is missing too, a file in the user&rsquo;s folder. And if there is none, a sensible default in the program.</p>
<p>With <code>clap</code> the second stage is one word more in the attribute, <code>env = "MYTOOL_COLOR"</code>. For the file you use what comes in the next chapter. Write into the help where the file is expected. A setting that nobody can find is as good as none.</p>
<p>Never expect passwords as a typed word. They stay in the history of the shell, and others on the same computer can see them in the list of running programs. Take the environment or a file that only you may read.</p>
<h3>Testing a tool</h3>
<p>Pull the logic out of <code>main</code> into a function that gets texts and gives back texts, such as <code>fn search(input: &amp;str, word: &amp;str) -&gt; Vec&lt;String&gt;</code>. This can be tested like everything else. For the outside there is the package <code>assert_cmd</code>. It starts the finished program, passes words to it and checks three things: what came out, what came out of the second exit, and the number at the end. Two or three of these tests are enough to make sure that you never again nod when something went wrong.</p>
<h3>A second example: the slides of the photo club in Nazaré</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tiago looks after the archive of a photo club in Nazaré in Portugal. There are 18,000 scanned slides, with names such as <code>scan_0001.tif</code>, and a table with place and year. The pictures are to be called <code>1974_harbour_0001.tif</code>.</p>
<p>By hand that is out of the question. Tiago writes a small tool, <code>slidename</code>, with 80 lines. It gets the table and the folder, and renames.</p>
<p>The first run goes over a copy with 20 pictures. The names are right. Then Tiago notices something: the tool has started at once. If the table had been wrong, 18,000 files would now have wrong names, and there would be no way back. So <code>--dry-run</code> is added, and in the end it is turned round: without <code>--yes</code> nothing happens, it only shows what would.</p>
<p>The list of 18,000 lines rushes past on the screen. Tiago leads it into the program <code>less</code>, and there the counter &ldquo;17,950 of 18,000&rdquo; is in the middle of the names. It went out through the wrong exit. One word changed, <code>eprintln!</code>.</p>
<p>Then the club&rsquo;s treasurer wants to use it every night for new scans, as part of a script that afterwards copies the folder to a second disk. One night the table is open in a spreadsheet program and cannot be read. The tool prints an error, the script goes on and copies the wrongly named files. In the code it said <code>return</code> after the error message, without a number. Since then it ends with 2, and the script stops.</p>
<p>In spring somebody from another club asks for the tool. Tiago sends a file of 2 megabytes. No installation, no instructions apart from <code>--help</code>. The answer comes after ten minutes: &ldquo;Works. What does the t in -t stand for?&rdquo; That had not been written in the comment.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>env::args gives the typed words. println! writes results.</p>',
    '<p>clap turns a struct into a full argument parser with help. read_to_string and BufReader read files.</p>',
    '<p>Read stdin to work in pipes, send errors to stderr, return an ExitCode.</p>',
    '<p>Split the logic into a library crate and test it, use anyhow for errors, indicatif for progress bars, and assert_cmd to test the finished binary.</p>')}
<h3>A wrong belief: a tool for myself does not need any of this</h3>
<p>It starts out as a tool for you. After half a year you do not remember any more what the second word meant, and then you are the stranger for whom the help is written. With <code>clap</code> it costs one sentence per box. No other quarter of an hour in programming pays off so reliably.</p>
''', kw=['ExitCode', 'exit code', 'stderr', 'NO_COLOR', 'wc', 'assert_cmd', 'indicatif'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: think of a small job that you do on the computer again and again by hand, such as renaming files, collecting numbers, cutting out a piece of a table. Write down only what the command would look like: its name, what it needs, which switches, and what it prints. If you can explain this line to somebody in one sentence, then it is a good tool.</p>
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
