# Foundations 1.2: install Rust and make the first Cargo project. Checked on 2026-12-03 against rust-lang.org/tools/install
# (curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh, rustup-init.exe from win.rustup.rs, rustup update,
# rustup self uninstall, tools in ~/.cargo/bin), the rustup book pages "Windows MSVC" (Visual Studio 2022 with Desktop
# development with C++, or the components MSVC v143 build tools and Windows 11 SDK, the winget line for Visual Studio)
# and "Other installation methods" (apt install rustup on Debian 13 and Ubuntu 24.04 or newer, brew install rustup),
# The Rust Programming Language book chapter 1 (a C linker: build-essential on Ubuntu, xcode-select --install on macOS),
# and real runs of cargo new, cargo run, cargo build --release and cargo check with cargo 1.100.1 and rustup 1.29.3.
# Edition 2024 became stable with Rust 1.85.0 on 20 February 2025.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, show, term, setup, lab, ossteps, compiler

chapter('rs-setup')
K = RKit()

K.code('hello', r'''
fn main() {
    println!("Hello, world!");
}
''')

K.code('guess', r'''
use std::io;

fn main() {
    let secret = 37;              // a real game would pick a random number with the rand crate
    println!("Guess the number between 1 and 100!");
    let mut tries = 0;
    loop {
        let mut line = String::new();
        io::stdin().read_line(&mut line).expect("could not read a line");
        let guess: u32 = match line.trim().parse() {
            Ok(n) => n,
            Err(_) => { println!("please type a number"); continue; }
        };
        tries += 1;
        if guess < secret {
            println!("{guess} is too small");
        } else if guess > secret {
            println!("{guess} is too big");
        } else {
            println!("{guess} is right! You needed {tries} tries.");
            break;
        }
    }
}
''', stdin='50\nhello\n25\n37\n')

K.code('env', r'''
fn main() {
    // facts the compiler knows about the computer it builds for
    println!("operating system: {}", std::env::consts::OS);
    println!("processor:        {}", std::env::consts::ARCH);
    println!("debug build:      {}", cfg!(debug_assertions));
    println!("pointer size:     {} bytes", std::mem::size_of::<usize>());
}
''')

K.lesson('tools', 'The three tools: rustup, rustc and cargo', f'''
{talk('Installing Rust gives you three tools. rustup is the installer and version manager. It downloads Rust and keeps it up to date. rustc is the compiler that turns your code into a program. cargo is the build tool and package manager you will use every day. It makes projects, downloads libraries called crates, compiles with rustc, runs your program and runs your tests. Most Rust developers almost never call rustc directly. They type cargo run.')}
{table(['Tool', 'What it does', 'Commands you will use'], [
    ['rustup', 'Installs and updates Rust, switches between stable, beta and nightly', '<code>rustup update</code>, <code>rustup show</code>, <code>rustup doc</code>'],
    ['rustc', 'The compiler: .rs files in, a program out', '<code>rustc main.rs</code>, <code>rustc --version</code>'],
    ['cargo', 'Project tool: create, build, run, test, add crates, publish', '<code>cargo new</code>, <code>cargo run</code>, <code>cargo test</code>, <code>cargo add</code>'],
])}
<p>Think of a kitchen. rustup is the shop that sells and replaces your oven. rustc is the oven. cargo is the cook who reads the recipe (Cargo.toml), fetches ingredients (crates), uses the oven and serves the dish.</p>
''', kw=['rustup', 'rustc', 'cargo', 'toolchain'])

K.lesson('install', 'Install Rust on your computer', f'''
{talk('The official way to install Rust on every system is rustup. On macOS and Linux you paste one command into the terminal. On Windows you download rustup-init.exe and run it. Rust also needs a linker, a helper that joins compiled pieces into one program. On Windows that comes with the Visual Studio C plus plus build tools, and the installer can set them up for you. On Linux and macOS a C compiler package gives you one. When the install finishes, open a new terminal and type rustc dash dash version to check.')}
{ossteps('Install Rust with rustup',
    '<ol><li>Open the Terminal app.</li><li>Install the Apple command line tools, which include a linker: ' + term(['xcode-select --install']) + '</li><li>Run the official installer and press Enter to accept the default install:' + term(["curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"]) + '</li><li>Close the terminal and open a new one (or run the line the installer prints, such as <code>. "$HOME/.cargo/env"</code>) so the new commands are on your PATH.</li></ol>',
    '<ol><li>Install the C++ build tools first. The simplest way: install <b>Visual Studio 2022 Community</b> and tick the workload <b>Desktop development with C++</b>. If you only want the minimum, the components <b>MSVC v143 build tools</b> and the <b>Windows 11 SDK</b> are enough.</li><li>Download <code>rustup-init.exe</code> from <b>rustup.rs</b> (the short link win.rustup.rs gives the 64 bit x64 version, there is also an ARM64 version).</li><li>Run it. If the build tools are missing it offers to install Visual Studio Community for you. Choose the default install (option 1).</li><li>Open a <b>new</b> PowerShell or Command Prompt window. Rust lives in <code>%USERPROFILE%\\.cargo\\bin</code>.</li></ol>',
    '<ol><li>Install a C compiler and linker. On Ubuntu or Debian: ' + term(['sudo apt update', 'sudo apt install build-essential curl']) + ' On Fedora: <code>sudo dnf install gcc</code>.</li><li>Run the official installer and accept the default:' + term(["curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"]) + '</li><li>Open a new terminal, or run <code>. "$HOME/.cargo/env"</code>. On Debian 13 and Ubuntu 24.04 or newer, <code>sudo apt install rustup</code> then <code>rustup default stable</code> also works.</li></ol>',
    '<ol><li>Open Settings, Advanced, Developers and turn on the <b>Linux development environment</b>.</li><li>In the Linux terminal run <code>sudo apt install build-essential curl</code>.</li><li>Then run the same installer as Linux: <code>curl --proto \'=https\' --tlsv1.2 -sSf https://sh.rustup.rs | sh</code>.</li></ol>')}
{setup('check that it worked', [
    ('Any system', 'Open a new terminal and type <code>rustc --version</code> and <code>cargo --version</code>. You should see version 1.100 or newer.'),
    ('If the command is not found', 'The PATH was not updated yet. Close every terminal and open a new one, log out and back in, or add the <code>.cargo/bin</code> folder of your home folder to PATH.'),
    ('Update later', 'Run <code>rustup update</code>. A new stable version comes every six weeks.'),
    ('Remove Rust', 'Run <code>rustup self uninstall</code>. It removes rustup, rustc, cargo and the downloaded crates.'),
])}
{term(['$ rustc --version', 'rustc 1.100.1 (20ddd0171 2026-11-25)', '$ cargo --version', 'cargo 1.100.1 (3acc79c0c 2026-11-05)', '$ rustup --version', 'rustup 1.29.3 (edbc831ce 2026-11-02)'], 'Real output, December 2026')}
{note('Never copy an install command from a random website. Only use rustup.rs or rust-lang.org. The curl line uses https only and fails on any security problem.', 'warn')}
''', kw=['install', 'rustup', 'Windows', 'macOS', 'Linux', 'MSVC', 'build-essential', 'PATH'])

K.lesson('editor', 'An editor that understands Rust', f'''
{talk('You can write Rust in any text editor, but an editor with rust analyzer makes learning much easier. rust analyzer is the official language server. It shows errors as you type, explains types when you hover, completes names and can run a single test with one click. Visual Studio Code with the rust analyzer extension is the most popular free choice. JetBrains RustRover is a full IDE that is free for non commercial use. Zed, Neovim, Helix and Emacs also work with rust analyzer.')}
{table(['Editor', 'How to set it up', 'Good for'], [
    ['Visual Studio Code', 'Install the extension named rust-analyzer (by The Rust Programming Language). Optional: CodeLLDB for debugging', 'Most learners, free'],
    ['RustRover (JetBrains)', 'Install, open a Cargo project, it detects the toolchain', 'People who like a full IDE'],
    ['Zed', 'Rust support is built in', 'A very fast editor, itself written in Rust'],
    ['Neovim or Helix', 'Point the language server at rust-analyzer', 'Keyboard lovers'],
    ['No install at all', 'play.rust-lang.org, the Rust Playground in your browser', 'Trying small programs (the Edit and run button on this site uses it)'],
])}
{note('Install the extension named exactly rust-analyzer. The old extension called just Rust is deprecated.', 'warn')}
''', kw=['VS Code', 'rust-analyzer', 'RustRover', 'Zed', 'Playground'])

K.lesson('cargo', 'Your first Cargo project', f'''
{talk('Let us make a real project. cargo new hello underscore rust makes a folder with a file named Cargo dot toml, a src folder with main dot rs inside, and a git repository. cargo run compiles and runs it. The first line says Compiling, the second says Finished and shows the profile, and the third shows the program file it runs. Then your program prints Hello world.')}
{term(['$ cargo new hello_rust', '    Creating binary (application) `hello_rust` package', '$ cd hello_rust', '$ cargo run', '   Compiling hello_rust v0.1.0 (/home/you/hello_rust)', '    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.10s', '     Running `target/debug/hello_rust`', 'Hello, world!'], 'A real run with cargo 1.100.1')}
{show('Cargo.toml', '[package]\nname = "hello_rust"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]', {1: 'This file is the recipe of the package.', 2: 'The package name. The program file gets this name.', 3: 'Your version, in semantic versioning: major.minor.patch.', 4: 'The Rust edition. 2024 is the newest, stable since Rust 1.85 in February 2025.', 6: 'Crates you depend on go here. cargo add fills it in for you.'}, 'toml')}
{run('hello')}
{viz('rsbuild')}
{table(['File or folder', 'What it is'], [
    ['<code>Cargo.toml</code>', 'The package settings and dependencies (you edit it)'],
    ['<code>Cargo.lock</code>', 'Exact versions of every crate used, written by Cargo. Commit it for programs'],
    ['<code>src/main.rs</code>', 'The program. Execution starts at <code>fn main()</code>'],
    ['<code>src/lib.rs</code>', 'A library crate instead, made by <code>cargo new --lib</code>'],
    ['<code>target/</code>', 'Everything Cargo builds. Never commit it (it is in .gitignore)'],
])}
''', kw=['cargo new', 'cargo run', 'Cargo.toml', 'Cargo.lock', 'edition 2024', 'target'])

K.lesson('commands', 'Cargo commands you use every day', f'''
{talk('A handful of cargo commands cover most of daily work. cargo check is the quickest way to see errors because it skips making the program. cargo build makes a debug program in target slash debug. cargo build dash dash release makes an optimised program in target slash release that can run many times faster. cargo run builds and runs. cargo test runs the tests. cargo fmt formats your code the standard way, and cargo clippy gives hundreds of helpful hints.')}
{table(['Command', 'What it does', 'When'], [
    ['<code>cargo check</code>', 'Type and borrow check only, no program', 'While writing code, it is the fastest'],
    ['<code>cargo build</code>', 'Debug build in target/debug', 'To make a program to try'],
    ['<code>cargo build --release</code>', 'Optimised build in target/release', 'Before measuring speed or shipping'],
    ['<code>cargo run</code>', 'Build if needed, then run', 'Most of the time'],
    ['<code>cargo run -- arg1 arg2</code>', 'Pass arguments to your program after --', 'Command line tools'],
    ['<code>cargo test</code>', 'Build and run the tests', 'Before every commit'],
    ['<code>cargo add rand</code>', 'Add a crate to Cargo.toml', 'When you need a library'],
    ['<code>cargo fmt</code>', 'Format the code with rustfmt', 'Before every commit'],
    ['<code>cargo clippy</code>', 'Lints: hints about style, speed and bugs', 'Before every commit'],
    ['<code>cargo doc --open</code>', 'Build and open documentation for your code and its crates', 'When learning a crate'],
])}
{term(['$ cargo build --release', '   Compiling hello_rust v0.1.0 (/home/you/hello_rust)', '    Finished `release` profile [optimized] target(s) in 0.05s', '$ cargo check', '    Checking hello_rust v0.1.0 (/home/you/hello_rust)', '    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s'], 'Real output')}
{run('env')}
{note('Always measure speed with a release build. A debug build keeps extra checks and skips optimisation, so it can be 10 to 100 times slower for heavy maths.', 'warn')}
''', kw=['cargo check', 'cargo build', 'release', 'cargo test', 'cargo fmt', 'cargo clippy', 'cargo add'])

K.lesson('game', 'A first real program: a guessing game', f'''
{talk('The official Rust book starts with a guessing game, so let us write one. The program reads a line of text from the keyboard with read line, turns it into a number with parse, and compares it with the secret number. parse can fail, for example if you type hello, so it returns a Result that is either Ok with the number or Err. We use match to handle both. The loop keeps going until the guess is right, then break ends it. The sample input here is 50, hello, 25 and 37.')}
{run('guess')}
{steps('What each part does', [
    '<code>use std::io;</code> brings the input and output module into scope.',
    '<code>let mut line = String::new();</code> makes an empty, changeable String to hold what you type.',
    '<code>read_line(&amp;mut line)</code> lends the String to read_line so it can fill it in.',
    '<code>line.trim().parse()</code> removes the Enter key and tries to turn the text into a number.',
    '<code>match</code> handles both results: Ok gives the number, Err prints a hint and <code>continue</code> asks again.',
    '<code>break</code> leaves the loop when the guess is right.',
])}
{lab('make it random', '<p>In your own project run <code>cargo add rand</code>, then replace the secret line with <code>let secret = rand::random_range(1..=100);</code> (rand 0.9 or newer). Run <code>cargo run</code> and play a few rounds.</p>')}
{compiler('If you forget <code>mut</code> on <code>line</code>, rustc says error[E0596]: cannot borrow line as mutable, and suggests adding mut. Read the help line at the bottom of each error first.')}
''', kw=['guessing game', 'read_line', 'parse', 'match', 'loop', 'stdin'])

K.lesson('channels', 'Toolchains, editions and the Playground', f'''
{talk('Rust ships on three channels. Stable is what you should use, and it gets a new version every six weeks. Beta is the next stable, being tested. Nightly is built every night and has experimental features. rustup lets you install any of them side by side. Editions are different. An edition, such as 2018, 2021 or 2024, is a set of small language changes you opt into in Cargo dot toml. Crates of different editions work together, so the ecosystem never splits.')}
{table(['Idea', 'What it means', 'Command or setting'], [
    ['stable', 'The released version, new every 6 weeks', '<code>rustup default stable</code>'],
    ['beta', 'Next release, for testing', '<code>rustup toolchain install beta</code>'],
    ['nightly', 'Experimental features behind #![feature]', '<code>cargo +nightly build</code>'],
    ['Pin a project', 'Use a fixed toolchain for one folder', 'A file <code>rust-toolchain.toml</code>'],
    ['Edition', 'Opt in language changes: 2015, 2018, 2021, 2024', '<code>edition = "2024"</code> in Cargo.toml'],
    ['Docs offline', 'The book and standard library docs on your computer', '<code>rustup doc --book</code>'],
])}
{ladder(
    '<p>rustup installs Rust, cargo builds and runs your project, and rustc is the compiler underneath.</p>',
    '<p>Cargo reads Cargo.toml, resolves dependencies into Cargo.lock, and calls rustc once per crate. Debug and release are two profiles with different optimisation levels.</p>',
    '<p>rustc works in stages: parsing to an AST, macro expansion, HIR, type checking, MIR with the borrow checker, then LLVM IR and machine code. cargo check stops after the MIR checks, which is why it is fast.</p>',
    '<p>Incremental compilation and the query system let rustc reuse earlier work. Projects such as the Cranelift backend (rustc_codegen_cranelift) and the parallel front end aim to cut compile times further.</p>')}
''', kw=['stable', 'beta', 'nightly', 'edition', 'rust-toolchain.toml', 'rustup doc'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Install</b> with rustup: the curl command on macOS and Linux, rustup-init.exe on Windows (with the Visual Studio C++ build tools).',
    '<b>Check</b> with <code>rustc --version</code> and <code>cargo --version</code>. Update with <code>rustup update</code>.',
    '<b>Editor</b>: VS Code with rust-analyzer, or RustRover.',
    '<b>Cargo</b>: new, check, build, build --release, run, test, add, fmt, clippy.',
    '<b>Editions</b> are opt in language versions (2024 is newest). <b>Channels</b> are stable, beta and nightly.'],
    'Foundations 2.1: variables, mutability and shadowing.')}
{files('Two tasks: parse a guess safely and give the hint text.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which tool installs and updates Rust?', ['cargo', 'rustup', 'rustc', 'crates.io'], 1, 'The installer.', 'rustup manages toolchains.')
K.quiz('e', 'Which command makes a new project?', ['cargo init new', 'cargo new hello', 'rustc new hello', 'rustup new'], 1, 'Cargo makes projects.', 'cargo new makes Cargo.toml, src/main.rs and a git repo.')
K.quiz('e', 'Where does a Rust program start running?', ['fn start()', 'fn main()', 'the first line', 'Cargo.toml'], 1, 'Like C.', 'fn main in src/main.rs.')
K.quiz('e', 'Which command checks for errors fastest?', ['cargo build --release', 'cargo check', 'cargo run', 'cargo doc'], 1, 'No program made.', 'It stops before code generation.')
K.quiz('m', 'What does Windows need besides rustup-init.exe?', ['Python', 'The Visual Studio C++ build tools (MSVC)', 'Java', 'Nothing'], 1, 'A linker.', 'The installer can install Visual Studio Community for you.')
K.quiz('m', 'Where does cargo build --release put the program?', ['target/debug', 'target/release', 'src/release', 'bin/'], 1, 'Profile name.', 'Debug builds go to target/debug.')
K.quiz('m', 'What is Cargo.lock for?', ['Passwords', 'The exact versions of every crate used, so builds repeat', 'Locking the folder', 'Editor settings'], 1, 'Repeatable builds.', 'Commit it for programs.')
K.quiz('m', 'rustc --version says command not found right after installing. Most likely cause?', ['Rust failed to install', 'The terminal PATH was not refreshed yet', 'Wrong computer', 'You need nightly'], 1, 'Open a new terminal.', 'The install page names PATH as the most likely reason.')
K.quiz('h', 'What is an edition?', ['A paid version', 'An opt in set of language changes, set in Cargo.toml, that does not split the ecosystem', 'A nightly build', 'A crate version'], 1, '2015, 2018, 2021, 2024.', 'Crates of different editions link together.')
K.quiz('h', 'Why can parse() fail in the guessing game?', ['It cannot', 'The text may not be a number, so it returns a Result', 'Numbers are too big', 'stdin is closed'], 1, 'Typing hello.', 'match handles Ok and Err.')
K.quiz('h', 'Why should you not measure speed with cargo run in debug?', ['Debug skips optimisation and keeps extra checks', 'It is slower to type', 'It uses nightly', 'It runs twice'], 0, 'Profiles.', 'Use --release for timing.')
K.quiz('x', 'Which stage does cargo check skip compared with cargo build?', ['Parsing', 'Type checking', 'Borrow checking', 'Code generation with LLVM and linking'], 3, 'It still finds all type and borrow errors.', 'That is why it is the fastest feedback loop.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The guessing game input is 50, hello, 25, 37 and the secret is 37. How many tries are counted (hello does not count)?', '3', 'Count the numbers only.', ['50 counts.', 'hello is skipped by continue.', eq('50, 25, 37 = 3 tries')], check=3)
K.calc('e', 'Edition 2024 became stable in February 2025. Rust 1.0 came out in May 2015. How many years between the two (round down)?', '9', 'Whole years.', ['May 2015 to May 2024 is 9 years.', 'February 2025 is before May 2025.', eq('9 full years')], check=9)
K.calc('m', 'A release build runs a job in 0.4 seconds and the debug build takes 30 times longer. How many seconds does debug take?', '12', 'Multiply.', ['0.4 times 30.', '= 12.', eq('12 seconds')], check=12)
K.calc('m', 'Stable Rust ships every 6 weeks. How many weeks after 1.98 does 1.100 come?', '12', 'Two releases.', ['1.98 to 1.99 is 6 weeks.', '1.99 to 1.100 is 6 more.', eq('12 weeks')], check=12)
K.calc('h', 'Rust 1.1 came out on 25 June 2015 and every release since is 42 days apart. How many days after 1.1 is 1.100?', '4158', '(100 minus 1) releases.', ['99 gaps of 42 days.', '99 times 42.', eq('4,158 days, which lands on 12 November 2026')], check=4158)
K.calc('h', 'A crate is downloaded once and then reused. If the first build takes 40 s and each later build takes 2 s, how long do 10 builds take in total?', '58', 'First plus nine later.', ['First: 40 s.', 'Nine more: 9 times 2 = 18 s.', eq('40 + 18 = 58 s')], check=58)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('parse', 'e', 'Read a guess safely',
         '<p>Write <code>read_guess(text: &amp;str) -&gt; Option&lt;u32&gt;</code>. Trim spaces and the Enter key, then try to parse a number. Return <code>Some(n)</code> or <code>None</code> if it is not a whole number.</p>',
         '''
fn read_guess(text: &str) -> Option<u32> {
    todo!()
}
''', [('read_guess("42\\n")', 'Some(42u32)'), ('read_guess("  7 ")', 'Some(7u32)'), ('read_guess("hello")', 'None::<u32>'), ('read_guess("-3")', 'None::<u32>')],
         '''
fn read_guess(text: &str) -> Option<u32> {
    text.trim().parse().ok()
}
''', '.ok() turns a Result into an Option.', '<p>u32 cannot hold -3, so parse fails and you get None.</p>')
K.assign('hint', 'm', 'The hint text',
         '<p>Write <code>hint(guess: u32, secret: u32) -&gt; String</code> that returns "too small", "too big" or "right".</p>',
         '''
fn hint(guess: u32, secret: u32) -> String {
    todo!()
}
''', [('hint(10, 37)', '"too small"'), ('hint(90, 37)', '"too big"'), ('hint(37, 37)', '"right"')],
         '''
fn hint(guess: u32, secret: u32) -> String {
    if guess < secret {
        "too small".to_string()
    } else if guess > secret {
        "too big".to_string()
    } else {
        "right".to_string()
    }
}
''', 'if, else if, else, each giving a String.', '<p>std::cmp::Ordering with match is another neat way: match guess.cmp(&amp;secret).</p>')

K.must('Three tools', 'rustup installs and updates, rustc compiles, cargo builds, runs, tests and manages crates.')
K.must('Install', 'macOS and Linux: curl --proto https --tlsv1.2 -sSf https://sh.rustup.rs piped to sh. Windows: rustup-init.exe plus the Visual Studio C++ build tools.')
K.must('Project layout', 'Cargo.toml (settings), Cargo.lock (exact versions), src/main.rs (fn main), target/ (build output).')
K.must('Daily commands', 'cargo check, build, build --release, run, test, add, fmt, clippy, doc --open.')
K.must('Editions and channels', 'Editions 2015, 2018, 2021, 2024 are opt in. Channels are stable (every 6 weeks), beta and nightly.')

T = K.topic(
    slug='rs-setup', topic='rs-setup', step=(1, 'Meet Rust', 'rs-f1', 'What Rust is, why it exists, and installing it.', 'Beginner'),
    title='Install Rust and your first Cargo project', short='Install and Cargo', badge='1.2', minutes=50,
    lead='Install Rust with rustup on Windows, macOS, Linux and ChromeOS, set up an editor with rust-analyzer, make a Cargo project, learn the daily cargo commands and write a guessing game.',
    desc='install Rust, rustup, rustup-init.exe, Visual Studio build tools, MSVC, build-essential, rust-analyzer, VS Code, RustRover, cargo new, cargo run, cargo build release, cargo check, Cargo.toml, Cargo.lock, edition 2024, guessing game, stable beta nightly',
    summary='Install Rust on any computer, set up an editor and learn the Cargo commands.',
    keywords=['rustup', 'cargo', 'install', 'Cargo.toml', 'editor'],
    recap='<p>rustup installs Rust, cargo runs your projects, and rust-analyzer in your editor catches errors while you type.</p>',
    added='2026-12-03')
