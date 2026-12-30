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
        ("Backend", vec!["ownership", "traits", "async", "Tokio", "axum", "sql", "testing"]),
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
<h3>Where the bricks are</h3>
<p>If you walk through a town, you see shops, houses, people. You do not see the water pipes. They only occur to you when they are broken. The people who lay them are rarely in the newspaper, and there is always work for them.</p>
<p>Rust is mostly in the pipes. You use it every day without noticing. When you open a web page, there is a good chance that it comes to you through a server written in Rust. If you have an Android phone, parts of it are in there. This chapter shows where these places are, what is asked of people who work there, and how you get there from here.</p>
{scene('Real results from real teams', '<p>On 13 November 2025 Google reported that memory safety bugs had fallen below 20 percent of all Android vulnerabilities for the first time, as new code moved to Rust. Their Rust code had about 1000 times fewer memory safety bugs per million lines than their C and C plus plus code, changes were rolled back about 4 times less often, and Rust changes spent about 25 percent less time in code review. On 10 December 2025 the Linux kernel maintainers agreed that Rust in the kernel is no longer an experiment but a core part of the kernel that is here to stay.</p>')}
<h3>What the numbers mean</h3>
<p>The three numbers from Google are worth a second look, because they are about different things.</p>
<p>A thousand times fewer memory mistakes per million lines is about safety. This is what everyone expected. Rolled back four times less often is about calm. When a change is delivered and something breaks, it is taken back, and somebody&rsquo;s evening is ruined. With Rust this happens less often, and it has nothing to do with memory. The compiler simply finds more beforehand. And a quarter less time in review is about people. Whoever checks the change of a colleague no longer has to ask who releases this memory, and can think about whether the idea is good.</p>
<p>So companies do not take Rust only because it is fast. They take it because what has been finished stays finished.</p>
{table(['Where', 'What runs on Rust', 'Why they chose it'], [
    ['Amazon Web Services', 'Firecracker, the tiny virtual machines behind Lambda and Fargate', 'Start in milliseconds with strong isolation'],
    ['Cloudflare', 'Pingora, the proxy that serves a large share of their traffic', 'Speed and fewer crashes than the old C proxy'],
    ['Discord', 'The Read States service, moved from Go in 2020', 'No garbage collector pauses, steady fast replies'],
    ['Google Android', 'New system code: Bluetooth, keystore, firmware parts', 'Far fewer memory safety bugs'],
    ['Linux kernel', 'Drivers, including GPU drivers', 'Safer drivers, now a permanent part of the kernel'],
    ['Microsoft', 'Parts of Windows and Azure', 'Memory safety in core components'],
])}
<h3>The common pattern</h3>
<p>Go through the table and ask what these places have in common. They are pieces that a great many others stand on. A mistake there does not affect one screen but a million of them. They run all the time and with a lot of load, so that every saved core counts in money. And they used to be written in C or C++, or in Go and Java where the pauses of the garbage collector got in the way.</p>
<p>The reverse is just as useful to know. A website for a hairdresser, a form for the holiday planning, an evaluation that runs once a month: there Rust would work, but nobody would pay for the additional time. If somebody tells you that everything should be written in Rust, be careful. A good craftsperson knows more than one tool.</p>
{note('In February 2024 the White House Office of the National Cyber Director published a report asking software makers to move to memory safe languages, and named Rust among them. Governments and big buyers now ask about memory safety when they choose software.', 'tip')}
''', kw=['Rust jobs', 'Android', 'Linux kernel', 'Firecracker', 'Cloudflare Pingora', 'Discord', 'memory safety', 'ONCD'])

K.lesson('roles', 'Kinds of Rust jobs and what they ask for', f'''
<h3>Many trades on one building site</h3>
<p>On a building site there are electricians, plumbers and carpenters. All of them can read a plan, use a spirit level and work safely. This is the common part. Then each has their own box of tools, and nobody expects a plumber to know how to wire a fuse box.</p>
<p>With Rust jobs it is just the same. Ownership, traits, errors and tests are asked of everyone. After that the ways part.</p>
{run('match')}
<h3>How far away are you</h3>
<p>The program compares what you can do with what three adverts ask for. For the backend seven things are asked for, and you have four of them: ownership, traits, async and testing. 4 divided by 7 is 57 percent. Tokio, axum and sql are missing.</p>
<p>For command line tools you have all five. For devices three out of six, 50 percent.</p>
<p>Do not look at the percentage first. Look at the list behind it. &ldquo;Not suitable&rdquo; is a feeling and &ldquo;Tokio, axum, sql&rdquo; is a plan for the next six weeks. And note that with the backend all three missing things belong together, so that one single project covers them.</p>
<p>You can do this with real adverts. Put in five that appeal to you, and count which words occur in at least three. Those are the ones that matter. The rest are wishes.</p>
{table(['Role', 'Daily work', 'Extra skills and crates', 'Chapters here'], [
    ['Backend developer', 'APIs, services, queues', 'tokio, axum, serde, sqlx, tracing', 'Async, Web, Databases'],
    ['Systems and infrastructure', 'Databases, proxies, storage, networking', 'tokio, unsafe, atomics, profiling', 'Shared state, Unsafe, Performance'],
    ['Embedded engineer', 'Firmware for devices and cars', 'no_std, embedded-hal, Embassy, probe-rs', 'Embedded, Unsafe'],
    ['Tools developer', 'Command line tools, build tools, linters', 'clap, serde, rayon', 'CLI tools, Cargo'],
    ['WebAssembly developer', 'Fast code in the browser and at the edge', 'wasm-bindgen, wasm-pack', 'WebAssembly'],
    ['Security engineer', 'Rewriting risky C parts, reviewing unsafe code', 'FFI, fuzzing, Miri', 'Unsafe, Testing'],
])}
<h3>Reading an advert</h3>
<p>An advert describes a person who does not exist. It is a wish list to which five people in the team have each added something. With &ldquo;must have&rdquo; they mostly mean it. With &ldquo;nice to have&rdquo; and with the number of years they mean it much less.</p>
<p>As a rough guide, if you can do the core and about half of the rest, apply. The worst thing that can happen is a no, and you would have had that anyway without applying.</p>
<p>Many Rust jobs do not even have the word Rust in the title. They are called &ldquo;backend engineer&rdquo; or &ldquo;platform engineer&rdquo;, and Rust is in the fourth line. So search for the word in the text, and not only in the heading.</p>
{viz('rspath')}
<h3>Your own way</h3>
<p>In the animation you choose under &ldquo;I want to work on&rdquo; what appeals to you, and under &ldquo;Hours per week&rdquo; how much time you have. The first three stages are the same for everyone, 18, 24 and 32 hours. Then come the chapters that this role needs in addition, and at the end a project.</p>
<p>With the backend and 8 hours a week it is 126 hours and about 16 weeks. Set the hours to 4, and it becomes about 32 weeks. That sounds long. But it is one evening and a bit per week, and in a little over seven months you have a finished project to show.</p>
<p>Then choose a different role and compare the first three stages. They do not change. So you do not have to decide today. You have at least 74 hours until the paths part.</p>
{note('Developer surveys show how far Rust has come. In the Stack Overflow Developer Survey 2025 Rust was the most admired language for yet another year, at 72 percent, and 14.8 percent of all respondents had done extensive work with it in the past year. In the survey of 2026 the share of users rose to 18 percent, which put Rust ahead of PHP and Go, and 67 percent of its users want to go on working with it. In JetBrains’ Rust survey for 2025, 26 percent of Rust developers already used it in professional projects.', 'tip')}
''', kw=['Rust developer', 'backend', 'embedded engineer', 'systems engineer', 'job post', 'skills', 'Stack Overflow survey'])

K.lesson('plan', 'A study plan that fits your week', f'''
<h3>The garden after work</h3>
<p>Two neighbours want to dig up their gardens. One takes a Saturday, digs for ten hours, has a bad back for a week and does not touch the spade again. The other digs one square metre each evening. After a month the second is done.</p>
<p>With learning it is stronger still, because in between, while you sleep, the brain sorts what it heard. Three times two hours is more than once six. And whoever was gone for a week spends the first hour finding out where they were.</p>
{run('plan')}
<h3>Weeks and not wishes</h3>
<p>The program divides the hours up into weeks. After 18 hours the foundations are finished, that is week 3, because 18 divided by 8 is a little more than 2. After 42 it is week 6, after 74 week 10, after 106 week 14, after 126 week 16.</p>
<p>The function <code>div_ceil</code> rounds up, and this is not a trifle. 74 divided by 8 is 9.25. Whoever says &ldquo;week 9&rdquo; has promised something that they cannot keep, by exactly two hours. This is how most plans fall apart: not because of one big mistake, but because of ten small roundings in the wrong direction.</p>
{mem('div_ceil rounds a division up: 74 hours at 8 hours a week is 9.25 weeks, which means the part ends in week 10. Integer division alone would round down and promise a week too early.')}
<h3>Put in some air</h3>
<p>Real life does not know a plan with 16 weeks in a row. You get ill, the family visits, at work there is a lot going on. Add a quarter. 16 weeks become 20. If you are done earlier, be pleased. If not, you are on time and not &ldquo;behind&rdquo;, and this difference decides more often than talent whether somebody gives up.</p>
{steps('Make the plan stick', [
    'Pick fixed study slots, for example three evenings of 2 hours and 2 hours at the weekend.',
    'Finish each chapter with its practice file: run <code>cargo test</code> until every test passes.',
    'Keep a learning log in a GitHub repository, one short note per chapter.',
    'Every two weeks build something tiny with what you learned, even a 50 line program.',
    'When you get stuck for more than 30 minutes, ask on users.rust-lang.org or the Rust community Discord, with the full compiler error.'])}
<h3>When it gets stuck</h3>
<p>Everyone gets stuck, and in Rust mostly at the same place: in the second or third week, with borrowing. The compiler says no, you change something, it says no again. Many give up here and believe that they are not made for it.</p>
<p>It is the opposite. In other languages the same mistakes would have got through, and you would have met them months later without knowing where they came from. Here you meet them all in the first four weeks. After that the curve becomes flat, and it is quiet for a long time.</p>
<p>What helps: read the message to the end, including the line with &ldquo;help&rdquo;. Copy the values with <code>clone</code> for now, go on and tidy up later. Make the example smaller until it fits on one screen. And ask, with the complete message and with what you have already tried. The Rust forum is known for being friendly to beginners.</p>
''', kw=['study plan', 'div_ceil', 'learning log', 'practice', 'hours per week'])

K.lesson('portfolio', 'A portfolio that gets interviews', f'''
<h3>The chair in the workshop window</h3>
<p>A young carpenter is looking for a job. They can write &ldquo;I can build furniture&rdquo; in the letter. Or they put a chair on the table. The master sits down on it, wobbles, turns it over and looks at how the joints were glued. After two minutes they know more than after two pages.</p>
<p>A project is your chair. And just like the master, people will not only look at whether it stands. They turn it over.</p>
{table(['Project', 'Shows that you can', 'Built from these chapters'], [
    ['A grep like tool published on crates.io', 'Handle files, errors and arguments, publish a crate', 'CLI tools, Errors, Cargo'],
    ['A REST API with axum and SQLite', 'Write async services with a database', 'Async, Web, Databases'],
    ['A multi threaded web crawler', 'Use channels, Arc and Mutex safely', 'Threads, Shared state'],
    ['A key value store over TCP', 'Design a protocol and persist data', 'Async, Design, Performance'],
    ['A sensor logger on a Raspberry Pi Pico', 'Write no_std firmware', 'Embedded'],
    ['An image filter in WebAssembly', 'Share Rust between server and browser', 'WebAssembly, Performance'],
])}
<h3>What they see when they turn it over</h3>
<p>They open the page, and the first thing is the readme. In three sentences: what does it do, who is it for, how do I start it. A picture or a few lines of output. If the start does not work with one command, most stop here.</p>
<p>Then they look into one file, usually the largest. Do they see <code>unwrap()</code> everywhere, or errors that say something. Are the names good. Are there functions with 200 lines. Then they click on the tests and see whether there are any and whether the check is green.</p>
<p>And last they look at the history. A single commit called &ldquo;final version&rdquo; says nothing. Thirty small ones with sentences such as &ldquo;Report the line number when the file is broken&rdquo; show how somebody thinks.</p>
<p>So one project that is finished is better than five that are begun. And one that you use yourself is better than one from a list, because then you know what annoys the users.</p>
{steps('Contribute to open source', [
    'Pick a crate you already use. Read its CONTRIBUTING file.',
    'Look for issues labelled good first issue or E-easy. This Week in Rust lists them every week under Call for Participation.',
    'Comment that you would like to work on it, so nobody does the same work twice.',
    'Fork, make a branch, write the change with a test, and run <code>cargo fmt</code>, <code>cargo clippy</code> and <code>cargo test</code>.',
    'Open a pull request that explains what and why. Reply kindly to review comments, they are how you learn fastest.'])}
<h3>Working on other people&rsquo;s things</h3>
<p>With a contribution to a foreign project you show something that you cannot show on your own: that you find your way around in code you did not write, and that you can work with people you do not know.</p>
{run('issues')}
<h3>Choosing the right one</h3>
<p>The program goes through four tasks. It keeps those which are marked for newcomers and have fewer than five comments. Number 4160 is marked, but there are nine comments, so somebody is already discussing it or working on it. Number 4130 is hard. Two are left, the typo with 0 comments and the better error message with 1.</p>
<p>Take the typo first. It is small, and that is the point. You learn the way without the task getting in your way: copying the project, building, changing, sending, answering the questions. The second one goes more quickly, and there you can concentrate on the content.</p>
<p>And expect to wait. Many of these projects are looked after by people in their free time. Two weeks without an answer do not mean that it was bad. After that you may ask politely once.</p>
''', kw=['portfolio', 'open source', 'good first issue', 'pull request', 'crates.io', 'This Week in Rust', 'GitHub'])

K.lesson('interview', 'Getting ready for Rust interviews', f'''
<h3>Thinking aloud</h3>
<p>A driving examiner does not only want you to stop at the crossing. They want to see that you look to the right. If you have looked and they did not see it, it does not count. That is why driving instructors say: move your head.</p>
<p>In an interview it is the same. Say what you are thinking. "I&rsquo;ll take a <code>HashMap</code> here because I need to look things up often. If the order mattered, I would take a <code>BTreeMap</code>." With these two sentences they know more about you than from the finished code.</p>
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
<h3>How to practise an answer</h3>
<p>Take the first question from the table: what happens to a <code>String</code> that is passed to a function. A short answer is &ldquo;It gets moved&rdquo;. This is correct and says little.</p>
<p>A good answer has three parts. What happens: the function becomes the owner, and the caller can no longer use it. Why: so that there is exactly one who gives the memory back. And what you would do: "If the function only reads, I let it take a <code>&amp;str</code>, so the caller keeps their text."</p>
<p>Say it out loud, to a friend, to the dog, to the mirror. What is clear in your head often comes out as a tangle, and it is better to notice this at home. With each question from the table it should take less than a minute.</p>
<p>Three sentences are always allowed. &ldquo;I don&rsquo;t know, but I would look it up in this place.&rdquo; &ldquo;Let me first ask whether I have understood the task.&rdquo; And &ldquo;I made a mistake here, let me correct it.&rdquo; Whoever has worked with people knows how much these are worth.</p>
<h3>The task at the keyboard</h3>
<p>If you are to write something, begin with the simplest version that works. Use <code>clone</code> if it gets you past an argument with the compiler, and say so: &ldquo;I&rsquo;d get rid of this later.&rdquo; Then write a test. Only then make it nicer.</p>
<p>If the compiler complains, read the message aloud and explain it. This is not a blunder. It is exactly what your working day will look like, and they want to see how you deal with it.</p>
{ladder(
    '<p>Rust is used by Google, Amazon, Microsoft, Cloudflare, Discord and the Linux kernel. It is loved for speed with safety.</p>',
    '<p>Every Rust role shares the same core: ownership, borrowing, traits and errors. Each role adds its own crates.</p>',
    '<p>A realistic study plan, two or three finished projects with tests and CI, and some open source pull requests make a strong application.</p>',
    '<p>In interviews, explain ownership clearly, write clean idiomatic code with good errors, and talk through the trade offs in a project you built.</p>')}
<h3>What the way costs you</h3>
<p>126 hours of learning. Let us add 20 for two contributions to foreign projects and 20 for applications and practising, so it is 166. At 8 hours a week that is almost 21 weeks, and with a quarter on top it is 26, half a year.</p>
<p>In money it is little. The language, the editor, the course and the server for a small project cost nothing or a few euros a month. If you want to try out devices, a Raspberry Pi Pico costs about as much as a lunch.</p>
<p>The real price is the 8 hours a week that you take away from something else. So decide beforehand what that is. Whoever does not decide it takes it from their sleep, and this goes well for about three weeks.</p>
<h3>A second example: the night porter of Szeged</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ildikó Baráth worked as a night porter in a hotel in Szeged, in the south of Hungary. Between two and five in the morning hardly anything happens there. She had once begun to study mathematics and broken it off when her first child came. Now she was 38 and learnt Rust, six hours a week, always during those hours.</p>
<p>After three weeks she was stuck. She wanted to go through a list and remove things from it at the same time, and the compiler did not let her. For four nights. In the fifth she wrote to the forum, with the whole message. Somebody answered in 20 minutes: "Look at <code>retain</code>." It was one line. She was annoyed at first about the four nights, and then she wrote the rule on the whiteboard at reception: after 30 minutes, ask.</p>
<p>For her project she did not take one of the lists on the internet. In the hotel the handover between the shifts was a book in which everyone wrote as they pleased, and things got lost. The guest in room 14 needs a taxi at five. The boiler on the second floor hisses. She built a small program for it with axum and SQLite: entries with a room, a time and a tick for &ldquo;done&rdquo;, and whatever is not ticked appears in red for the next shift.</p>
<p>It took her eleven weeks and not three. For the first month she was the only one who used it. Then a colleague forgot the book at home, and everybody had to use the program. After that nobody wanted the book back. From the comments of her colleagues she learnt more than from any chapter: that the tick was too small for thumbs, that nobody reads long texts at night, that you have to be able to undo things.</p>
<p>She fixed a typo in the documentation of a package that she used. Then a misleading error message. The third change was turned down, with a friendly reason, and she understood it.</p>
<p>She sent 23 applications. 15 did not answer, 5 said no, 3 invited her. In the second interview she was asked why there was no <code>unwrap</code> in her program. She told them about the night on which it had crashed because somebody had typed &ldquo;14b&rdquo; as the room number, and she had been called at home at three. They laughed, and after that it was a conversation and no longer an examination.</p>
<p>It became a company that makes software for the timetables of trams. In the advert there had been &ldquo;three years of experience with Rust&rdquo;. She had one year and four months, and a book that nobody missed any more.</p>
<h3>A wrong belief: you have to know everything first</h3>
<p>Many people put off applying. First the chapter about macros, then unsafe, then async properly. There is always one more.</p>
<p>Nobody knows all of Rust. People who have worked with it for years look up how a lifetime in a trait is written. In most teams there are one or two who write macros, and the others use them. What you need is the core, so that you can write it without thinking, one field in which you have built something, and the ability to find out the rest.</p>
<p>You learn the remaining part faster at work than at home, because there somebody sits beside you who already knows it. So the question is not whether you are finished. It is whether you can begin.</p>
''', kw=['interview', 'Send and Sync', 'ownership questions', 'coding task', 'trade offs'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Rust is in the pipes: in clouds, browsers, phones, kernels and devices, wherever a mistake is expensive and speed costs money. All the jobs share the same core, and the rest is one box of tools for each trade. Plan in hours per week, round up and add a quarter. Finish one project that somebody uses. And in an interview, move your head so that they see you looking.</p>
<p>With this chapter the course is at its end. You began with a program that printed one line, and you now know what is behind a <code>Vec</code>, a thread, a request and a blinking light.</p>
<p>Something for today: look for three job adverts with the word Rust in them, no matter in which town. Write down which words occur in all three. Make a tick next to the ones that you already know. The first one without a tick is your next step.</p>
{recap([
    'Rust runs in <b>Android</b>, the <b>Linux kernel</b>, <b>AWS</b>, <b>Cloudflare</b> and more.',
    'Stack Overflow surveys: <b>most admired</b> language of 2025 at <b>72 percent</b>, used by <b>18 percent</b> in 2026.',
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
