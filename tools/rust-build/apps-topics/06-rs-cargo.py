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
{talk('You have used cargo new, cargo run and cargo add. Cargo is also how Rust teams keep big projects healthy: it fixes the exact versions of every crate, builds fast debug versions while you work and optimised versions for users, runs the linter and formatter, tests the examples inside your documentation, and publishes libraries. Knowing it well is one of the things that separates a beginner from a professional.')}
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
''', kw=['cargo', 'cargo build', 'cargo check', 'cargo clippy', 'cargo fmt', 'cargo doc', 'cargo tree'])

K.lesson('profiles', 'Debug and release profiles', f'''
{talk('cargo build uses the dev profile: quick to compile, with extra checks like overflow detection. cargo build with release uses the release profile: slower to compile, much faster to run, and without overflow checks. The same program can behave differently, as the two runs below show. Never benchmark a debug build.')}
{run('overflow')}
{run('overflowrel')}
{show('Cargo.toml profile settings', '[profile.release]\nopt-level = 3\nlto = "fat"\ncodegen-units = 1\npanic = "abort"\nstrip = true\n\n[profile.release-with-checks]\ninherits = "release"\noverflow-checks = true', {2: 'Maximum optimisation. "s" or "z" optimise for size instead.', 3: 'Link time optimisation across all crates: slower build, faster and smaller program.', 4: 'One unit lets the optimiser see everything at once.', 5: 'Smaller binary, no unwinding on panic.', 6: 'Remove symbols to cut the file size.', 8: 'A custom profile, used with cargo build --profile release-with-checks.'}, 'toml')}
{note('When a number may overflow on purpose, say so in code: checked_add returns None, saturating_add stops at the limit, wrapping_add wraps. Then debug and release behave the same.', 'tip')}
''', kw=['profile', 'release', 'debug', 'opt-level', 'lto', 'overflow-checks', 'checked_add', 'wrapping_add', 'debug_assertions'])

K.lesson('versions', 'Versions, SemVer and Cargo.lock', f'''
{talk('Every crate has a version like 1.4.2: major, minor, patch. Semantic versioning promises that patch and minor updates do not break your code, while a new major may. When Cargo.toml says serde = 1.0.200, Cargo reads it as a caret requirement: any 1.x version from 1.0.200 upward. Cargo.lock then records the exact version chosen, so every machine builds the same thing until you run cargo update.')}
{viz('rssemver')}
{table(['Requirement', 'Allows', 'Example matches'], [
    ['<code>1.2.3</code> (same as <code>^1.2.3</code>)', '&gt;= 1.2.3 and &lt; 2.0.0', '1.2.3, 1.9.0'],
    ['<code>^0.2.3</code>', '&gt;= 0.2.3 and &lt; 0.3.0', '0.2.9, not 0.3.0'],
    ['<code>~1.2.3</code>', '&gt;= 1.2.3 and &lt; 1.3.0', '1.2.8'],
    ['<code>=1.2.3</code>', 'Exactly 1.2.3', '1.2.3 only'],
    ['<code>&gt;=1.2, &lt;1.5</code>', 'A range', '1.4.0'],
])}
{note('For 0.x versions every minor bump counts as breaking, so ^0.2 will never pick 0.3. That is why many crates stay at 0.x while their API settles.', 'warn')}
''', kw=['SemVer', 'semantic versioning', 'caret', 'tilde', 'Cargo.lock', 'cargo update', 'major minor patch'])

K.lesson('quality', 'Clippy, rustfmt and doc tests', f'''
{talk('Clippy is Rust’s linter, a friendly reviewer that knows hundreds of common mistakes and better ways to write things. rustfmt formats code so the whole team’s code looks the same and reviews focus on logic. Doc comments with three slashes become your documentation, and the examples inside them are compiled and run as tests, so the docs can never go out of date. Below is a real run on a small library with two deliberate style problems.')}
{show('src/lib.rs', LIB, {1: '//! documents the whole crate.', 3: '/// documents the next item. Markdown works here.', 7: 'This code block is a doc test: cargo test compiles and runs it.', 12: 'Clippy will suggest is_empty().', 21: 'Clippy will flag the comparison with true and the needless if.'})}
{term(['$ cargo clippy'] + CLIP, 'Real clippy output')}
{term(['$ cargo fmt --check'] + (FMT or ['(no output: the file is already formatted the standard way)']) + ['$ cargo test'] + TEST, 'Real rustfmt and test output')}
{steps('A good routine before every commit', [
    '<code>cargo fmt</code> to format.',
    '<code>cargo clippy --all-targets -- -D warnings</code> so any lint fails the build.',
    '<code>cargo test</code> for unit, integration and doc tests.',
    'Put the same three lines in CI, for example a GitHub Actions workflow, so every pull request is checked.'])}
''', kw=['clippy', 'rustfmt', 'cargo fmt', 'doc comments', 'doc tests', 'rustdoc', 'lint', 'CI'])

K.lesson('scale', 'Features, workspaces and the supply chain', f'''
{talk('As projects grow, three more tools matter. Features let users switch parts of your crate on and off, like serde’s derive. Workspaces keep several crates in one repository, sharing one Cargo.lock and one target folder. And because every dependency is code you run, you must watch what you pull in.')}
{show('Cargo.toml of a workspace with features', '[workspace]\nmembers = ["api", "core", "cli"]\nresolver = "3"\n\n# in core/Cargo.toml\n[features]\ndefault = ["json"]\njson = ["dep:serde_json"]\nfast-hash = []\n\n[dependencies]\nserde_json = { version = "1", optional = true }', {2: 'Three crates built together. cargo build -p api builds one.', 3: 'Resolver 3 is the default for edition 2024.', 7: 'Features on unless the user says --no-default-features.', 8: 'Turning on json pulls in the optional serde_json.', 9: 'A feature can just switch code on with #[cfg(feature = "fast-hash")].'}, 'toml')}
{scene('Supply chain attacks', '<p>On 29 March 2024 an engineer noticed SSH logins were half a second slower and found a hidden backdoor in xz utils, a compression library used by most Linux systems. A contributor had spent about two years earning trust before slipping it in (CVE-2024-3094). Rust has seen smaller cases: in May 2022 the RustSec team reported a crate called rustdecimal that copied the name of the popular rust_decimal and ran malicious code. Check new dependencies, keep Cargo.lock in version control, and scan regularly.</p>')}
{stack([
    ['cargo audit', 'Checks Cargo.lock against the RustSec advisory database', 'Every CI run'],
    ['cargo deny', 'Rules for licences, banned crates and duplicate versions', 'Company projects'],
    ['cargo vet and crev', 'Records which crates people have reviewed', 'High security teams'],
    ['cargo outdated, cargo machete', 'Old or unused dependencies', 'Regular clean ups'],
])}
{ladder(
    '<p>cargo build, run, test, fmt and clippy cover daily work.</p>',
    '<p>Release builds are optimised and drop overflow checks. SemVer requirements choose versions, Cargo.lock pins them.</p>',
    '<p>Doc tests keep examples honest. Features switch code on, workspaces group crates.</p>',
    '<p>Tune profiles with lto and codegen-units, publish with cargo publish, and guard the supply chain with cargo audit and cargo deny in CI.</p>')}
''', kw=['features', 'optional dependency', 'workspace', 'cargo audit', 'cargo deny', 'supply chain', 'xz', 'RustSec', 'cargo publish'])

K.lesson('recap', 'Chapter summary', f'''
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
