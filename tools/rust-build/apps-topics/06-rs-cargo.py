# Real world Rust 4.6: Cargo like a pro. Follows the Cargo book (profiles dev and release, opt-level, lto,
# overflow-checks, features and optional dependencies, workspaces, the SemVer caret, tilde and comparison
# requirements, Cargo.lock, cargo add, update, tree, doc, publish), the rustdoc book (doc comments and doc tests),
# the Clippy and rustfmt READMEs, cargo-audit and RustSec. Supply chain incidents: the xz utils backdoor
# (CVE-2024-3094) found on 29 March 2024, and the RustSec advisory of May 2022 about the malicious rustdecimal crate
# that copied the name of rust_decimal. The clippy, rustfmt and cargo test runs below are done with cargo 1.100.1
# when the page is built, so their output is real.
import os
import re
import subprocess
import tempfile
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-cargo')
K = RKit()

LIB = r'''//! Small helpers for a school app.

/// Returns the average of the marks, or None when there are none.
///
/// # Examples
///
/// ```
/// assert_eq!(school::average(&[80, 90]), Some(85));
/// assert_eq!(school::average(&[]), None);
/// ```
pub fn average(marks: &[u32]) -> Option<u32> {
    if marks.len() == 0 {
        return None;
    }
    let total: u32 = marks.iter().sum();
    Some(total / marks.len() as u32)
}

pub fn passed(mark: u32) -> bool {
    let ok = mark >= 40;
    if ok == true { true } else { false }
}
'''


def cargo_runs():
    """Runs clippy, rustfmt --check and cargo test on LIB in a fresh crate. Returns the cleaned terminal lines."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['cargo', 'new', '--lib', '-q', 'school'], cwd=d, check=True)
        p = os.path.join(d, 'school')
        open(os.path.join(p, 'src', 'lib.rs'), 'w').write(LIB)
        clip = subprocess.run(['cargo', 'clippy', '-q'], cwd=p, capture_output=True, text=True).stderr
        fmt = subprocess.run(['cargo', 'fmt', '--check'], cwd=p, capture_output=True, text=True).stdout
        test = subprocess.run(['cargo', 'test', '-q'], cwd=p, capture_output=True, text=True).stdout
    clean = lambda s: [l.rstrip() for l in s.replace(d, '').split('\n')]
    warn = [l for l in clean(clip) if l.startswith('warning:') and 'generated' not in l]
    return warn, [l for l in clean(fmt) if l.startswith(('Diff', '-', '+'))][:8], [l for l in clean(test) if l.strip()]


CLIP, FMT, TEST = cargo_runs()
if len(CLIP) < 2:
    raise SystemExit('expected clippy warnings, got: ' + repr(CLIP))

K.code('overflow', r'''
fn main() {
    let mut level: u8 = 250;
    for _ in 0..10 {
        level += 1;                 // a u8 can only hold 0 to 255
    }
    println!("level {level}");
}
''', panic=True)

K.code('overflowrel', r'''
fn main() {
    println!("debug assertions on: {}", cfg!(debug_assertions));
    let mut level: u8 = 250;
    for _ in 0..10 {
        level += 1;                 // in release, overflow wraps around silently
    }
    println!("level {level}");
    println!("checked_add says: {:?}", 250u8.checked_add(10));
    println!("saturating_add says: {}", 250u8.saturating_add(10));
    println!("wrapping_add says: {}", 250u8.wrapping_add(10));
}
''', flags=['-O'])

K.lesson('why', 'Cargo is more than a build button', f'''
<h3>The caretaker of the house</h3>
<p>In some houses there is a caretaker who does more than change light bulbs. They order the oil in time, know which firm repairs the lift, have a list of all the keys, and check the smoke detectors once a year. As long as they are there, nobody notices how much there is to do.</p>
<p>Cargo is this caretaker. Up to now you have asked for two things, build and run. But it also fetches packages, keeps a list of the exact versions, tests, writes the documentation, checks your style and publishes. In other languages there are five or six separate programs for this, and each team chooses different ones. In Rust everyone uses the same. That is why you can open any project in the world and know how to build it.</p>
{table(['Command', 'What it does'], [
    ['<code>cargo build --release</code>', 'Optimised build into target/release'],
    ['<code>cargo check</code>', 'Type checks without making a program, fastest feedback'],
    ['<code>cargo clippy</code>', 'Over 750 lints that catch mistakes and suggest better code'],
    ['<code>cargo fmt</code>', 'Formats every file the standard way'],
    ['<code>cargo test</code>', 'Unit, integration and documentation tests'],
    ['<code>cargo doc --open</code>', 'Builds HTML docs for your crate and all dependencies'],
    ['<code>cargo tree</code>', 'Shows the full dependency tree'],
    ['<code>cargo update</code>', 'Moves Cargo.lock to the newest allowed versions'],
])}
<h3>Which of them you will really type</h3>
<p>While working, <code>cargo check</code>, all the time. It looks whether everything fits but does not build a program, and so it is finished in a fraction of the time. In a middle sized project this is perhaps 1 second against 8. Most editors run it by themselves as soon as you save.</p>
<p>Before you hand something over: <code>cargo fmt</code>, <code>cargo clippy</code>, <code>cargo test</code>. When you start to work on somebody else&rsquo;s project: <code>cargo doc --open</code>, for this shows you the documentation of all the packages in precisely the versions that are used here. And when somebody asks &ldquo;why do we have this package at all&rdquo;: <code>cargo tree -i name</code> shows who brought it along.</p>
''', kw=['cargo', 'cargo build', 'cargo check', 'cargo clippy', 'cargo fmt', 'cargo doc', 'cargo tree'])

K.lesson('profiles', 'Debug and release profiles', f'''
<h3>Rehearsal and performance</h3>
<p>At a rehearsal the lights are on, the prompter speaks loudly, and whoever makes a mistake is stopped. In the evening it is dark, nobody interrupts, and it runs through. It is the same play.</p>
<p>Cargo has two such settings, and they are called profiles. <code>cargo build</code> is the rehearsal: quickly finished, with additional checks, and slow when running. <code>cargo build --release</code> is the evening: long preparation, and then as fast as possible.</p>
{run('overflow')}
{run('overflowrel')}
<h3>The same program, two endings</h3>
<p>A <code>u8</code> ends at 255. We begin at 250 and add 1 ten times. At the rehearsal the program stops in the sixth round with &ldquo;attempt to add with overflow&rdquo;. In the evening it goes on without a word. After 255 comes 0, and at the end there is a 4.</p>
<p>Which of the two is worse. In the rehearsal it hurts, but you know the place. In the evening the player has suddenly gone from level 255 to level 0, and nobody knows why. That is why it is good that you see it in the rehearsal. Only if your tests never get up to 255, you do not.</p>
<p>The three lines at the end say what you mean, and with this it is the same in both settings. <code>checked_add</code> gives <code>None</code> if it does not fit, <code>saturating_add</code> stays at 255, and <code>wrapping_add</code> begins again at 0. For money and for stocks, take the first one.</p>
{note('When a number may overflow on purpose, say so in code: checked_add returns None, saturating_add stops at the limit, wrapping_add wraps. Then debug and release behave the same.', 'tip')}
{show('Cargo.toml profile settings', '[profile.release]\nopt-level = 3\nlto = "fat"\ncodegen-units = 1\npanic = "abort"\nstrip = true\n\n[profile.release-with-checks]\ninherits = "release"\noverflow-checks = true', {2: 'Maximum optimisation. "s" or "z" optimise for size instead.', 3: 'Link time optimisation across all crates: slower build, faster and smaller program.', 4: 'One unit lets the optimiser see everything at once.', 5: 'Smaller binary, no unwinding on panic.', 6: 'Remove symbols to cut the file size.', 8: 'A custom profile, used with cargo build --profile release-with-checks.'}, 'toml')}
<h3>The screws you can turn</h3>
<p><code>opt-level</code> says how much effort is to be made. 3 is the usual for speed, <code>"s"</code> and <code>"z"</code> are for small files. <code>lto</code> lets the compiler look across the borders of packages, so it can throw out more and put more together. <code>codegen-units = 1</code> means that it does not split up the work among several cores and so sees everything at once.</p>
<p>These two together often bring another 5 to 15 per cent and a file that is a third smaller. In return, building may take twice as long. For a program that you give to other people, that is a good exchange. For a build during working hours it is not.</p>
<p>In between there is a useful middle: for your own code quick building, for the packages of others full effort. <code>[profile.dev.package."*"]</code> with <code>opt-level = 3</code> in it does precisely this. The packages are built only once, and after that your game no longer stutters during the rehearsal.</p>
<h3>Why building takes so long</h3>
<p>People complain that Rust takes a long time to build, and there is something in it. It helps to know where the time goes. The first build has to translate all the packages, 100 of them quickly add up to a minute. After that they lie ready in the folder <code>target</code>, and only your own code gets built. If you delete this folder with <code>cargo clean</code>, you start from scratch. So only do it if you really need the space. It easily grows to 10 gigabytes.</p>
<p><code>cargo build --timings</code> draws a picture of what was built when and for how long. Often it is one single large package that all the others are waiting for. Then you look at whether you need all of its features. The second remedy is dividing your own code into several packages, which comes further down. And the third is not building at all: <code>cargo check</code> is enough to see the errors.</p>
''', kw=['profile', 'release', 'debug', 'opt-level', 'lto', 'overflow-checks', 'checked_add', 'wrapping_add', 'debug_assertions'])

K.lesson('versions', 'Versions, SemVer and Cargo.lock', f'''
<h3>The promise on the packaging</h3>
<p>On a packet of coffee filters it says &ldquo;size 4&rdquo;. You can buy any brand, and they will fit. If one day the manufacturer decides to change the size, they have to write a different number on it. Otherwise you will be standing there in the morning with wet coffee grounds in the pot.</p>
<p>Version numbers in Rust are such a promise. They have three parts, as in 1.4.2. If the last one goes up, something was repaired. If the middle one goes up, something was added. If the first one goes up, something was changed that may break your code.</p>
{viz('rssemver')}
<h3>Which one is taken</h3>
<p>You write <code>1.2.3</code>. That does not mean &ldquo;exactly this one&rdquo;. It means: this one or a newer one, as long as the first number stays the same. From the list in the animation 1.9.0 is chosen. 2.0.0 would be newer but breaks the promise.</p>
<p>Then try <code>~1.2.3</code>, which only allows repairs, and <code>0.2.3</code>. With packages that begin with a zero, the second number takes on the role of the first. The authors are saying with it: we are still trying things out.</p>
{table(['Requirement', 'Allows', 'Example matches'], [
    ['<code>1.2.3</code> (same as <code>^1.2.3</code>)', '&gt;= 1.2.3 and &lt; 2.0.0', '1.2.3, 1.9.0'],
    ['<code>^0.2.3</code>', '&gt;= 0.2.3 and &lt; 0.3.0', '0.2.9, not 0.3.0'],
    ['<code>~1.2.3</code>', '&gt;= 1.2.3 and &lt; 1.3.0', '1.2.8'],
    ['<code>=1.2.3</code>', 'Exactly 1.2.3', '1.2.3 only'],
    ['<code>&gt;=1.2, &lt;1.5</code>', 'A range', '1.4.0'],
])}
{note('For 0.x versions every minor bump counts as breaking, so ^0.2 will never pick 0.3. That is why many crates stay at 0.x while their API settles.', 'warn')}
<h3>The list with the exact numbers</h3>
<p>If everyone in the team builds on a different day, each could get a different version. For this there is <code>Cargo.lock</code>. The first time, Cargo writes down exactly what was chosen, for all 80 packages. From then on it takes these and no others, on every computer, until somebody says <code>cargo update</code>.</p>
<p>So this file belongs in the repository. If a build suddenly does not work any more and nobody has changed anything, look here first. And with <code>cargo build --locked</code> on the build server you make sure that nothing is chosen anew there without anyone noticing.</p>
<h3>Two versions of the same package</h3>
<p>Sometimes package A needs version 1 of something and package B version 2. In many languages that is the end. Rust builds both and keeps them apart. This works, but the program gets larger, and once in a while you see a baffling message: "expected <code>Uuid</code>, found <code>Uuid</code>". Both have the same name, but they come from different versions. <code>cargo tree -d</code> lists all the duplicates.</p>
''', kw=['SemVer', 'semantic versioning', 'caret', 'tilde', 'Cargo.lock', 'cargo update', 'major minor patch'])

K.lesson('quality', 'Clippy, rustfmt and doc tests', f'''
<h3>The colleague who has read a thousand books</h3>
<p>There is a kind of colleague who looks over your shoulder and says: &ldquo;There is a word for that.&rdquo; They are not strict, they have just seen it often. Clippy is this colleague. It knows more than 750 patterns that people write out of habit, and says how one could write it shorter, faster or more clearly.</p>
{show('src/lib.rs', LIB, {1: '//! documents the whole crate.', 3: '/// documents the next item. Markdown works here.', 7: 'This code block is a doc test: cargo test compiles and runs it.', 12: 'Clippy will suggest is_empty().', 21: 'Clippy will flag the comparison with true and the needless if.'})}
{term(['$ cargo clippy'] + CLIP, 'Real clippy output')}
<h3>Three hints for ten lines</h3>
<p>The function works. Even so there are three remarks. <code>marks.len() == 0</code> is called <code>marks.is_empty()</code>. <code>if ok == true</code> says the same thing twice. And <code>if x {{ true }} else {{ false }}</code> is simply <code>x</code>. In the end the whole function <code>passed</code> is a single line: <code>mark &gt;= 40</code>.</p>
<p>None of these was an error. But whoever reads it has less to think about. And among the 750 there are also some that really are errors, for example a lock that is thrown away immediately, or a comparison that can never be true.</p>
<p>You will not agree with each hint. Then write <code>#[allow(clippy::name)]</code> above that place with a sentence on why. This is better than switching it off for the whole project.</p>
{term(['$ cargo fmt --check'] + (FMT or ['(no output: the file is already formatted the standard way)']) + ['$ cargo test'] + TEST, 'Real rustfmt and test output')}
<h3>No arguments about brackets</h3>
<p><code>cargo fmt</code> puts every space where it belongs. You may like a different way better. That does not matter. In a team, not a single minute will ever be spent on it again, and in a review one sees only what has really changed. It is one of the best decisions made around the language.</p>
<p>At the bottom you see the tests. &ldquo;running 0 tests&rdquo; are the ordinary ones, there are none here. &ldquo;running 1 test&rdquo; is the example from the comment. It is run along, and so you can be sure that <code>average(&amp;[80, 90])</code> really gives 85.</p>
{steps('A good routine before every commit', [
    '<code>cargo fmt</code> to format.',
    '<code>cargo clippy --all-targets -- -D warnings</code> so any lint fails the build.',
    '<code>cargo test</code> for unit, integration and doc tests.',
    'Put the same three lines in CI, for example a GitHub Actions workflow, so every pull request is checked.'])}
<h3>Let the machine be the strict one</h3>
<p>These three commands should run on a server for every change, before a human being looks at it. <code>-D warnings</code> makes an error out of every remark, so that they do not pile up. Whoever has 400 warnings no longer sees the 401st.</p>
<p>Have the same thing run on your own computer beforehand, otherwise you wait five minutes each time to learn that a space is missing. A small script <code>check.sh</code> with three lines is enough.</p>
<h3>Documentation that people read</h3>
<p>Three slashes above a function, two slashes with an exclamation mark at the top of a file. More is not needed, and <code>cargo doc</code> makes a page out of it that looks like that of every other package.</p>
<p>What should be in it. One sentence that says what the function does, not how. An example that one can copy. And three headings, if they apply: <code># Errors</code> says when an <code>Err</code> comes, <code># Panics</code> when it crashes, and <code># Safety</code> what one has to promise with an <code>unsafe</code>. These headings are a custom that everyone keeps to, and readers look for them.</p>
<p>If you are too lazy for all of it, write the example. People read this first, and often nothing else. With <code>#![warn(missing_docs)]</code> at the top, the compiler reminds you of every public thing that does not have a sentence yet.</p>
''', kw=['clippy', 'rustfmt', 'cargo fmt', 'doc comments', 'doc tests', 'rustdoc', 'lint', 'CI'])

K.lesson('scale', 'Features, workspaces and the supply chain', f'''
<h3>The toolbox with inserts</h3>
<p>You can buy a toolbox with everything in it, 40 kilos. Or a small one, and for it an insert for electricians, one for plumbers and one for painters. You carry with you what you need.</p>
<p>In a package these inserts are called features. <code>tokio</code> has about a dozen of them. If you only need a timer, you do not have to build along the part for the network.</p>
{show('Cargo.toml of a workspace with features', '[workspace]\nmembers = ["api", "core", "cli"]\nresolver = "3"\n\n# in core/Cargo.toml\n[features]\ndefault = ["json"]\njson = ["dep:serde_json"]\nfast-hash = []\n\n[dependencies]\nserde_json = { version = "1", optional = true }', {2: 'Three crates built together. cargo build -p api builds one.', 3: 'Resolver 3 is the default for edition 2024.', 7: 'Features on unless the user says --no-default-features.', 8: 'Turning on json pulls in the optional serde_json.', 9: 'A feature can just switch code on with #[cfg(feature = "fast-hash")].'}, 'toml')}
<h3>Two things in one file</h3>
<p>At the top is a workspace: three packages that live together. They share one <code>Cargo.lock</code> and one folder for what has been built, so everything only has to be built once. This is the way in which larger projects are divided up: <code>core</code> with the rules, <code>api</code> with the web server, <code>cli</code> with the tool. <code>core</code> knows nothing about the other two.</p>
<p>The benefit shows up when building. If you change something in <code>cli</code>, <code>core</code> does not have to be built again. In a project with 40,000 lines in a single package each change costs perhaps 10 seconds, and in five packages often only 2 or 3.</p>
<p>Below that are the features. One is on by default. Another only switches a piece of code on. One rule is important: features may only add something, never take something away. If two packages in the same program want different features of a third one, both are switched on. A feature &ldquo;without-network&rdquo; would be a trap here.</p>
{scene('Supply chain attacks', '<p>On 29 March 2024 an engineer noticed SSH logins were half a second slower and found a hidden backdoor in xz utils, a compression library used by most Linux systems. A contributor had spent about two years earning trust before slipping it in (CVE-2024-3094). Rust has seen smaller cases: in May 2022 the RustSec team reported a crate called rustdecimal that copied the name of the popular rust_decimal and ran malicious code. Check new dependencies, keep Cargo.lock in version control, and scan regularly.</p>')}
<h3>What you take into the house</h3>
<p>Every package is code by strangers that runs with your rights, and at building time already. In the vast majority of cases these are people who give away their evenings. But it is worth looking before you add one. How many people use it. When was the last version published. Is the name spelled right. How many others does it bring along.</p>
<p>And there is a simple protection: use fewer. Before each new one ask yourself whether twenty lines of your own would do. For encryption, never. For &ldquo;is this number even&rdquo;, always.</p>
{stack([
    ['cargo audit', 'Checks Cargo.lock against the RustSec advisory database', 'Every CI run'],
    ['cargo deny', 'Rules for licences, banned crates and duplicate versions', 'Company projects'],
    ['cargo vet and crev', 'Records which crates people have reviewed', 'High security teams'],
    ['cargo outdated, cargo machete', 'Old or unused dependencies', 'Regular clean ups'],
])}
<h3>Commands of your own</h3>
<p>If something is called <code>cargo-something</code> and can be found on your computer, then you can type <code>cargo something</code>. That is how all the extras in the table work. <code>cargo install cargo-nextest</code> gives you a faster way to run tests, <code>cargo install cargo-watch</code> runs a command each time you save.</p>
<p>For your own project there is a little trick. In the file <code>.cargo/config.toml</code> you can create short forms, for instance <code>ci = "clippy --all-targets -- -D warnings"</code>. After that <code>cargo ci</code> does the same on every computer in the team, and nobody has to look up what the long line was.</p>
<h3>Publishing</h3>
<p>If you want to give something to others, <code>cargo publish</code> is enough. Before that you need three things in <code>Cargo.toml</code>: a description, a licence and the address of the repository. <code>cargo publish --dry-run</code> shows what would be uploaded.</p>
<p>Think about it before you press the button. What has been published cannot be deleted. With <code>cargo yank</code> you can mark a version so that nobody chooses it anew, but it remains there. This is intentional, for otherwise somebody could pull the rug from under a thousand projects by deleting one line. And check that no password is lying in the folder. <code>cargo package --list</code> shows you all the files.</p>
<h3>A second example: the timetable of the narrow gauge railway in Brno</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A group of volunteers in Brno runs a small park railway. For the timetable and the tickets there is a program in Rust, and Dalibor has taken it over from somebody who has moved away.</p>
<p>On the first day it does not build. On the old computer it does. Dalibor finds out that <code>Cargo.lock</code> stands in the list of files that are not stored in the repository. On the new computer newer versions had been chosen, and one of them had broken its promise. They fetch the file from the old computer, and after five minutes it is running.</p>
<p>Then Dalibor runs <code>cargo clippy</code> for the first time, 212 remarks. They do not repair them all in one evening. They let the server only check that it does not get any more, and with each change they tidy up around that place. After four months there are 30 left.</p>
<p>On children&rsquo;s day in June 1,300 people come. At the counter the display shows 20. The counter for the day&rsquo;s guests is a <code>u8</code>. In four years there had never been more than 255 on one day. In the rehearsal the program would have stopped, but at the counter the fast version is running. 1,300 minus five times 256 is 20. All morning the number had kept jumping back to 0, and nobody had understood why. It was changed to a <code>u32</code>, and in the profile for the counter there is now <code>overflow-checks = true</code>. The little bit of speed does not matter to anyone there.</p>
<p>In autumn a helper wants to add a package that can colour texts in the console. It brings 14 others with it. Dalibor asks what it is for. For a green &ldquo;OK&rdquo;. This can be done with a line of ten characters. They leave it out, and the build time stays at 40 seconds.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>cargo build, run, test, fmt and clippy cover daily work.</p>',
    '<p>Release builds are optimised and drop overflow checks. SemVer requirements choose versions, Cargo.lock pins them.</p>',
    '<p>Doc tests keep examples honest. Features switch code on, workspaces group crates.</p>',
    '<p>Tune profiles with lto and codegen-units, publish with cargo publish, and guard the supply chain with cargo audit and cargo deny in CI.</p>')}
<h3>A wrong belief: updating is dangerous, so I leave it</h3>
<p>It is true that something can break with an update. But if you wait for two years, then 80 packages change at once, and nobody finds out which one it was. If you do it once a month, there are three or four each time, and the tests tell you what happened. The dangerous thing is not the step. It is the size of the step.</p>
''', kw=['features', 'optional dependency', 'workspace', 'cargo audit', 'cargo deny', 'supply chain', 'xz', 'RustSec', 'cargo publish'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look at a device or an app on your telephone and find its version number. Then look for the list of changes. Would you have been able to tell from the number alone whether something was repaired, added or changed. With some you would, and with others the number is only decoration. In Rust you may rely on it, and everyone who publishes something should take care that it stays like that.</p>
{recap([
    '<b>Profiles</b>: dev is quick with checks, release is fast without overflow checks.',
    '<b>SemVer</b>: 1.2.3 means ^1.2.3. <b>Cargo.lock</b> pins exact versions.',
    '<b>clippy, fmt and test</b> before every commit and in CI. Doc tests run your examples.',
    '<b>Features</b> and <b>workspaces</b> organise bigger projects.',
    'Guard the <b>supply chain</b> with cargo audit and cargo deny.'],
    'Pro level 5.1: performance.')}
{files('Three tasks: parse a version, check a caret requirement, and pick the version Cargo would choose.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which command makes an optimised build?', ['cargo run', 'cargo build --release', 'cargo check', 'cargo fmt'], 1, 'Release.', 'Into target/release.')
K.quiz('e', 'What does cargo fmt do?', ['Finds bugs', 'Formats code the standard way', 'Runs tests', 'Publishes'], 1, 'Formatting.', 'Same style for everyone.')
K.quiz('e', 'What is Clippy?', ['A debugger', 'A linter with hundreds of checks', 'A package manager', 'A web server'], 1, 'Linter.', 'cargo clippy.')
K.quiz('m', 'What does serde = "1.0.200" in Cargo.toml allow?', ['Only 1.0.200', 'Any 1.x from 1.0.200 up, not 2.0', 'Any version', 'Only 1.0.x'], 1, 'Caret.', 'Same as ^1.0.200.')
K.quiz('m', 'What does Cargo.lock record?', ['Passwords', 'The exact versions chosen for every dependency', 'Build times', 'Licences'], 1, 'Exact versions.', 'Commit it for apps.')
K.quiz('m', 'A u8 at 255 has 1 added in a release build. What happens?', ['Panic', 'It wraps to 0', 'It becomes 256', 'Compile error'], 1, 'Wraps.', 'Debug builds panic instead.')
K.quiz('m', 'Where do doc tests live?', ['In tests/', 'In code blocks inside /// doc comments', 'In Cargo.toml', 'In README only'], 1, 'Doc comments.', 'cargo test runs them.')
K.quiz('h', 'Does ^0.2.3 accept 0.3.0?', ['Yes', 'No, for 0.x the minor number counts as breaking', 'Only with --force', 'Only in release'], 1, 'No.', 'It allows up to 0.2.x.')
K.quiz('h', 'What does an optional dependency turned on by a feature give you?', ['Faster builds always', 'Users only compile it when they ask for that feature', 'Nothing', 'Security'], 1, 'Pay for what you use.', 'dep:serde_json syntax.')
K.quiz('h', 'Which tool checks Cargo.lock for known vulnerable crates?', ['cargo fmt', 'cargo audit', 'cargo doc', 'cargo tree'], 1, 'cargo audit.', 'Uses the RustSec database.')
K.quiz('x', 'Which library had a hidden backdoor found on 29 March 2024?', ['OpenSSL', 'xz utils', 'zlib', 'curl'], 1, 'xz utils.', 'CVE-2024-3094.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'level starts at 250 and gets 10 added in a release build with wrapping. What is printed?', '4', '256 wraps to 0.', ['250 + 10 = 260.', '260 − 256 = 4.', eq('4')], check=4)
K.calc('e', 'What does 250u8.saturating_add(10) give?', '255', 'Stops at the max.', ['The limit of u8 is 255.', 'It cannot go past it.', eq('255')], check=255)
K.calc('m', 'Requirement ^1.2.3 and versions 1.2.0, 1.4.1, 1.9.0, 2.0.0. How many match?', '2', 'From 1.2.3 up, below 2.', ['1.2.0 is too old.', '1.4.1 and 1.9.0 match, 2.0.0 is a new major.', eq('2')], check=2)
K.calc('m', 'Requirement ~1.2.3 and versions 1.2.5, 1.2.9, 1.3.0. How many match?', '2', 'Same minor.', ['Below 1.3.0.', '1.2.5 and 1.2.9.', eq('2')], check=2)
K.calc('h', 'A crate goes from 1.4.2 with a bug fix, then a new function, then a breaking change. What is the final version?', '2', 'patch, minor, major.', ['Bug fix: 1.4.3.', 'New function: 1.5.0. Breaking: 2.0.0.', eq('2.0.0, major 2')], check=2)
K.calc('h', 'A release build takes 90 s with codegen-units 16 and 150 s with 1. How many seconds more?', '60', 'Subtract.', ['150 − 90.', 'Slower builds for faster programs.', eq('60 seconds')], check=60)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('parse', 'e', 'Parse a version',
         '<p>Write <code>parse(v: &amp;str) -&gt; Option&lt;(u64, u64, u64)&gt;</code> for text like "1.4.2". Return None unless there are exactly three numbers separated by dots.</p>',
         '''
fn parse(v: &str) -> Option<(u64, u64, u64)> {
    todo!()
}
''', [('parse("1.4.2")', 'Some((1, 4, 2))'), ('parse("0.10.0")', 'Some((0, 10, 0))'), ('parse("1.4")', 'None'), ('parse("1.x.2")', 'None')],
         '''
fn parse(v: &str) -> Option<(u64, u64, u64)> {
    let mut it = v.split('.').map(|p| p.parse::<u64>().ok());
    let t = (it.next()??, it.next()??, it.next()??);
    if it.next().is_some() {
        return None;
    }
    Some(t)
}
''', 'split on dots, parse each part, and make sure there is no fourth part.', '<p>The double question mark first unwraps the Option from next, then the Option from ok.</p>')
K.assign('caret', 'm', 'Does it match a caret requirement',
         '<p>Write <code>caret(req: (u64, u64, u64), v: (u64, u64, u64)) -&gt; bool</code> using Cargo’s rule: v must be at least req, and below the next breaking version. For major ≥ 1 that is the next major. For 0.minor with minor ≥ 1 it is the next minor. For 0.0.patch it is exactly that patch.</p>',
         '''
fn caret(req: (u64, u64, u64), v: (u64, u64, u64)) -> bool {
    todo!()
}
''', [('caret((1, 2, 3), (1, 9, 0))', 'true'), ('caret((1, 2, 3), (2, 0, 0))', 'false'), ('caret((1, 2, 3), (1, 2, 0))', 'false'), ('caret((0, 2, 3), (0, 2, 9))', 'true'), ('caret((0, 2, 3), (0, 3, 0))', 'false'), ('caret((0, 0, 3), (0, 0, 4))', 'false')],
         '''
fn caret(req: (u64, u64, u64), v: (u64, u64, u64)) -> bool {
    if v < req {
        return false;
    }
    let upper = match req {
        (0, 0, p) => (0, 0, p + 1),
        (0, m, _) => (0, m + 1, 0),
        (major, _, _) => (major + 1, 0, 0),
    };
    v < upper
}
''', 'Tuples compare in order, so v &lt; req works. Work out the upper bound with a match.', '<p>Tuple comparison checks the first parts first, exactly like version ordering.</p>')
K.assign('pick', 'h', 'Pick the version Cargo would choose',
         '<p>Write <code>pick(req: &amp;str, available: &amp;[&amp;str]) -&gt; Option&lt;String&gt;</code>. req is a plain version like "1.2.3" meaning ^1.2.3. Return the highest available version that matches, as text. Skip available entries that do not parse. A helper <code>caret_ok</code> is given.</p>',
         '''
fn ver(v: &str) -> Option<(u64, u64, u64)> {
    let p: Vec<u64> = v.split('.').map(|x| x.parse().ok()).collect::<Option<_>>()?;
    if p.len() == 3 { Some((p[0], p[1], p[2])) } else { None }
}

fn caret_ok(req: (u64, u64, u64), v: (u64, u64, u64)) -> bool {
    let upper = match req {
        (0, 0, p) => (0, 0, p + 1),
        (0, m, _) => (0, m + 1, 0),
        (major, _, _) => (major + 1, 0, 0),
    };
    v >= req && v < upper
}

fn pick(req: &str, available: &[&str]) -> Option<String> {
    todo!()
}
''', [('pick("1.2.3", &["1.2.0", "1.4.1", "1.9.0", "2.0.0"])', 'Some("1.9.0")'), ('pick("0.2.3", &["0.2.5", "0.3.0", "bad"])', 'Some("0.2.5")'), ('pick("3.0.0", &["1.0.0", "2.5.0"])', 'None')],
         '''
fn ver(v: &str) -> Option<(u64, u64, u64)> {
    let p: Vec<u64> = v.split('.').map(|x| x.parse().ok()).collect::<Option<_>>()?;
    if p.len() == 3 { Some((p[0], p[1], p[2])) } else { None }
}

fn caret_ok(req: (u64, u64, u64), v: (u64, u64, u64)) -> bool {
    let upper = match req {
        (0, 0, p) => (0, 0, p + 1),
        (0, m, _) => (0, m + 1, 0),
        (major, _, _) => (major + 1, 0, 0),
    };
    v >= req && v < upper
}

fn pick(req: &str, available: &[&str]) -> Option<String> {
    let r = ver(req)?;
    available
        .iter()
        .filter_map(|s| ver(s).map(|v| (v, *s)))
        .filter(|(v, _)| caret_ok(r, *v))
        .max_by_key(|(v, _)| *v)
        .map(|(_, s)| s.to_string())
}
''', 'filter_map to parse, filter with caret_ok, max_by_key on the tuple, then map back to the text.', '<p>Cargo’s real resolver also has to make every crate in the tree agree, which is a much harder puzzle.</p>')

K.must('Profiles', 'dev: fast builds with overflow checks. release: optimised, overflow wraps. Use checked or saturating maths on purpose.')
K.must('SemVer', '1.2.3 means ^1.2.3: up to the next major. For 0.x the minor is the breaking part. ~ allows patches only.')
K.must('Cargo.lock', 'Pins exact versions. cargo update moves them within the requirements.')
K.must('Quality', 'cargo fmt, cargo clippy -- -D warnings and cargo test (with doc tests) in CI.')
K.must('Scale and safety', 'Features, workspaces, cargo audit and cargo deny.')

T = K.topic(
    slug='rs-cargo', topic='rs-cargo', step=(3, 'Shipping it', 'rs-r3', 'The tooling that keeps real projects healthy.', 'Advanced'),
    title='Cargo like a pro', short='Cargo', badge='4.6', minutes=50,
    lead='Use release profiles, understand SemVer and Cargo.lock, keep code clean with clippy, rustfmt and doc tests, organise bigger projects with features and workspaces, and protect the supply chain.',
    desc='Cargo, profiles, release, opt-level, lto, overflow-checks, SemVer, caret, tilde, Cargo.lock, cargo update, clippy, rustfmt, doc tests, rustdoc, features, optional dependencies, workspace, cargo audit, cargo deny, xz backdoor',
    summary='Profiles, SemVer, clippy, doc tests, workspaces.',
    keywords=['cargo', 'SemVer', 'clippy', 'rustfmt', 'workspace', 'features'],
    recap='<p>Cargo picks and pins versions with SemVer and Cargo.lock, builds fast debug and optimised release versions, and runs clippy, rustfmt and doc tests to keep code healthy.</p>',
    added='2026-12-03')
