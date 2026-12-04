# Pro level 5.5: Rust careers and the road ahead. Facts come from: the Stack Overflow Developer Survey 2025 (Rust the
# most admired language at 72 percent, used by 14.8 percent of all respondents), JetBrains' Rust Developer Ecosystem
# Survey 2025 (26 percent use Rust in professional projects, systems programming and command line tools at its heart,
# web and backend now common), Google's "Rust in Android: move fast and fix things" (13 November 2025: memory safety
# bugs below 20 percent of Android vulnerabilities for the first time, about 1000 times lower memory safety bug
# density than C and C++, 4 times lower rollback rate, 25 percent less time in code review), LWN's "The (successful)
# end of the kernel Rust experiment" (10 December 2025), the White House ONCD report "Back to the Building Blocks"
# (February 2024), AWS's Firecracker paper (NSDI 2020, used by Lambda and Fargate), Discord's 2020 post "Why Discord
# is switching from Go to Rust" and Cloudflare's Pingora posts (2022, open sourced 2024). Every program is compiled
# and run with rustc 1.100.1 when the page is built.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-careers')
K = RKit()

K.code('match', r'''
use std::collections::{BTreeSet, HashMap};

fn main() {
    // skills asked for in three typical job posts
    let roles: HashMap<&str, Vec<&str>> = HashMap::from([
        ("Backend", vec!["ownership", "traits", "async", "tokio", "axum", "sql", "testing"]),
        ("Embedded", vec!["ownership", "traits", "no_std", "unsafe", "embassy", "testing"]),
        ("CLI tools", vec!["ownership", "traits", "clap", "serde", "testing"]),
    ]);
    let mine: BTreeSet<&str> = ["ownership", "traits", "testing", "serde", "clap", "async"].into();

    let mut names: Vec<&&str> = roles.keys().collect();
    names.sort();
    for name in names {
        let need = &roles[*name];
        let have = need.iter().filter(|s| mine.contains(*s)).count();
        let missing: Vec<&str> = need.iter().copied().filter(|s| !mine.contains(s)).collect();
        println!("{name:<10} {:>3}% ready, still to learn: {missing:?}", have * 100 / need.len());
    }
}
''')

K.code('plan', r'''
fn main() {
    // (part of the course, hours with labs)
    let parts = [("Foundations", 18), ("Ownership", 24), ("Abstractions", 32), ("Backend chapters", 32), ("Project", 20)];
    let per_week: u32 = 8;

    let mut total: u32 = 0;
    for (name, hours) in parts {
        total += hours;
        let week = total.div_ceil(per_week);   // round up: a part ends in the week its last hour falls
        println!("{name:<17} {hours:>3} h, finished in week {week}");
    }
    println!("total {total} hours, {} weeks at {per_week} hours a week", total.div_ceil(per_week));
}
''')

K.code('issues', r'''
#[derive(Debug)]
struct Issue {
    number: u32,
    title: &'static str,
    labels: Vec<&'static str>,
    comments: u32,
}

fn main() {
    let issues = vec![
        Issue { number: 4121, title: "Typo in the README", labels: vec!["good first issue", "docs"], comments: 0 },
        Issue { number: 4130, title: "Rewrite the parser", labels: vec!["hard"], comments: 12 },
        Issue { number: 4152, title: "Better error for an empty file", labels: vec!["good first issue", "E-easy"], comments: 1 },
        Issue { number: 4160, title: "Add a --json flag", labels: vec!["good first issue"], comments: 9 },
    ];

    // a good first contribution: labelled for newcomers, and not already crowded
    let mut picks: Vec<&Issue> = issues
        .iter()
        .filter(|i| i.labels.contains(&"good first issue") && i.comments < 5)
        .collect();
    picks.sort_by_key(|i| i.comments);
    for i in picks {
        let word = if i.comments == 1 { "comment" } else { "comments" };
        println!("#{} {} ({} {word})", i.number, i.title, i.comments);
    }
}
''')

K.lesson('where', 'Where Rust is used today', f'''
{talk('Rust started at Mozilla as a way to write a safer web browser. Today it runs inside phones, cloud servers, operating systems and even cars. Companies choose it for the same two reasons again and again: it is as fast as C and C plus plus, and whole families of memory bugs simply cannot happen in safe Rust. Those bugs are the ones attackers love most.')}
{scene('Real results from real teams', '<p>On 13 November 2025 Google reported that memory safety bugs had fallen below 20 percent of all Android vulnerabilities for the first time, as new code moved to Rust. Their Rust code had about 1000 times fewer memory safety bugs per million lines than their C and C plus plus code, changes were rolled back about 4 times less often, and Rust changes spent about 25 percent less time in code review. On 10 December 2025 the Linux kernel maintainers agreed that Rust in the kernel is no longer an experiment but a core part of the kernel that is here to stay.</p>')}
{table(['Where', 'What runs on Rust', 'Why they chose it'], [
    ['Amazon Web Services', 'Firecracker, the tiny virtual machines behind Lambda and Fargate', 'Start in milliseconds with strong isolation'],
    ['Cloudflare', 'Pingora, the proxy that serves a large share of their traffic', 'Speed and fewer crashes than the old C proxy'],
    ['Discord', 'The Read States service, moved from Go in 2020', 'No garbage collector pauses, steady fast replies'],
    ['Google Android', 'New system code: Bluetooth, keystore, firmware parts', 'Far fewer memory safety bugs'],
    ['Linux kernel', 'Drivers, including GPU drivers', 'Safer drivers, now a permanent part of the kernel'],
    ['Microsoft', 'Parts of Windows and Azure', 'Memory safety in core components'],
])}
{note('In February 2024 the White House Office of the National Cyber Director published a report asking software makers to move to memory safe languages, and named Rust among them. Governments and big buyers now ask about memory safety when they choose software.', 'tip')}
''', kw=['Rust jobs', 'Android', 'Linux kernel', 'Firecracker', 'Cloudflare Pingora', 'Discord', 'memory safety', 'ONCD'])

K.lesson('roles', 'Kinds of Rust jobs and what they ask for', f'''
{talk('There is no single Rust job. A backend developer writes web services, an embedded engineer writes code for chips, an infrastructure engineer builds databases and proxies, and a tools developer builds the command line programs other developers use. All of them share the same core: ownership, borrowing, traits and error handling. On top of that each role adds its own crates.')}
{run('match')}
{table(['Role', 'Daily work', 'Extra skills and crates', 'Chapters here'], [
    ['Backend developer', 'APIs, services, queues', 'tokio, axum, serde, sqlx, tracing', 'Async, Web, Databases'],
    ['Systems and infrastructure', 'Databases, proxies, storage, networking', 'tokio, unsafe, atomics, profiling', 'Shared state, Unsafe, Performance'],
    ['Embedded engineer', 'Firmware for devices and cars', 'no_std, embedded-hal, Embassy, probe-rs', 'Embedded, Unsafe'],
    ['Tools developer', 'Command line tools, build tools, linters', 'clap, serde, rayon', 'CLI tools, Cargo'],
    ['WebAssembly developer', 'Fast code in the browser and at the edge', 'wasm-bindgen, wasm-pack', 'WebAssembly'],
    ['Security engineer', 'Rewriting risky C parts, reviewing unsafe code', 'FFI, fuzzing, Miri', 'Unsafe, Testing'],
])}
{viz('rspath')}
{note('Developer surveys show how far Rust has come. In the Stack Overflow Developer Survey 2025 Rust was the most admired language for yet another year, at 72 percent, and 14.8 percent of all respondents had done extensive work with it in the past year. In JetBrains’ Rust survey for 2025, 26 percent of Rust developers already used it in professional projects.', 'tip')}
''', kw=['Rust developer', 'backend', 'embedded engineer', 'systems engineer', 'job post', 'skills', 'Stack Overflow survey'])

K.lesson('plan', 'A study plan that fits your week', f'''
{talk('The biggest reason people stop learning is a plan that does not fit their life. Work out how many hours you really have each week, then plan the course in parts. A small steady pace beats a big burst followed by nothing. The program below works out in which week each part ends.')}
{run('plan')}
{mem('div_ceil rounds a division up: 74 hours at 8 hours a week is 9.25 weeks, which means the part ends in week 10. Integer division alone would round down and promise a week too early.')}
{steps('Make the plan stick', [
    'Pick fixed study slots, for example three evenings of 2 hours and 2 hours at the weekend.',
    'Finish each chapter with its practice file: run <code>cargo test</code> until every test passes.',
    'Keep a learning log in a GitHub repository, one short note per chapter.',
    'Every two weeks build something tiny with what you learned, even a 50 line program.',
    'When you get stuck for more than 30 minutes, ask on users.rust-lang.org or the Rust community Discord, with the full compiler error.'])}
''', kw=['study plan', 'div_ceil', 'learning log', 'practice', 'hours per week'])

K.lesson('portfolio', 'A portfolio that gets interviews', f'''
{talk('Employers want proof that you can finish real work. Two or three solid projects say more than ten half done ones. A solid project has a clear README, tests, continuous integration that runs clippy and the tests on every push, and a release people can install. Writing one useful library or tool that other people actually use is even better.')}
{table(['Project', 'Shows that you can', 'Built from these chapters'], [
    ['A grep like tool published on crates.io', 'Handle files, errors and arguments, publish a crate', 'CLI tools, Errors, Cargo'],
    ['A REST API with axum and SQLite', 'Write async services with a database', 'Async, Web, Databases'],
    ['A multi threaded web crawler', 'Use channels, Arc and Mutex safely', 'Threads, Shared state'],
    ['A key value store over TCP', 'Design a protocol and persist data', 'Async, Design, Performance'],
    ['A sensor logger on a Raspberry Pi Pico', 'Write no_std firmware', 'Embedded'],
    ['An image filter in WebAssembly', 'Share Rust between server and browser', 'WebAssembly, Performance'],
])}
{steps('Contribute to open source', [
    'Pick a crate you already use. Read its CONTRIBUTING file.',
    'Look for issues labelled good first issue or E-easy. This Week in Rust lists them every week under Call for Participation.',
    'Comment that you would like to work on it, so nobody does the same work twice.',
    'Fork, make a branch, write the change with a test, and run <code>cargo fmt</code>, <code>cargo clippy</code> and <code>cargo test</code>.',
    'Open a pull request that explains what and why. Reply kindly to review comments, they are how you learn fastest.'])}
{run('issues')}
''', kw=['portfolio', 'open source', 'good first issue', 'pull request', 'crates.io', 'This Week in Rust', 'GitHub'])

K.lesson('interview', 'Getting ready for Rust interviews', f'''
{talk('Rust interviews usually mix three things: questions about how the language works, a coding task, and a talk about a project you built. The language questions nearly always circle back to ownership. If you can explain clearly why a borrow is rejected and how to fix it, you will do well. This subject has its own page of interview questions with answers, built from the same chapters.')}
{table(['They ask about', 'A typical question', 'Where it is in this course'], [
    ['Ownership', 'What happens to a String when it is moved into a function', 'Ownership'],
    ['Borrowing', 'Why can there be one mutable reference or many shared ones, never both', 'Borrowing'],
    ['Lifetimes', 'What does the a in a lifetime annotation tell the compiler', 'Lifetimes'],
    ['Traits', 'When do you use generics and when a dyn Trait object', 'Traits, Generics'],
    ['Concurrency', 'What do Send and Sync mean, why is Rc not Send', 'Threads, Shared state'],
    ['Async', 'What is a Future and why does nothing happen until it is awaited', 'Async'],
    ['Errors', 'Result or panic, and what does the question mark operator do', 'Errors'],
    ['Unsafe', 'What may an unsafe block do, and what must you promise', 'Unsafe'],
])}
{ladder(
    '<p>Rust is used by Google, Amazon, Microsoft, Cloudflare, Discord and the Linux kernel. It is loved for speed with safety.</p>',
    '<p>Every Rust role shares the same core: ownership, borrowing, traits and errors. Each role adds its own crates.</p>',
    '<p>A realistic study plan, two or three finished projects with tests and CI, and some open source pull requests make a strong application.</p>',
    '<p>In interviews, explain ownership clearly, write clean idiomatic code with good errors, and talk through the trade offs in a project you built.</p>')}
''', kw=['interview', 'Send and Sync', 'ownership questions', 'coding task', 'trade offs'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'Rust runs in <b>Android</b>, the <b>Linux kernel</b>, <b>AWS</b>, <b>Cloudflare</b> and more.',
    'The Stack Overflow survey 2025: <b>most admired</b> language at <b>72 percent</b>.',
    'Every role shares the <b>core</b>: ownership, borrowing, traits, errors.',
    'Show your skill with <b>projects</b>, <b>tests and CI</b>, and <b>open source</b>.',
    'In interviews, <b>explain ownership</b> clearly and talk about trade offs.'],
    'Congratulations, you have reached the end of the Rust course. Try the cheatsheet and the interview questions next.')}
{files('Three tasks: a match score, the weeks a plan needs, and the week each chapter ends.')}
''', kw=['summary', 'recap', 'career'])

K.quiz('e', 'In the Stack Overflow survey 2025, what was Rust?', ['The most used language', 'The most admired language', 'The newest language', 'The slowest language'], 1, 'Most admired.', '72 percent of its users want to keep using it.')
K.quiz('e', 'What did Linux kernel maintainers decide in December 2025?', ['To remove Rust', 'That Rust is no longer experimental and is here to stay', 'To rewrite the kernel in Rust', 'To ban unsafe'], 1, 'Here to stay.', 'LWN reported it on 10 December 2025.')
K.quiz('e', 'Which skill does every Rust role need?', ['Embassy', 'Ownership and borrowing', 'axum', 'wasm-pack'], 1, 'The core.', 'The rest depends on the role.')
K.quiz('m', 'Which AWS project powers Lambda and Fargate?', ['Pingora', 'Firecracker', 'Tokio', 'Servo'], 1, 'Firecracker.', 'Tiny virtual machines that start fast.')
K.quiz('m', 'Why did Discord move a service from Go to Rust?', ['Smaller binaries', 'To avoid garbage collector pauses', 'Licensing', 'Better HTML'], 1, 'No GC pauses.', 'Steady latency.')
K.quiz('m', 'What did Google report about Android in November 2025?', ['Rust made Android slower', 'Memory safety bugs fell below 20 percent of vulnerabilities', 'Android dropped Java', 'C++ was banned'], 1, 'Below 20 percent.', 'For the first time.')
K.quiz('m', 'Which label marks issues for newcomers?', ['wontfix', 'good first issue', 'duplicate', 'blocked'], 1, 'good first issue.', 'Also E-easy in many Rust projects.')
K.quiz('h', 'What makes a portfolio project solid?', ['Many unfinished features', 'A README, tests, CI and a release', 'No tests so it is quick', 'Only screenshots'], 1, 'Finished and checked.', 'Employers want proof you finish.')
K.quiz('h', 'What does u32::div_ceil(74, 8) return?', ['9', '10', '8', '74'], 1, '10.', '9.25 rounded up.')
K.quiz('h', 'Why is Rc not Send, a common interview question?', ['It is too big', 'Its reference count is not atomic, so two threads could corrupt it', 'It uses unsafe', 'It has no Drop'], 1, 'Non atomic count.', 'Use Arc across threads.')
K.quiz('x', 'Which 2024 report asked software makers to move to memory safe languages?', ['A GDPR ruling', 'The White House ONCD report Back to the Building Blocks', 'An ISO standard', 'The Rust Book'], 1, 'ONCD, February 2024.', 'It named Rust among memory safe languages.')

K.calc('e', 'You know 5 of the 7 skills a job asks for. Percent ready, rounded down?', '71', '5 × 100 / 7.', ['500 / 7 = 71.4.', 'Integer division rounds down.', eq('71')], check=71)
K.calc('e', '18 hours of chapters at 8 hours a week. In which week do you finish?', '3', 'Round up.', ['18 / 8 = 2.25.', 'The last hour falls in week 3.', eq('3')], check=3)
K.calc('m', 'Core 74 hours, 8 backend chapters of 4 hours, project 20 hours. Total hours?', '126', 'Add.', ['8 × 4 = 32.', '74 + 32 + 20.', eq('126')], check=126)
K.calc('m', '126 hours at 8 hours a week. How many weeks, rounded up?', '16', 'div_ceil.', ['126 / 8 = 15.75.', 'Round up to 16.', eq('16')], check=16)
K.calc('h', 'C and C++ near 1000 memory bugs per million lines, Rust near 1. How many times fewer?', '1000', 'Divide.', ['1000 / 1.', 'Google reported about 1000 times lower density.', eq('1000')], check=1000)
K.calc('h', 'A 2 hour review drops by 25 percent. How many minutes does it take now?', '90', '75 percent of 120.', ['120 × 0.75.', 'Google saw about 25 percent less review time for Rust.', eq('90')], check=90)

K.assign('percent', 'e', 'How ready am I',
         '<p>Write <code>match_percent(have: &amp;[&amp;str], need: &amp;[&amp;str]) -&gt; u32</code> that returns the percent of needed skills you have, rounded down. If nothing is needed, return 100.</p>',
         '''
fn match_percent(have: &[&str], need: &[&str]) -> u32 {
    todo!()
}
''', [('match_percent(&["traits", "async"], &["traits", "async", "sql", "axum"])', '50'), ('match_percent(&["a"], &["a", "b", "c"])', '33'), ('match_percent(&[], &[])', '100')],
         '''
fn match_percent(have: &[&str], need: &[&str]) -> u32 {
    if need.is_empty() {
        return 100;
    }
    let got = need.iter().filter(|s| have.contains(s)).count();
    (got * 100 / need.len()) as u32
}
''', 'Count the needed skills you have, multiply by 100 before dividing.', '<p>Multiplying first keeps the integer maths exact: 1 × 100 / 3 is 33, while 1 / 3 × 100 would be 0.</p>')
K.assign('weeks', 'm', 'Weeks for a plan',
         '<p>Write <code>weeks_needed(hours: &amp;[u32], per_week: u32) -&gt; Option&lt;u32&gt;</code>: the total hours divided by the hours per week, rounded up. Return None when per_week is 0.</p>',
         '''
fn weeks_needed(hours: &[u32], per_week: u32) -> Option<u32> {
    todo!()
}
''', [('weeks_needed(&[18, 24, 32, 32, 20], 8)', 'Some(16)'), ('weeks_needed(&[10], 5)', 'Some(2)'), ('weeks_needed(&[10], 0)', 'None')],
         '''
fn weeks_needed(hours: &[u32], per_week: u32) -> Option<u32> {
    let total: u32 = hours.iter().sum();
    if per_week == 0 {
        return None;
    }
    Some(total.div_ceil(per_week))
}
''', 'Sum the hours, then divide rounding up, and handle 0 first.', '<p>Checking for 0 first matters: div_ceil by 0 would panic, just like a normal division.</p>')
K.assign('finish', 'h', 'The week each chapter ends',
         '<p>Write <code>finish_weeks(chapters: &amp;[u32], per_week: u32) -&gt; Vec&lt;u32&gt;</code>. Chapters are studied in order. For each chapter return the week its last hour falls in, counting weeks from 1. per_week is never 0.</p>',
         '''
fn finish_weeks(chapters: &[u32], per_week: u32) -> Vec<u32> {
    todo!()
}
''', [('finish_weeks(&[3, 3, 4, 6], 5)', '[1, 2, 2, 4]'), ('finish_weeks(&[8, 8], 8)', '[1, 2]'), ('finish_weeks(&[], 4)', '[]')],
         '''
fn finish_weeks(chapters: &[u32], per_week: u32) -> Vec<u32> {
    chapters
        .iter()
        .scan(0, |total, &h| {
            *total += h;
            Some(total.div_ceil(per_week))
        })
        .collect()
}
''', 'Keep a running total with scan, and round each total up with div_ceil.', '<p>scan is like fold, but it hands out every running value instead of only the last one.</p>')

K.must('Where', 'Android, the Linux kernel, AWS Firecracker, Cloudflare, Discord and Windows all run Rust in production.')
K.must('Why', 'C speed without memory bugs: Google measured about 1000 times fewer memory safety bugs per line.')
K.must('Roles', 'Backend, systems, embedded, tools, WebAssembly and security. All share ownership, borrowing, traits and errors.')
K.must('Proof', 'Two or three finished projects with README, tests, CI and a release, plus open source pull requests.')
K.must('Interviews', 'Explain ownership, borrowing, lifetimes, Send and Sync, async and error handling with small examples.')

T = K.topic(
    slug='rs-careers', topic='rs-careers', step=(1, 'Expert Rust', 'rs-x1', 'Speed, design, small devices and the newest features.', 'Pro'),
    title='Rust careers and the road ahead', short='Careers', badge='5.5', minutes=40,
    lead='Where Rust runs today and why companies choose it, the kinds of Rust jobs and the skills each asks for, a study plan that fits your week, portfolio projects, open source contributions and interview preparation.',
    desc='Rust careers, Rust jobs, Rust developer roles, Stack Overflow survey 2025, most admired language, Android memory safety, Linux kernel Rust, Firecracker, Pingora, Discord, portfolio projects, open source, good first issue, Rust interview preparation, study plan',
    summary='Where Rust is used, roles, plans, portfolio and interviews.',
    keywords=['career', 'jobs', 'portfolio', 'interview', 'open source', 'roles'],
    recap='<p>Rust is used in phones, clouds and operating systems for speed with memory safety. Learn the shared core, add the chapters your role needs, prove it with finished projects, and explain ownership clearly in interviews.</p>',
    added='2026-12-04')
