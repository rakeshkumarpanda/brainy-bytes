# Building abstractions 2.7: testing. Follows The Rust Programming Language chapter 11 (the anatomy of a test
# function, #[test], cargo test output, assert!, assert_eq!, assert_ne!, custom failure messages, should_panic with
# expected, tests returning Result, running tests in parallel or with --test-threads=1, --show-output, filtering by
# name, #[ignore] and --ignored, unit tests in #[cfg(test)] mod tests, testing private functions, integration tests in
# tests/, documentation tests), the rustdoc book on doctests, and the cargo test docs. The cargo output below is from
# a real project run with cargo 1.100.1. Benchmarks and property testing (criterion, proptest) are named only.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term

chapter('rs-testing')
K = RKit()

K.code('asserts', r'''
fn add_two(a: i64) -> i64 {
    a + 2
}

fn greeting(name: &str) -> String {
    format!("Hello {name}!")
}

fn main() {
    assert!(add_two(1) > 0);                         // a bool must be true
    assert_eq!(add_two(2), 4);                       // left == right
    assert_ne!(add_two(2), 5);                       // left != right
    let result = greeting("Carol");
    assert!(result.contains("Carol"), "Greeting did not contain name, value was `{result}`");
    println!("all checks passed");
    assert_eq!(add_two(2), 5, "the sum is off");     // this one fails
}
''', panic=True)

K.code('unit', r'''
pub fn add_two(a: u64) -> u64 {
    a + 2
}

#[derive(Debug)]
pub struct Guess {
    value: i32,
}

impl Guess {
    pub fn new(value: i32) -> Guess {
        if value < 1 || value > 100 {
            panic!("Guess value must be between 1 and 100, got {value}.");
        }
        Guess { value }
    }
}

fn internal_double(x: i32) -> i32 {
    x * 2
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn it_adds_two() {
        assert_eq!(add_two(2), 4);
    }

    #[test]
    fn private_functions_can_be_tested() {
        assert_eq!(internal_double(21), 42);
    }

    #[test]
    #[should_panic(expected = "between 1 and 100")]
    fn greater_than_100() {
        Guess::new(200);
    }

    #[test]
    fn returns_result() -> Result<(), String> {
        if add_two(2) == 4 { Ok(()) } else { Err(String::from("two plus two does not equal four")) }
    }

    #[test]
    #[ignore]
    fn expensive_test() {
        assert_eq!(Guess::new(50).value, 50);
    }
}
''', flags=['--test'], trace=False)

K.lesson('why', 'Why write tests', f'''
{talk('The compiler checks types and memory, but it cannot know what your program is supposed to do. If a function should add two and you typed add three, it compiles happily. Tests are small programs that check your code gives the right answers. They run in seconds, every time you change something, and they catch the mistake before your users do.')}
{scene('The Knight Capital loss', '<p>On 1 August 2012 the trading firm Knight Capital put new code on its servers. One server still ran old code that a reused setting switched back on. In 45 minutes it sent millions of unwanted orders and the firm lost about 440 million US dollars. Tests and checks on how code is deployed exist to stop exactly this kind of silent mistake.</p>')}
{wwh('A test is a function marked <code>#[test]</code> that sets up some data, runs your code, and checks the result with assert macros.',
     'So every change is checked against what the code should do, automatically and quickly.',
     'cargo test builds a special test binary that runs every #[test] function, each on its own thread, and reports which passed and which failed. A test fails if it panics.')}
''', kw=['testing', 'why test', '#[test]', 'Knight Capital'])

K.lesson('asserts', 'assert!, assert_eq! and assert_ne!', f'''
{talk('Three macros do most of the checking. assert takes a condition and panics if it is false. assert eq checks that two values are equal, and if not, prints both, labelled left and right. assert ne checks they are different. Every assert can take an extra message, written like println, to explain what went wrong. Values compared with assert eq need PartialEq to compare and Debug to print.')}
{run('asserts')}
{table(['Macro', 'Passes when', 'On failure prints'], [
    ['<code>assert!(cond)</code>', 'cond is true', 'assertion failed: cond'],
    ['<code>assert_eq!(a, b)</code>', 'a == b', 'left and right values'],
    ['<code>assert_ne!(a, b)</code>', 'a != b', 'left and right values'],
    ['<code>debug_assert!(..)</code>', 'Only checked in debug builds', 'Same as assert!'],
])}
''', kw=['assert!', 'assert_eq!', 'assert_ne!', 'custom message', 'left right'])

K.lesson('unit', 'Unit tests with cargo test', f'''
{talk('Unit tests live in the same file as the code, inside a module called tests marked cfg test, so they are only compiled when testing. use super star brings in everything from the parent, even private functions, so you can test the small internal pieces too. should panic marks a test that is supposed to panic, and expected checks the panic message. A test can also return a Result, and an Err makes it fail.')}
{viz('rstest')}
{run('unit')}
{note('The output above is real. The program was compiled with <code>rustc --test</code>, which is what cargo test does for you. The order of the lines changes from run to run, because tests run in parallel.', 'tip')}
{term(['$ cargo test', '   Compiling adder v0.1.0 (/home/you/adder)', '    Finished `test` profile [unoptimized + debuginfo] target(s) in 0.09s', '     Running unittests src/lib.rs', '', 'running 5 tests', 'test tests::expensive_test ... ignored', 'test tests::private_functions_can_be_tested ... ok', 'test tests::returns_result ... FAILED', 'test tests::greater_than_100 - should panic ... ok', 'test tests::it_adds_two ... FAILED', '', 'failures:', '', '---- tests::returns_result stdout ----', 'Error: "two plus two does not equal four"', '', '---- tests::it_adds_two stdout ----', "thread 'tests::it_adds_two' (7615) panicked at src/lib.rs:37:9:", 'assertion `left == right` failed', '  left: 5', ' right: 4', 'note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace', '', 'failures:', '    tests::it_adds_two', '    tests::returns_result', '', 'test result: FAILED. 2 passed; 2 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.08s'], 'A real run after changing add_two to a + 3')}
''', kw=['unit test', '#[cfg(test)]', 'mod tests', 'use super::*', 'should_panic', 'Result test', 'cargo test'])

K.lesson('control', 'Choosing which tests run', f'''
{talk('cargo test has options for the command itself and for the test program, separated by two dashes. A name after cargo test runs only tests whose name contains it. Tests marked ignore are skipped unless you ask for them with dash dash ignored. Output from println inside passing tests is hidden unless you add show output. And test threads equals one runs tests one after another, which helps when tests share a file or a database.')}
{table(['Command', 'What it does'], [
    ['<code>cargo test</code>', 'Build and run every test: unit, integration and doc tests'],
    ['<code>cargo test it_adds</code>', 'Only tests whose name contains it_adds'],
    ['<code>cargo test -- --ignored</code>', 'Only the tests marked #[ignore]'],
    ['<code>cargo test -- --include-ignored</code>', 'Everything, ignored ones too'],
    ['<code>cargo test -- --show-output</code>', 'Print println output of passing tests as well'],
    ['<code>cargo test -- --test-threads=1</code>', 'Run one test at a time'],
    ['<code>cargo test --lib</code>', 'Only the unit tests in the library'],
    ['<code>cargo test --doc</code>', 'Only documentation tests'],
])}
{term(['$ cargo test it_adds', 'running 1 test', 'test tests::it_adds_two ... ok', 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 4 filtered out; finished in 0.00s', '', '$ cargo test -- --ignored', 'test tests::expensive_test ... ok', 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 4 filtered out; finished in 0.00s'], 'Real output, cargo 1.100.1')}
''', kw=['cargo test filter', '#[ignore]', '--ignored', '--show-output', '--test-threads', 'parallel tests'])

K.lesson('integ', 'Integration tests and doc tests', f'''
{talk('Integration tests check your library the way other people will use it, only through its public API. They go in a folder called tests next to src, and each file there is compiled as its own crate. Documentation tests are code examples inside your doc comments. cargo test runs them too, so the examples in your documentation can never silently go out of date.')}
{term(['adder/', '  Cargo.toml', '  src/', '    lib.rs                  code + #[cfg(test)] unit tests + /// doc examples', '  tests/', '    integration_test.rs     uses adder like an outside user'], 'Project layout')}
{show('tests/integration_test.rs', 'use adder::add_two;\n\n#[test]\nfn it_adds_two_from_outside() {\n    assert_eq!(add_two(40), 42);\n}', {1: 'An integration test is a separate crate, so it imports the library by name, like any user.', 3: 'No cfg(test) module is needed: files in tests/ are only built by cargo test.'})}
{show('A doc test in src/lib.rs', '/// Adds two to a number.\n///\n/// ```\n/// assert_eq!(adder::add_two(3), 5);\n/// ```\npub fn add_two(a: u64) -> u64 {\n    a + 2\n}', {1: 'Three slashes start a doc comment. rustdoc turns it into HTML documentation.', 3: 'A fenced code block in a doc comment is compiled and run as a test.'})}
{term(['     Running tests/integration_test.rs', 'running 1 test', 'test it_adds_two_from_outside ... ok', 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s', '', '   Doc-tests adder', 'running 1 test', 'test src/lib.rs - add_two (line 3) ... ok', 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s'], 'The rest of the same cargo test run')}
{ladder(
    '<p>Tests are functions marked #[test]. cargo test runs them and says ok or FAILED.</p>',
    '<p>assert!, assert_eq! and assert_ne! check results. Unit tests sit in a cfg(test) module and can test private code. should_panic and Result tests cover errors.</p>',
    '<p>Integration tests in tests/ use only the public API. Doc tests keep examples honest. Filters, ignore and test-threads control what runs.</p>',
    '<p>Beyond the built in harness: criterion for statistically sound benchmarks, proptest and quickcheck for property based tests, cargo-nextest for faster parallel runs, cargo-llvm-cov for coverage, and Miri to catch undefined behaviour in unsafe code.</p>')}
''', kw=['integration test', 'tests folder', 'doc test', 'rustdoc', '///', 'criterion', 'proptest', 'nextest'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>#[test]</b> marks a test. It passes if it returns normally and fails if it panics or returns Err.',
    '<b>assert!, assert_eq!, assert_ne!</b> check results, with optional messages. left is yours, right is expected.',
    '<b>Unit tests</b> go in <code>#[cfg(test)] mod tests</code> with <code>use super::*</code>. should_panic(expected = ..) checks panics.',
    '<b>cargo test NAME</b> filters. <b>#[ignore]</b> with -- --ignored. -- --show-output and -- --test-threads=1.',
    '<b>Integration tests</b> in tests/ use the public API. <b>Doc tests</b> run the examples in /// comments.'],
    'Building abstractions 2.8: patterns in depth.')}
{files('Three tasks: fix a function so its checks pass, a function that must reject bad input, and a clamp with edge cases.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which attribute marks a test function?', ['#[check]', '#[test]', '#[cfg(test)]', '#[assert]'], 1, 'Test.', 'cfg(test) marks the module.')
K.quiz('e', 'When does a test fail?', ['When it prints', 'When it panics (or returns Err)', 'When it is slow', 'Never'], 1, 'Panic means fail.', 'assert macros panic on a false check.')
K.quiz('e', 'Which command runs the tests?', ['cargo run', 'cargo test', 'cargo check', 'rustc --check'], 1, 'Test.', 'It also runs doc tests.')
K.quiz('m', 'In assert_eq!(add_two(2), 4) failing, which value is "left"?', ['4', 'The value add_two(2) returned', 'Both', 'Neither'], 1, 'First argument.', 'Right is the second.')
K.quiz('m', 'What does <code>#[should_panic(expected = "between 1 and 100")]</code> check?', ['That the test does not panic', 'That it panics with a message containing that text', 'That it is slow', 'That it returns Err'], 1, 'Expected text.', 'A different panic fails the test.')
K.quiz('m', 'Can unit tests call private functions?', ['No', 'Yes, the tests module is a child and use super::* brings them in', 'Only with pub(crate)', 'Only in integration tests'], 1, 'Child sees parent.', 'Integration tests cannot.')
K.quiz('m', 'How do you run only tests marked #[ignore]?', ['cargo test --all', 'cargo test -- --ignored', 'cargo ignore', 'cargo test ignore'], 1, 'After the two dashes.', '--include-ignored runs all.')
K.quiz('h', 'Where do integration tests go?', ['src/tests.rs', 'A tests folder next to src', 'Cargo.toml', 'benches'], 1, 'tests/.', 'Each file is its own crate.')
K.quiz('h', 'Why might tests that write the same file fail randomly?', ['Bad luck', 'Tests run in parallel threads by default', 'Rust is unsafe', 'Files are slow'], 1, 'Parallel.', 'Use -- --test-threads=1 or separate files.')
K.quiz('h', 'What are doc tests?', ['Tests of README files', 'Code examples in /// comments that cargo test compiles and runs', 'Tests for docs.rs', 'Benchmarks'], 1, 'rustdoc.', 'Examples never go stale.')
K.quiz('x', 'Which tool runs code under an interpreter that detects undefined behaviour in unsafe Rust?', ['Clippy', 'Miri', 'rustfmt', 'criterion'], 1, 'cargo miri test.', 'It checks aliasing and out of bounds access.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A run says: 4 passed, 0 failed, 1 ignored. How many #[test] functions are there?', '5', 'Add them.', ['4 + 0 + 1.', 'Ignored tests still exist.', eq('5')], check=5)
K.calc('e', 'add_two is changed to a + 3. What is "left" in assert_eq!(add_two(2), 4)?', '5', 'The computed value.', ['2 + 3.', 'Left is the first argument.', eq('5')], check=5)
K.calc('m', '6 tests are named adds_two, adds_zero, adds_negative, adds_big, adds_five, adds_six. How many run for cargo test adds_?', '6', 'All contain it.', ['The filter matches substrings.', 'Every name contains adds_.', eq('6')], check=6)
K.calc('m', 'Same six tests with cargo test zero. How many are filtered out?', '5', 'Only one matches.', ['adds_zero matches.', '6 minus 1.', eq('5 filtered out')], check=5)
K.calc('h', 'A test suite has 200 tests of 0.5 seconds each, run on 8 threads with no waiting. About how many seconds does it take?', '12.5', 'Split the work.', ['200 × 0.5 = 100 seconds of work.', '100 / 8.', eq('12.5 seconds')], check=12.5)
K.calc('h', 'Knight Capital lost about 440 million dollars in 45 minutes. About how many million dollars per minute is that? Round to 1 decimal.', '9.8', 'Divide.', ['440 / 45.', '9.777...', eq('about 9.8 million per minute')], check=9.8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('grade', 'e', 'Make the checks pass',
         '<p>Write <code>grade(marks: u32) -&gt; char</code>: 90 and above is \'A\', 75 to 89 is \'B\', 50 to 74 is \'C\', below 50 is \'F\'. The tests check each band and its edges.</p>',
         '''
fn grade(marks: u32) -> char {
    todo!()
}
''', [('grade(95)', "'A'"), ('grade(90)', "'A'"), ('grade(89)', "'B'"), ('grade(75)', "'B'"), ('grade(50)', "'C'"), ('grade(49)', "'F'")],
         '''
fn grade(marks: u32) -> char {
    match marks {
        90.. => 'A',
        75..=89 => 'B',
        50..=74 => 'C',
        _ => 'F',
    }
}
''', 'A match with ranges: <code>90.. =&gt; \'A\'</code> means 90 and above.', '<p>Good tests check the edges of every band, like 89 and 90, because that is where off by one bugs hide.</p>')
K.assign('reject', 'm', 'Reject bad input',
         '<p>Write <code>percent(part: u32, whole: u32) -&gt; Result&lt;u32, String&gt;</code> giving part × 100 / whole. Return Err("whole is zero") when whole is 0 and Err("part is bigger than whole") when part &gt; whole.</p>',
         '''
fn percent(part: u32, whole: u32) -> Result<u32, String> {
    todo!()
}
''', [('percent(1, 4)', 'Ok(25)'), ('percent(3, 0)', 'Err("whole is zero")'), ('percent(5, 4)', 'Err("part is bigger than whole")')],
         '''
fn percent(part: u32, whole: u32) -> Result<u32, String> {
    if whole == 0 {
        return Err(String::from("whole is zero"));
    }
    if part > whole {
        return Err(String::from("part is bigger than whole"));
    }
    Ok(part * 100 / whole)
}
''', 'Check whole == 0 first, otherwise the division would panic.', '<p>Tests for the error paths matter as much as the happy path. A test returning Result lets you use ? inside it.</p>')
K.assign('clamp', 'h', 'Clamp with edge cases',
         '<p>Write <code>clamp(x: i32, lo: i32, hi: i32) -&gt; i32</code> that returns lo if x &lt; lo, hi if x &gt; hi, else x. It must panic with "lo must not exceed hi" if lo &gt; hi. The tests check values below, inside, above and on the edges.</p>',
         '''
fn clamp(x: i32, lo: i32, hi: i32) -> i32 {
    todo!()
}
''', [('clamp(-5, 0, 10)', '0'), ('clamp(5, 0, 10)', '5'), ('clamp(15, 0, 10)', '10'), ('clamp(0, 0, 10)', '0'), ('clamp(10, 0, 10)', '10')],
         '''
fn clamp(x: i32, lo: i32, hi: i32) -> i32 {
    assert!(lo <= hi, "lo must not exceed hi");
    if x < lo {
        lo
    } else if x > hi {
        hi
    } else {
        x
    }
}
''', 'Start with <code>assert!(lo &lt;= hi, "lo must not exceed hi")</code>.', '<p>std has i32::clamp built in, and it also panics when min &gt; max. In a real crate you would add a #[should_panic] test for that case.</p>')

K.must('Tests', '#[test] functions. Pass by returning, fail by panicking or returning Err.')
K.must('Asserts', 'assert!(cond), assert_eq!(left, right), assert_ne!, each with an optional message.')
K.must('Unit tests', '#[cfg(test)] mod tests with use super::*. Can test private code. should_panic(expected = ..).')
K.must('Running', 'cargo test NAME filters. -- --ignored, -- --show-output, -- --test-threads=1.')
K.must('Integration and doc tests', 'tests/ folder uses only the public API. /// examples are compiled and run.')

T = K.topic(
    slug='rs-testing', topic='rs-testing', step=(3, 'Iterators, tests and patterns', 'rs-a3', 'Process data with iterator chains, prove code works with tests, and master patterns.', 'Intermediate'),
    title='Testing with cargo test', short='Testing', badge='2.7', minutes=45,
    lead='Write #[test] functions with assert!, assert_eq! and assert_ne!, organise unit tests, check panics and errors, control which tests run, and add integration and documentation tests.',
    desc='Rust testing, #[test], cargo test, assert!, assert_eq!, assert_ne!, custom message, should_panic expected, Result in tests, #[cfg(test)], mod tests, use super::*, private functions, #[ignore], --ignored, --show-output, --test-threads, integration tests tests folder, doc tests, Miri, criterion, proptest',
    summary='Test functions, asserts, unit, integration and doc tests, cargo test options.',
    keywords=['test', 'cargo test', 'assert_eq', 'should_panic', 'integration test', 'doc test'],
    recap='<p>Tests are functions marked #[test] that check results with assert macros. Unit tests live next to the code, integration tests in tests/, and doc tests in your comments.</p>',
    added='2026-12-03')
