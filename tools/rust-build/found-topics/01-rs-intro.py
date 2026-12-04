# Foundations 1.1: what Rust is and why people use it. Facts checked on 2026-12-03 against: the Rust blog (Rust 1.0 on
# 15 May 2015, release posts up to 1.100.1 on 27 Nov 2026), the Rust Foundation (founded 8 Feb 2021 by AWS, Google,
# Huawei, Microsoft and Mozilla), Google Security Blog (Android memory safety bugs 76 percent in 2019, 24 percent in
# Sept 2024) and Google's Nov 2025 post (below 20 percent in 2025, 1000 times lower memory safety bug density in Rust,
# 0.2 per million lines against about 1,000 for C and C++), MSRC 2019 (about 70 percent of Microsoft CVEs are memory
# safety), the Stack Overflow 2025 survey (Rust most admired, 72 percent, used by 14.8 percent), Cloudflare's Pingora
# post (Sept 2022, 70 percent less CPU, 67 percent less memory), Discord's 2020 post on Read States, AWS Firecracker
# (2018, Lambda and Fargate), the Linux kernel (Rust support from 6.1 in Dec 2022, "no longer experimental" at the
# Maintainers Summit in Tokyo, Dec 2025) and the White House ONCD report on memory safe languages (Feb 2024).
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-intro')
K = RKit()

K.code('hello', r'''
fn main() {
    // println! is a macro: the ! tells you it is not a normal function
    println!("Hello, Rust!");
    let year = 2015;
    println!("Rust 1.0 came out in {year}.");
}
''')

K.code('moved', r'''
fn main() {
    let name = String::from("Asha");
    let other = name;          // the text now belongs to `other`
    println!("{name}");        // so `name` cannot be used any more
}
''', fail=True)

K.code('index', r'''
fn main() {
    let marks = [72, 85, 90];
    let i = marks.len() + 2;   // 5, past the end
    println!("about to read position {i}");
    println!("{}", marks[i]);  // Rust checks the index and stops safely
}
''', panic=True)

K.code('option', r'''
fn find_user(id: u32) -> Option<&'static str> {
    if id == 42 { Some("Ravi") } else { None }
}

fn main() {
    for id in [42, 7] {
        match find_user(id) {
            Some(name) => println!("user {id} is {name}"),
            None => println!("user {id} not found"),
        }
    }
}
''')

K.code('speed', r'''
fn main() {
    // add up the squares of 1 to 1,000,000 with an iterator chain
    let total: u64 = (1..=1_000_000u64).map(|n| n * n).sum();
    println!("sum of squares = {total}");
    // the same with a plain loop gives the same answer
    let mut t = 0u64;
    let mut n = 1u64;
    while n <= 1_000_000 {
        t += n * n;
        n += 1;
    }
    println!("loop agrees: {}", t == total);
}
''', trace=False)

K.lesson('what', 'What Rust is', f'''
{talk('Rust is a programming language for building fast and reliable software. It is as fast as C and C plus plus, because it compiles straight to machine code and has no garbage collector. But it stops a whole family of memory bugs before the program ever runs. Graydon Hoare started it as a personal project in 2006, Mozilla backed it from 2009, and Rust 1.0 came out on 15 May 2015. Since 2021 the Rust Foundation, started by AWS, Google, Huawei, Microsoft and Mozilla, looks after it. A new stable version comes out every six weeks. In November 2026 that was Rust 1.100.')}
{wwh('A compiled programming language. You write <code>.rs</code> files, the compiler <code>rustc</code> turns them into a program file that runs directly on the computer.',
     'Most serious security bugs in big C and C++ programs are memory bugs. Rust removes those bugs at compile time while keeping C level speed.',
     'Every value has one owner. The compiler tracks owners and borrowed references, and frees memory exactly when the owner goes away. This is called ownership.')}
<p>Think of a school library. In C, anyone can take a book, lend it, throw it away and still try to read it later. Nobody checks. In Rust there is a librarian (the compiler) who keeps a register: who owns each book, who has borrowed it, and when it must come back. The librarian checks the register before the library even opens, so no one reads a book that was already thrown away.</p>
{run('hello')}
{table(['Fact', 'Value'], [
    ['Started by', 'Graydon Hoare, 2006, sponsored by Mozilla from 2009'],
    ['First stable release', 'Rust 1.0, 15 May 2015'],
    ['Release rhythm', 'A new stable release every 6 weeks'],
    ['Latest stable (Dec 2026)', 'Rust 1.100.1, released 27 November 2026'],
    ['Looked after by', 'The Rust Foundation (since February 2021) and the Rust project teams'],
    ['Mascot', 'Ferris the crab. Rust programmers call themselves Rustaceans'],
])}
{note('println! ends with an exclamation mark because it is a macro, code that writes more code at compile time. You will write your own macros in Memory and concurrency 4.3.', 'tip')}
''', kw=['what is Rust', 'history', 'Mozilla', 'Rust Foundation', 'Rust 1.0'])

K.lesson('why', 'Why memory safety matters', f'''
{talk('For decades, programs written in C and C plus plus have suffered from memory bugs: reading memory after it was freed, writing past the end of an array, or two threads changing the same value at once. Microsoft said in 2019 that about 70 percent of its security fixes were memory safety bugs. Google saw the same in Chrome and Android. When Android started writing new code in Rust, memory safety bugs fell from 76 percent of all Android vulnerabilities in 2019 to 24 percent in 2024, and below 20 percent in 2025. In February 2024 the White House asked the software industry to move to memory safe languages.')}
<p>A memory bug is like a hotel that gives out room keys but never checks them. If a guest checks out and keeps the key, they can walk back into a room that now belongs to someone else. That is a use after free bug. Attackers love these bugs because they let them read or change memory they should never touch.</p>
{viz('rsbugs')}
{table(['Report', 'What it found'], [
    ['Microsoft Security Response Center, 2019', 'About 70 percent of the security bugs Microsoft fixed each year were memory safety bugs'],
    ['Google Android, September 2024', 'Memory safety bugs fell from 76 percent of Android vulnerabilities in 2019 to 24 percent in 2024, as new code moved to Rust and Kotlin'],
    ['Google Android, November 2025', 'Below 20 percent for the first time. Rust code had about 1000 times fewer memory safety bugs per line than C and C++ (about 0.2 per million lines)'],
    ['White House ONCD, February 2024', 'Called on software makers to adopt memory safe languages such as Rust'],
])}
{compiler('The program below tries to use a value after giving it away. rustc refuses to build it and points at the exact line. Learn to read these messages: they say what went wrong, where, and often how to fix it.')}
{run('moved')}
{run('index')}
{note('A panic is not a security hole. The program stops on purpose with a clear message, instead of quietly reading memory it does not own.', 'tip')}
''', kw=['memory safety', 'use after free', 'buffer overflow', 'data race', 'Android', 'CVE'])

K.lesson('nonull', 'No null, no garbage collector', f'''
{talk('Rust has no null value. When a value might be missing, Rust uses a type called Option, which is either Some value or None, and the compiler makes you handle both. Tony Hoare, who invented null references in 1965, later called them his billion dollar mistake. Rust also has no garbage collector. A garbage collector is a helper that pauses the program now and then to clean up memory. Rust instead frees each value at a known moment, when its owner goes out of scope. That gives steady speed without pauses.')}
{run('option')}
{versus('How languages manage memory', ['Approach', 'Languages', 'Speed', 'Safety', 'Pauses'], [
    ['Manual (malloc and free)', 'C, C++', 'Very fast', 'Easy to get wrong', 'None'],
    ['Garbage collector', 'Java, Go, Python, C#, JavaScript', 'Fast', 'Safe', 'Yes, sometimes'],
    ['Ownership checked by the compiler', 'Rust', 'Very fast', 'Safe', 'None'],
], 'Rust gets the speed of manual memory with the safety of a garbage collector, by doing the checking at compile time.')}
{scene('Discord and the two minute spikes', '<p>In 2020 Discord explained why its Read States service, which tracks which messages every user has read, moved from Go to Rust. The Go version had latency spikes about every two minutes, caused by garbage collection. The Rust version had no garbage collector, so the spikes went away, and it was faster on average too.</p>')}
{mem('When <code>main</code> ends, each value it owns is dropped in reverse order of creation. For a String that means its heap memory is given back right there. No helper thread, no pause.')}
''', kw=['Option', 'null', 'garbage collector', 'Discord', 'drop'])

K.lesson('who', 'Who uses Rust', f'''
{talk('Rust runs in places where speed and safety both matter. Amazon Web Services built Firecracker in Rust, the tiny virtual machine that runs AWS Lambda and Fargate. Cloudflare replaced its NGINX based proxy with Pingora, written in Rust, and reported about 70 percent less CPU and 67 percent less memory for the same traffic. Linux added Rust support in kernel 6.1 in December 2022, and in December 2025 the kernel maintainers agreed Rust is no longer experimental there. Microsoft ships Rust inside Windows, and Android has millions of lines of it.')}
{table(['Where', 'What runs on Rust', 'Why Rust'], [
    ['AWS', 'Firecracker micro virtual machines behind Lambda and Fargate (2018)', 'Safety and fast start up'],
    ['Cloudflare', 'Pingora, the proxy that handles a large share of its traffic (2022)', 'Less CPU and memory, no crashes from memory bugs'],
    ['Linux kernel', 'Rust support since 6.1 (Dec 2022), drivers such as the Nova GPU work', 'Safer drivers'],
    ['Google Android', 'Bluetooth, networking and other system parts', 'Fewer memory safety bugs'],
    ['Microsoft', 'Parts of Windows, Azure and Office', 'Security'],
    ['Discord, Dropbox, Figma, 1Password', 'Back end services, sync engines, multiplayer servers', 'Speed and reliability'],
    ['Tools you may use', 'ripgrep, uv and ruff for Python, Deno, Zed editor, Tauri apps', 'Fast command line and desktop tools'],
])}
<p>Developers like it too. In the Stack Overflow Developer Survey 2025 Rust was again the most admired language, with 72 percent of its users wanting to keep using it, and 14.8 percent of all respondents had done extensive work in it that year.</p>
{note('Admired is not the same as most used. Python and JavaScript are used by far more people. Rust is growing fastest in systems, cloud infrastructure, security tools and developer tools.', 'warn')}
''', kw=['AWS Firecracker', 'Cloudflare Pingora', 'Linux kernel', 'Android', 'Stack Overflow survey'])

K.lesson('fast', 'Fast like C, friendly like a modern language', f'''
{talk('Rust gives you modern tools: a package manager called Cargo, a large library of packages called crates, pattern matching, iterators and closures, and very helpful error messages. These high level features are zero cost abstractions. That means the iterator chain below compiles to the same machine code as the hand written loop, so writing nicer code does not make the program slower.')}
{run('speed')}
{table(['Feature', 'What it gives you'], [
    ['Cargo', 'One tool to create, build, test, document and publish projects'],
    ['crates.io', 'Over 200,000 open source packages (crates)'],
    ['Strong types and inference', 'Catches mistakes early, but you rarely write types by hand'],
    ['Pattern matching', 'match checks that every case is handled'],
    ['Traits and generics', 'Reusable code without slowing it down'],
    ['Fearless concurrency', 'Data races are compile errors'],
])}
{deep('Zero cost abstractions', '<p>The phrase comes from C++: what you do not use, you do not pay for, and what you do use, you could not hand code any better. In Rust, <code>map</code> and <code>sum</code> are generic functions. The compiler makes a special copy for your exact types (monomorphisation) and inlines it, so the final machine code is a plain loop. You will see this in Building abstractions 3.1.</p>')}
''', kw=['zero cost abstractions', 'Cargo', 'crates.io', 'iterators', 'fearless concurrency'])

K.lesson('howto', 'How to learn Rust well', f'''
{talk('Rust has a reputation for being hard at first. The hard part is learning to think in owners and borrows. Once that clicks, most people find they write fewer bugs in every language. The best way to learn is to read the compiler messages calmly, because they usually tell you exactly what to change. This subject follows the official book called The Rust Programming Language, Rust by Example, the Async book and Google’s Comprehensive Rust course, and adds the crates and tools that real jobs ask for.')}
{steps('A good path through this subject', [
    'Foundations: install Rust, then learn variables, types, functions and loops.',
    'Ownership and data: the three ownership rules, borrowing, structs, enums, collections and errors. Take your time here.',
    'Building abstractions: modules, generics, traits, lifetimes, closures, iterators and tests.',
    'Memory and concurrency: smart pointers, threads, async with Tokio, unsafe and macros.',
    'Real world Rust: build a command line tool, a JSON tool, a web API, a database app and WebAssembly.',
    'Pro level: performance, design patterns, embedded Rust, the newest features and interview revision.',
])}
{ladder(
    '<p>Rust is a language that makes fast programs and checks your work so the program does not use memory wrongly.</p>',
    '<p>Rust compiles to native code with no garbage collector. Ownership and borrowing rules, checked at compile time, prevent use after free, double free, dangling pointers and data races.</p>',
    '<p>The borrow checker enforces aliasing XOR mutability: at any time a value has either many shared references or one mutable reference. Lifetimes make sure references never outlive their data. Unsafe blocks mark the few places where the programmer must uphold these rules by hand.</p>',
    '<p>Formal work such as RustBelt (POPL 2018) proved key parts of the type system and standard library sound. Projects like Miri, Kani and the Ferrocene qualified compiler bring testing and verification for safety critical uses.</p>')}
''', kw=['learning path', 'Rust book', 'compiler errors', 'borrow checker'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Rust</b> is a compiled language with C level speed and no garbage collector. 1.0 came out on 15 May 2015, and 1.100.1 on 27 Nov 2026.',
    '<b>Memory safety</b>: ownership and borrowing stop use after free, double free, out of bounds reads and data races.',
    '<b>No null</b>: a missing value is Option, either Some or None.',
    '<b>Evidence</b>: about 70 percent of Microsoft security bugs were memory bugs. Android went from 76 percent (2019) to under 20 percent (2025) with Rust.',
    '<b>Used by</b> AWS Firecracker, Cloudflare Pingora, the Linux kernel, Android, Windows, Discord and many tools.'],
    'Foundations 1.2: install Rust with rustup and make your first Cargo project.')}
{files('Two warm up tasks: a greeting and a safe lookup that returns Option.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Rust 1.0 was released in', ['2006', '2010', '2015', '2021'], 2, 'The first stable release.', '15 May 2015. Work started in 2006, Mozilla joined in 2009, and the Foundation came in 2021.')
K.quiz('e', 'Why does <code>println!</code> end with an exclamation mark?', ['It shouts', 'It is a macro', 'It is unsafe', 'It returns an error'], 1, 'Not a normal function.', 'Macros end with ! when you call them.')
K.quiz('e', 'Which of these does Rust NOT have?', ['A compiler', 'A garbage collector', 'Pattern matching', 'A package manager'], 1, 'Memory is freed by owners.', 'Each value is dropped when its owner goes out of scope.')
K.quiz('e', 'In Rust, a value that might be missing is written as', ['null', 'undefined', 'Option, which is Some or None', 'zero'], 2, 'No null.', 'The compiler makes you handle None.')
K.quiz('m', 'What does rustc do with the program that prints a String after moving it?', ['Prints junk', 'Crashes at run time', 'Refuses to compile, error E0382', 'Prints an empty line'], 2, 'Compile time check.', 'Borrow of moved value. The bug never runs.')
K.quiz('m', 'Reading <code>marks[5]</code> from an array of 3 with a computed index', ['Reads random memory', 'Panics with index out of bounds', 'Returns 0', 'Wraps around'], 1, 'Bounds are checked.', 'The program stops safely with a clear message.')
K.quiz('m', 'About what share of Microsoft security bugs were memory safety bugs (MSRC 2019)?', ['7 percent', '30 percent', '70 percent', '99 percent'], 2, 'Most of them.', 'Google reported similar numbers for Chrome and Android.')
K.quiz('m', 'Why did Discord move its Read States service from Go to Rust?', ['Go was not free', 'Garbage collection caused latency spikes', 'Rust has more users', 'Go had no maps'], 1, 'Pauses.', 'Without a collector the spikes went away.')
K.quiz('h', 'What is a zero cost abstraction?', ['Free software', 'A high level feature that compiles to code as fast as hand written low level code', 'Code with no comments', 'A feature that is removed in release mode'], 1, 'Iterator chain against a loop.', 'You do not pay at run time for nicer code.')
K.quiz('h', 'Android memory safety bugs as a share of all its vulnerabilities went from 76 percent in 2019 to about', ['70 percent in 2024', '24 percent in 2024', '50 percent in 2024', '0 percent in 2024'], 1, 'Google blog, Sept 2024.', 'And below 20 percent in 2025.')
K.quiz('x', 'Interview: in one sentence, how does Rust get memory safety without a garbage collector?', ['It runs everything in a sandbox', 'The compiler checks ownership, borrowing and lifetimes, so memory is freed exactly once when its single owner goes out of scope and no reference outlives its data', 'It copies every value', 'It uses reference counting for everything'], 1, 'Compile time rules.', 'Reference counting exists (Rc, Arc) but only when you ask for it.')
K.quiz('x', 'Which rule does the borrow checker enforce at any moment for a value?', ['Only one variable may exist', 'Many shared references OR one mutable reference, never both', 'No references at all', 'References must be mutable'], 1, 'Aliasing XOR mutability.', 'You will practise it in Ownership and data 2.2.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Rust 1.0 came out in 2015. How many years later was 2026?', '11', 'Subtract.', ['2026 minus 2015.', 'Count the years.', eq('11 years')], check=11)
K.calc('e', 'A new stable Rust comes out every 6 weeks. How many releases is that in a 52 week year? Give a whole number (round down).', '8', 'Divide and drop the fraction.', ['52 / 6 = 8.67.', 'Only whole releases count.', eq('8 releases, sometimes 9 in a calendar year')], check=8)
K.calc('m', 'A program has 1,000 security bugs and 70 percent are memory bugs. How many memory bugs could Rust have stopped?', '700', 'Percent of the total.', ['70 percent = 0.70.', '1,000 times 0.70.', eq('700')], check=700)
K.calc('m', 'Android memory safety bugs went from 76 percent to 24 percent. By how many percentage points did the share fall?', '52', 'Subtract the shares.', ['76 minus 24.', 'Points, not percent of percent.', eq('52 points')], check=52)
K.calc('h', 'Google estimated 0.2 memory bugs per million lines of Rust and about 1,000 per million lines of C and C++. How many times lower is Rust?', '5000', 'Divide the bigger by the smaller.', ['1,000 / 0.2.', '= 5,000.', eq('5,000 times lower on these numbers (Google rounds it to about 1000 times as a careful estimate)')], check=5000)
K.calc('h', 'Pingora used 70 percent less CPU. If the old proxy needed 100 servers for CPU, about how many does the new one need?', '30', '100 minus 70 percent.', ['70 percent of 100 is 70.', '100 minus 70.', eq('30 servers')], check=30)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('greet', 'e', 'Your first function',
         '<p>Write <code>greet(name: &amp;str) -&gt; String</code> that returns <code>Hello, NAME!</code>. Use <code>format!</code>, which works like <code>println!</code> but gives back a String.</p>',
         '''
fn greet(name: &str) -> String {
    todo!()
}
''', [('greet("Ferris")', '"Hello, Ferris!"'), ('greet("Asha")', '"Hello, Asha!"'), ('greet("")', '"Hello, !"')],
         '''
fn greet(name: &str) -> String {
    format!("Hello, {name}!")
}
''', 'format!("Hello, {name}!") builds the text.', '<p>format! is the String making twin of println!.</p>')
K.assign('lookup', 'm', 'A safe lookup with Option',
         '<p>Write <code>capital(country: &amp;str) -&gt; Option&lt;&amp;\'static str&gt;</code>. Return <code>Some("New Delhi")</code> for "India", <code>Some("Tokyo")</code> for "Japan" and <code>None</code> for anything else. Use <code>match</code>.</p>',
         '''
fn capital(country: &str) -> Option<&'static str> {
    todo!()
}
''', [('capital("India")', 'Some("New Delhi")'), ('capital("Japan")', 'Some("Tokyo")'), ('capital("Mars")', 'None::<&str>')],
         '''
fn capital(country: &str) -> Option<&'static str> {
    match country {
        "India" => Some("New Delhi"),
        "Japan" => Some("Tokyo"),
        _ => None,
    }
}
''', 'The _ arm catches everything else.', '<p>Returning Option instead of a special value forces every caller to think about the missing case.</p>')

K.must('What Rust is', 'A compiled systems language with C level speed, no garbage collector and compile time memory safety. 1.0 on 15 May 2015.')
K.must('Why it matters', 'About 70 percent of big C and C++ security bugs are memory bugs. Rust stops them before the program runs.')
K.must('Ownership idea', 'Every value has one owner and is freed when the owner goes out of scope. Using a moved value is a compile error.')
K.must('No null', 'A missing value is Option (Some or None) and must be handled.')
K.must('Panic is safe', 'An out of bounds index panics with a clear message instead of reading memory it does not own.')
K.must('Who uses it', 'AWS Firecracker, Cloudflare Pingora, the Linux kernel (no longer experimental since Dec 2025), Android, Windows, Discord.')

T = K.topic(
    slug='rs-intro', topic='rs-intro', step=(1, 'Meet Rust', 'rs-f1', 'What Rust is, why it exists, and installing it.', 'Beginner'),
    title='What Rust is and why people love it', short='What Rust is', badge='1.1', minutes=45,
    lead='Where Rust came from, the memory bugs it stops before a program runs, why it has no null and no garbage collector, and the companies that run it.',
    desc='Rust programming language, history, Mozilla, Rust Foundation, memory safety, use after free, buffer overflow, data race, Option, no null, no garbage collector, zero cost abstractions, AWS Firecracker, Cloudflare Pingora, Linux kernel, Android',
    summary='What Rust is, the memory bugs it prevents, and who uses it.',
    keywords=['Rust', 'memory safety', 'ownership', 'Option', 'zero cost'],
    recap='<p>Rust is a fast compiled language whose compiler checks how memory is owned and borrowed, so whole classes of security bugs cannot reach users.</p>',
    added='2026-12-03')
