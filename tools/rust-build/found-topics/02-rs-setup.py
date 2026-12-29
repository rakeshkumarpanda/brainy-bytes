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
<h3>The new bakery on the corner</h3>
<p>Somebody opens a small bakery. Three things are needed before the first loaf is sold. A supplier who brings the oven, connects it, and swaps it for a newer one after a few years. The oven itself, which turns dough into bread and does nothing else. And a baker, who reads the recipe, orders the flour, heats the oven, takes the bread out in time and puts it on the counter.</p>
<p>If you buy a roll there in the morning, you speak only to the baker. You know that there is an oven at the back, but you never touch it. And you have never met the supplier.</p>
<p>This is precisely how the three programs are divided that come with Rust.</p>
{table(['Tool', 'What it does', 'Commands you will use'], [
    ['rustup', 'Installs and updates Rust, switches between stable, beta and nightly', '<code>rustup update</code>, <code>rustup show</code>, <code>rustup doc</code>'],
    ['rustc', 'The compiler: .rs files in, a program out', '<code>rustc main.rs</code>, <code>rustc --version</code>'],
    ['cargo', 'Project tool: create, build, run, test, add crates, publish', '<code>cargo new</code>, <code>cargo run</code>, <code>cargo test</code>, <code>cargo add</code>'],
])}
<h3>Who does what</h3>
<p><code>rustup</code> is the supplier. It fetches Rust onto your computer, and every few weeks it brings the new version if you ask for it. It can also have several ovens standing side by side, for example an older one for an old project.</p>
<p><code>rustc</code> is the oven. In goes a file ending in <code>.rs</code>, out comes a program. The name stands for Rust compiler, and a compiler is a translator from text that people can read into commands that the processor understands.</p>
<p><code>cargo</code> is the baker. It reads a file with the name <code>Cargo.toml</code>, in which the recipe is written, fetches missing ingredients from the internet, calls <code>rustc</code> in the right order and starts the finished program. The ingredients are called crates in Rust, that is, finished packages by other people.</p>
<p>In daily life you will type <code>cargo</code> a hundred times a day, <code>rustup</code> once every six weeks and <code>rustc</code> almost never. If a guide tells you to call <code>rustc</code> by hand, it is nearly always about understanding something.</p>
<h3>Why there are three and not one</h3>
<p>One could have packed everything into one program. The separation has a simple advantage: each part can be changed without the others. When a new version of Rust comes out, <code>rustup</code> exchanges <code>rustc</code> and <code>cargo</code>, and your projects do not notice anything. And because every project in the world is built with the same <code>cargo</code>, you can download any stranger&rsquo;s project, type <code>cargo run</code>, and it works. In C and C++ each project has its own way of being built, and finding it out can cost a whole afternoon.</p>
''', kw=['rustup', 'rustc', 'cargo', 'toolchain'])

K.lesson('install', 'Install Rust on your computer', f'''
<h3>Moving into a flat</h3>
<p>If you move into a new flat, the electricity has to be connected before the lamps are any use. With Rust the electricity is a linker. This is a small helper program that joins separately translated pieces into one single file. Rust does not bring its own on most systems but uses the one that is already there for C.</p>
<p>This is the only reason why on Windows you need the &ldquo;C++ build tools&rdquo; for a language that is not C++. It is also the most frequent reason why an installation does not work on the first attempt. The message then is &ldquo;linker not found&rdquo;, and now you know what is missing: the electricity.</p>
{ossteps('Install Rust with rustup',
    '<ol><li>Open the Terminal app.</li><li>Install the Apple command line tools, which include a linker: ' + term(['xcode-select --install']) + '</li><li>Run the official installer and press Enter to accept the default install:' + term(["curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"]) + '</li><li>Close the terminal and open a new one (or run the line the installer prints, such as <code>. "$HOME/.cargo/env"</code>) so the new commands are on your PATH.</li></ol>',
    '<ol><li>Install the C++ build tools first. The simplest way: install <b>Visual Studio 2022 Community</b> and tick the workload <b>Desktop development with C++</b>. If you only want the minimum, the components <b>MSVC v143 build tools</b> and the <b>Windows 11 SDK</b> are enough.</li><li>Download <code>rustup-init.exe</code> from <b>rustup.rs</b> (the short link win.rustup.rs gives the 64 bit x64 version, there is also an ARM64 version).</li><li>Run it. If the build tools are missing it offers to install Visual Studio Community for you. Choose the default install (option 1).</li><li>Open a <b>new</b> PowerShell or Command Prompt window. Rust lives in <code>%USERPROFILE%\\.cargo\\bin</code>.</li></ol>',
    '<ol><li>Install a C compiler and linker. On Ubuntu or Debian: ' + term(['sudo apt update', 'sudo apt install build-essential curl']) + ' On Fedora: <code>sudo dnf install gcc</code>.</li><li>Run the official installer and accept the default:' + term(["curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"]) + '</li><li>Open a new terminal, or run <code>. "$HOME/.cargo/env"</code>. On Debian 13 and Ubuntu 24.04 or newer, <code>sudo apt install rustup</code> then <code>rustup default stable</code> also works.</li></ol>',
    '<ol><li>Open Settings, Advanced, Developers and turn on the <b>Linux development environment</b>.</li><li>In the Linux terminal run <code>sudo apt install build-essential curl</code>.</li><li>Then run the same installer as Linux: <code>curl --proto \'=https\' --tlsv1.2 -sSf https://sh.rustup.rs | sh</code>.</li></ol>')}
<h3>What the long line does</h3>
<p>On macOS and Linux you copy a line that begins with <code>curl</code>. You should not run something from the internet that you do not understand, so let us take it apart.</p>
<p><code>curl</code> fetches a file from an address. <code>--proto '=https'</code> means: use only encrypted connections, no others. <code>--tlsv1.2</code> asks for at least this version of the encryption. The letters <code>-sSf</code> mean: be quiet, but tell me about errors, and give up if the server reports one. After that comes the address, <code>sh.rustup.rs</code>. The vertical line <code>|</code> hands what was fetched to the next program, and <code>sh</code> runs it.</p>
<p>So in plain words: fetch the installation program safely from the official place and start it. It asks you one question, and pressing Enter is the right answer.</p>
{setup('check that it worked', [
    ('Any system', 'Open a new terminal and type <code>rustc --version</code> and <code>cargo --version</code>. You should see version 1.101 or newer.'),
    ('If the command is not found', 'The PATH was not updated yet. Close every terminal and open a new one, log out and back in, or add the <code>.cargo/bin</code> folder of your home folder to PATH.'),
    ('Update later', 'Run <code>rustup update</code>. A new stable version comes every six weeks.'),
    ('Remove Rust', 'Run <code>rustup self uninstall</code>. It removes rustup, rustc, cargo and the downloaded crates.'),
])}
{term(['$ rustc --version', 'rustc 1.101.0 (4fe83d837 2026-12-22)', '$ cargo --version', 'cargo 1.101.0 (6b5fa4792 2026-12-16)', '$ rustup --version', 'rustup 1.29.3 (edbc831ce 2026-11-02)'], 'Real output, December 2026')}
<h3>The three lines to check</h3>
<p>If you see something like this in your window, everything is in place. The first number is the version. The letters in brackets are the exact state of the source code it was built from, and the date belongs to that state. Your own numbers will be higher if you read this later. That does not matter, since code from this subject also works with newer versions.</p>
<p>If the computer says &ldquo;command not found&rdquo; instead, do not install again. In nine out of ten cases the window is only older than the installation. The terminal reads the list of places where programs may be when it is opened. A window that was already open does not know the new place yet. Close it, open a new one, try again.</p>
{note('Never copy an install command from a random website. Only use rustup.rs or rust-lang.org. The curl line uses https only and fails on any security problem.', 'warn')}
''', kw=['install', 'rustup', 'Windows', 'macOS', 'Linux', 'MSVC', 'build-essential', 'PATH'])

K.lesson('editor', 'An editor that understands Rust', f'''
<h3>The proofreader next to you</h3>
<p>Imagine two ways of writing a letter in a foreign language. With the first you write three pages, send them away, and a week later get them back full of red marks. With the second somebody sits next to you, and as soon as you write a wrong ending, they tap on the word.</p>
<p>The compiler is the first way. It is thorough, but it only looks when you hand something in. An editor with <code>rust-analyzer</code> is the second way. While you are typing it underlines what does not fit, shows you the type of each value when you put the mouse on it, and offers names after two letters.</p>
<p>For Rust this matters more than for other languages. A large part of learning consists of small questions of the kind &ldquo;what is this thing here exactly&rdquo;, and with the mouse you get the answer in a second instead of after a search.</p>
{table(['Editor', 'How to set it up', 'Good for'], [
    ['Visual Studio Code', 'Install the extension named rust-analyzer (by The Rust Programming Language). Optional: CodeLLDB for debugging', 'Most learners, free'],
    ['RustRover (JetBrains)', 'Install, open a Cargo project, it detects the toolchain', 'People who like a full IDE'],
    ['Zed', 'Rust support is built in', 'A very fast editor, itself written in Rust'],
    ['Neovim or Helix', 'Point the language server at rust-analyzer', 'Keyboard lovers'],
    ['No install at all', 'play.rust-lang.org, the Rust Playground in your browser', 'Trying small programs (the Edit and run button on this site uses it)'],
])}
<h3>Which one to take</h3>
<p>If you have no preference, take Visual Studio Code with the extension <code>rust-analyzer</code>. It costs nothing, runs on every system, and nearly all guides show it.</p>
<p>If you already work with another JetBrains program, then RustRover will feel like home. And if you do not want to install anything yet, use the last row. The playground is a web page with a field for code and a button. For the first three chapters it is completely sufficient, and the button &ldquo;Edit and run&rdquo; under the programs here uses it as well.</p>
{note('Install the extension named exactly rust-analyzer. The old extension called just Rust is deprecated.', 'warn')}
<h3>The two things worth setting up on the first day</h3>
<p>Turn on formatting when saving. Then each time you save, the code is put into the usual layout, and you never have to think about spaces again.</p>
<p>And look for the small gray words that <code>rust-analyzer</code> shows in your code behind the names, for example <code>: i32</code>. They are not in your file. They only show you what the compiler has worked out by itself. Beginners sometimes believe that they typed them by accident.</p>
''', kw=['VS Code', 'rust-analyzer', 'RustRover', 'Zed', 'Playground'])

K.lesson('cargo', 'Your first Cargo project', f'''
<h3>A recipe and a shopping list</h3>
<p>A well kept kitchen has a card for each dish. At the top is the name, below it the version, &ldquo;with less sugar, as of March&rdquo;, and then the ingredients. If you give somebody this card, they can cook the same dish in another town.</p>
<p>In Rust this card is called <code>Cargo.toml</code>. TOML is only the name of the way it is written: headings in square brackets and lines of the form name equals value. A project without this card is a pile of files. With it anyone can build it.</p>
{term(['$ cargo new hello_rust', '    Creating binary (application) `hello_rust` package', '$ cd hello_rust', '$ cargo run', '   Compiling hello_rust v0.1.0 (/home/you/hello_rust)', '    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.10s', '     Running `target/debug/hello_rust`', 'Hello, world!'], 'A real run with cargo 1.100.1')}
<h3>Four lines from nothing to a program</h3>
<p>Read what happens here slowly, since you will do it for every program from now on.</p>
<p><code>cargo new hello_rust</code> creates a folder with that name. There is already a small program in it that prints &ldquo;Hello, world!&rdquo;, so you can see right away whether everything works.</p>
<p><code>cd hello_rust</code> goes into the folder. Forgetting this is the most common slip on the first day. Then cargo says that it could not find <code>Cargo.toml</code>.</p>
<p><code>cargo run</code> does everything else. &ldquo;Compiling&rdquo; means that it is being translated. &ldquo;Finished&rdquo; says that it worked, how long it took and in which form: <code>dev</code> stands for development, built quickly and not made fast. &ldquo;Running&rdquo; shows which file is being started. And only the last line comes from your program.</p>
{show('Cargo.toml', '[package]\nname = "hello_rust"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]', {1: 'This file is the recipe of the package.', 2: 'The package name. The program file gets this name.', 3: 'Your version, in semantic versioning: major.minor.patch.', 4: 'The Rust edition. 2024 is the newest, stable since Rust 1.85 in February 2025.', 6: 'Crates you depend on go here. cargo add fills it in for you.'}, 'toml')}
{run('hello')}
{viz('rsbuild')}
<h3>Following the stations</h3>
<p>In the animation you can enter a name for the project and choose a command. Play <code>cargo run</code> first. Cargo reads the recipe, fetches what is missing, calls <code>rustc</code>, has the pieces joined together, and starts the result.</p>
<p>Now set the command to <code>cargo check</code>. The path is shorter: after the checking it is over, and no program is made. This is why <code>check</code> is so much quicker. Then tick the box &ldquo;Crates already downloaded and compiled once&rdquo; and play it again. The station with the downloads is skipped. This is the reason why the first build of a project with many packages takes a minute and the second one second.</p>
{table(['File or folder', 'What it is'], [
    ['<code>Cargo.toml</code>', 'The package settings and dependencies (you edit it)'],
    ['<code>Cargo.lock</code>', 'Exact versions of every crate used, written by Cargo. Commit it for programs'],
    ['<code>src/main.rs</code>', 'The program. Execution starts at <code>fn main()</code>'],
    ['<code>src/lib.rs</code>', 'A library crate instead, made by <code>cargo new --lib</code>'],
    ['<code>target/</code>', 'Everything Cargo builds. Never commit it (it is in .gitignore)'],
])}
<h3>Two files that look alike</h3>
<p><code>Cargo.toml</code> and <code>Cargo.lock</code> get mixed up often. In the first you write what you would like: &ldquo;flour, any from version 1&rdquo;. In the second Cargo writes what it really took: &ldquo;flour, version 1.0.228, with this fingerprint&rdquo;. You change the first by hand, never the second.</p>
<p>The second file has a purpose that only shows up later. If a colleague builds your program half a year from now, Cargo takes exactly the versions from the list, even if there are newer ones by then. So everyone has the same program. That is why the file belongs in the version control as well.</p>
<p>The folder <code>target</code>, on the other hand, holds everything that was built. It can grow to several gigabytes. You may delete it at any time, since Cargo makes it again.</p>
''', kw=['cargo new', 'cargo run', 'Cargo.toml', 'Cargo.lock', 'edition 2024', 'target'])

K.lesson('commands', 'Cargo commands you use every day', f'''
<h3>The rough draft and the clean copy</h3>
<p>When you write an application, you make notes first. Handwriting does not matter then. You only want to see whether the thoughts are right. When everything fits, you write it out neatly once, and this takes longer.</p>
<p>Cargo knows both. <code>cargo build</code> makes the draft: quickly built, with many extra notes for finding mistakes, and slow when it runs. <code>cargo build --release</code> makes the clean copy. The compiler then takes a lot of time for thinking about how each piece can be done faster.</p>
<p>And before the draft there is <code>cargo check</code>. This is like reading over your own sentence without writing it down. The compiler only says whether everything is right.</p>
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
<h3>A usual hour</h3>
<p>This is what an hour of work looks like in practice. You write five lines and type <code>cargo check</code>. It finds a mistake. You repair it, check again, and now it is quiet. You type <code>cargo run</code> and look at whether the program does what you wanted. After three or four rounds you type <code>cargo fmt</code>, which makes the layout tidy, and <code>cargo clippy</code>, which gives you tips like an experienced colleague looking over your shoulder. At the very end <code>cargo test</code>, and then you save the state.</p>
<p>Let us estimate what <code>check</code> saves. Say a build takes 8 seconds in a medium project and a check takes 2. If you look 60 times in a day, that is 480 seconds against 120, so six minutes less waiting. The minutes are not the point. After 2 seconds your thoughts are still on the code. After 8 seconds you have reached for your telephone.</p>
{run('env')}
<h3>What the small program tells you</h3>
<p>These four values are fixed at the moment of building. <code>linux</code> and <code>x86_64</code> are the system and the kind of processor. &ldquo;debug build: true&rdquo; says that this is the draft version. If you build with <code>--release</code>, <code>false</code> stands there. And 8 bytes for the pointer size means that this is a 64 bit computer, because 8 times 8 is 64. On your computer other things may stand in the first two lines, for example <code>macos</code> and <code>aarch64</code>.</p>
{note('Always measure speed with a release build. A debug build keeps extra checks and skips optimisation, so it can be 10 to 100 times slower for heavy maths.', 'warn')}
''', kw=['cargo check', 'cargo build', 'release', 'cargo test', 'cargo fmt', 'cargo clippy', 'cargo add'])

K.lesson('game', 'A first real program: a guessing game', f'''
<h3>Guess what I am thinking of</h3>
<p>Children play this in the car. One thinks of a number between 1 and 100, the others guess, and the answer is only ever &ldquo;too big&rdquo; or &ldquo;too small&rdquo;. After a few rounds somebody notices the trick: always go for the middle. With 100 numbers seven guesses are always enough that way, because 2 multiplied by itself seven times is 128, and that is more than 100.</p>
<p>The game is a good first program, because everything that a real program needs is in it. It asks something. It has to deal with nonsense. It makes a decision. It repeats itself, and it knows when it is finished.</p>
{run('guess')}
<h3>Going through the round that was played</h3>
<p>For the recording four answers were typed in: 50, hello, 25 and 37. The secret number is 37.</p>
<p>At 50 the program says &ldquo;too big&rdquo;. At <code>hello</code> it says &ldquo;please type a number&rdquo;. And now look at the end: &ldquo;You needed 3 tries&rdquo;, although four lines were typed. The word was not counted. The reason stands in the code. <code>tries += 1</code> comes after the check, and with nonsense the program jumps back to the beginning at <code>continue</code> before it gets there.</p>
<p>At 25 it says &ldquo;too small&rdquo;, at 37 it is right, and <code>break</code> ends the loop.</p>
{steps('What each part does', [
    '<code>use std::io;</code> brings the input and output module into scope.',
    '<code>let mut line = String::new();</code> makes an empty, changeable String to hold what you type.',
    '<code>read_line(&amp;mut line)</code> lends the String to read_line so it can fill it in.',
    '<code>line.trim().parse()</code> removes the Enter key and tries to turn the text into a number.',
    '<code>match</code> handles both results: Ok gives the number, Err prints a hint and <code>continue</code> asks again.',
    '<code>break</code> leaves the loop when the guess is right.',
])}
<h3>The three hard places</h3>
<p><code>String::new()</code> makes an empty text that can grow. The word <code>mut</code> in front of <code>line</code> says that it may be changed. Without it Rust would not allow anything to be written into it.</p>
<p><code>&amp;mut line</code> is the lending that you know from the library in chapter 1.1. The function <code>read_line</code> gets the text for a moment, writes into it and gives it back. It does not become its owner.</p>
<p><code>parse()</code> tries to make a number out of text. This can go wrong, and so it does not give back a number but a parcel with two possible labels: <code>Ok</code> with the number inside, or <code>Err</code> with the reason. <code>match</code> looks at the label. You cannot simply forget the case with the word &ldquo;hello&rdquo;, as the program would not be built then.</p>
<p>And why <code>trim()</code>? When you type 50 and press Enter, the Enter key is also in the text, as an invisible character at the end. <code>trim</code> cuts it off. If you leave it out, then every one of your numbers is nonsense to the program, and you will search for a while.</p>
{lab('make it random', '<p>In your own project run <code>cargo add rand</code>, then replace the secret line with <code>let secret = rand::random_range(1..=100);</code> (rand 0.9 or newer). Run <code>cargo run</code> and play a few rounds.</p>')}
{compiler('If you forget <code>mut</code> on <code>line</code>, rustc says error[E0596]: cannot borrow line as mutable, and suggests adding mut. Read the help line at the bottom of each error first.')}
''', kw=['guessing game', 'read_line', 'parse', 'match', 'loop', 'stdin'])

K.lesson('channels', 'Toolchains, editions and the Playground', f'''
<h3>The test kitchen of a restaurant</h3>
<p>A restaurant has a menu that you can rely on. Next to it there is a small card, &ldquo;from next month&rdquo;, with dishes that are nearly finished. And in the back somebody is trying something out every evening, and sometimes it cannot be eaten.</p>
<p>These are the three channels of Rust. Stable is the menu. Beta is what becomes the menu in six weeks. Nightly is made fresh each night from the latest state. If you do not know which one you need, then you need stable. Nightly is for people who want to try out something that has not been decided yet, and it can change or disappear.</p>
{table(['Idea', 'What it means', 'Command or setting'], [
    ['stable', 'The released version, new every 6 weeks', '<code>rustup default stable</code>'],
    ['beta', 'Next release, for testing', '<code>rustup toolchain install beta</code>'],
    ['nightly', 'Experimental features behind #![feature]', '<code>cargo +nightly build</code>'],
    ['Pin a project', 'Use a fixed toolchain for one folder', 'A file <code>rust-toolchain.toml</code>'],
    ['Edition', 'Opt in language changes: 2015, 2018, 2021, 2024', '<code>edition = "2024"</code> in Cargo.toml'],
    ['Docs offline', 'The book and standard library docs on your computer', '<code>rustup doc --book</code>'],
])}
<h3>Editions, or how a language can change its mind</h3>
<p>Now and then people notice that something in a language was not chosen well. If you change it, old programs break. If you leave it, everyone has to live with it for ever. Python went through this around 2008: the step from version 2 to version 3 occupied people for more than ten years.</p>
<p>Rust has found a way that is friendlier. Each project writes in <code>Cargo.toml</code> which edition it speaks, for example <code>edition = "2024"</code>. The compiler knows all of them. An old project says 2018 and continues to be understood as it was meant in 2018. A new one says 2024 and gets the new rules. And both can be used together in one program.</p>
<p>Think of spelling reforms. A book from the time before is still on the shelf, and everyone can read it. Only new books are printed with the new rules. Nobody had to print the old ones again.</p>
<h3>A second example: the fabric printers in Jaipur</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Farida runs a small printing workshop for fabrics in Jaipur with six employees. For the stock of fabrics somebody in the family has written a little program in Rust, and now it is to run on three computers.</p>
<p>On the first computer everything works. On the second a message says &ldquo;linker not found&rdquo;. Farida is told on the telephone that the C++ tools are missing on this Windows computer, installs them, and it runs. On the third one an older version of Rust has been lying around for two years. Here <code>rustup update</code> is enough.</p>
<p>A week later the program behaves differently on one computer. It turns out that there somebody had deleted the file <code>Cargo.lock</code> because it looked superfluous. Cargo then looked for the newest version of every package, and one of them rounds differently. With the original file back in the folder, all three calculate the same again.</p>
<p>And the last thing: on the slowest computer the evaluation of the year takes 40 seconds. Somebody had only ever started it with <code>cargo run</code>. With <code>cargo run --release</code> it takes 2. The program was the same. It had only been the rough draft.</p>
<p>Four small stories, four ideas from this chapter: the linker, the updating, the list with the exact versions, and the clean copy.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>rustup installs Rust, cargo builds and runs your project, and rustc is the compiler underneath.</p>',
    '<p>Cargo reads Cargo.toml, resolves dependencies into Cargo.lock, and calls rustc once per crate. Debug and release are two profiles with different optimisation levels.</p>',
    '<p>rustc works in stages: parsing to an AST, macro expansion, HIR, type checking, MIR with the borrow checker, then LLVM IR and machine code. cargo check stops after the MIR checks, which is why it is fast.</p>',
    '<p>Incremental compilation and the query system let rustc reuse earlier work. Projects such as the Cranelift backend (rustc_codegen_cranelift) and the parallel front end aim to cut compile times further.</p>')}
<h3>A wrong belief: I have to update every six weeks</h3>
<p>A new version comes every six weeks, but nobody forces you to take it. Your program from last year still works. Many companies update every three or four months, and that is perfectly reasonable.</p>
<p>The opposite is worth avoiding: never updating. After two years there are 17 versions between you and the present, some new packages can no longer be used, and guides show commands that you do not have. A look at <code>rustup update</code> every couple of months is a good habit. It takes about a minute.</p>
''', kw=['stable', 'beta', 'nightly', 'edition', 'rust-toolchain.toml', 'rustup doc'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: create a project with <code>cargo new</code>, change the text in it to a greeting for somebody you know, and let it run. Then delete one bracket on purpose and read the message. After that put it back. With this you have already seen the complete cycle that you will go through ten thousand times.</p>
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
