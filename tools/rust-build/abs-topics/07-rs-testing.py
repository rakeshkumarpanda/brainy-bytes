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
<h3>Tasting the soup</h3>
<p>Somebody cooks soup for forty people. Before it goes out, they take a spoon and taste it. It takes three seconds. If there is too much salt in it, they notice it in the kitchen and not from forty faces.</p>
<p>A test is this spoon. It is a small piece of program that tries out another piece and says whether what comes out is right. You write it once. After that the machine does the tasting, each time that you change something, and it never forgets it because it is late.</p>
<h3>Why trying it out by hand is not enough</h3>
<p>Of course you start your program and look whether it works. Everyone does. The trouble begins with the second change. You add a discount for students and try it out with a student. It works. That since then the discount for children has been calculated twice, you do not see, because who tries out the children again.</p>
<p>With ten functions that each have five cases you would have to try out fifty things by hand after every change. At half a minute each that is 25 minutes. Nobody does this. A test program does it in a few thousandths of a second, and so it is done.</p>
{scene('The Knight Capital loss', '<p>On 1 August 2012 the trading firm Knight Capital put new code on its servers. One server still ran old code that a reused setting switched back on. In 45 minutes it sent millions of unwanted orders and the firm lost about 440 million US dollars. Tests and checks on how code is deployed exist to stop exactly this kind of silent mistake.</p>')}
<h3>What is to be learned from it</h3>
<p>The error at Knight Capital was not a difficult one. Old code that nobody needed was still lying there, a switch had been given a new meaning, and one machine had been left out. Each of the three things can be found if somebody asks the question beforehand. This is what tests are for: they ask the question every time, even when everyone is sure.</p>
{wwh('A test is a function marked <code>#[test]</code> that sets up some data, runs your code, and checks the result with assert macros.',
     'So every change is checked against what the code should do, automatically and quickly.',
     'cargo test builds a special test binary that runs every #[test] function, each on its own thread, and reports which passed and which failed. A test fails if it panics.')}
<h3>What the compiler already takes off your hands</h3>
<p>In Rust you need fewer tests than in many other languages, since a whole class of mistakes never gets to run. You do not have to test whether somebody passes a text instead of a number. You do not have to test what happens if a value is missing, for then there is an <code>Option</code> there and you had to deal with it.</p>
<p>What remains is the meaning. That the discount is ten per cent and not eleven, the compiler cannot know. That is precisely what you write down in a test.</p>
''', kw=['testing', 'why test', '#[test]', 'Knight Capital'])

K.lesson('asserts', 'assert!, assert_eq! and assert_ne!', f'''
<h3>Three sentences that you can say</h3>
<p>At the handover of a flat somebody goes through a list. Is the key there, yes or no. Is the meter reading the same as on the sheet. Is the damage from last year no longer the same as in the photo. More kinds of questions are not needed.</p>
<p><code>assert!</code> wants a yes. <code>assert_eq!</code> wants two things to be equal. <code>assert_ne!</code> wants them to be different. If it is right, nothing happens. If not, the program stops.</p>
{run('asserts')}
<h3>Reading the failure</h3>
<p>The first four checks go through, and &ldquo;all checks passed&rdquo; appears. The last one is wrong on purpose: 2 plus 2 is not 5.</p>
<p>Look at what the message contains. The file and the line, <code>main.rs:16:5</code>. The sentence that you gave, &ldquo;the sum is off&rdquo;. And then both values, one below the other: left 4, right 5. You do not have to start anything again to find out what came out.</p>
<p>This is the reason why you should not write <code>assert!(add_two(2) == 5)</code>. It would fail just as well, but then it would only say that something was not true. With <code>assert_eq!</code> you see at once whether you were one off or whether something completely different came out.</p>
<p>For the two values to be printed, they need the licence <code>Debug</code>, and for being compared <code>PartialEq</code>. With your own types you therefore write <code>#[derive(Debug, PartialEq)]</code> above them.</p>
{table(['Macro', 'Passes when', 'On failure prints'], [
    ['<code>assert!(cond)</code>', 'cond is true', 'assertion failed: cond'],
    ['<code>assert_eq!(a, b)</code>', 'a == b', 'left and right values'],
    ['<code>assert_ne!(a, b)</code>', 'a != b', 'left and right values'],
    ['<code>debug_assert!(..)</code>', 'Only checked in debug builds', 'Same as assert!'],
])}
<h3>Decimal numbers</h3>
<p>With decimal numbers <code>assert_eq!</code> is a trap. 0.1 plus 0.2 is 0.30000000000000004 and not 0.3, as you saw in the chapter on types. So check whether the difference is small enough: <code>assert!((a - b).abs() &lt; 1e-9)</code>. For money, count in the smallest unit and with whole numbers, then the question does not come up at all.</p>
<h3>The own sentence</h3>
<p>Behind the values you may write a sentence with your own words, and values in it as well. In the example it says what the greeting was if the name is missing. This is worth the effort if the test runs through a list of cases. &ldquo;Assertion failed&rdquo; in the 37th round does not help. &ldquo;Failed for the input 1.250,00&rdquo; does.</p>
<h3>A table of cases</h3>
<p>Many tests look the same except for the numbers. Then you write a list of pairs and walk through it: <code>for (input, expected) in [(0, 2), (40, 42), (-2, 0)]</code>. In the loop there is a single <code>assert_eq!(add_two(input), expected, "for input {{input}}")</code>. A new case is then one bracket and not a new function.</p>
<p>Here the sentence of your own at the end is not decoration. Without it, you would only know that one of the thirty did not fit, but not which one.</p>
<p>There is one drawback: after the first failure the loop stops, and you do not hear about the others. For thirty similar cases this is acceptable. If the cases have different names in real life, such as &ldquo;child&rdquo;, &ldquo;student&rdquo;, &ldquo;pensioner&rdquo;, make a test of its own for each, since then the name appears in the list.</p>
''', kw=['assert!', 'assert_eq!', 'assert_ne!', 'custom message', 'left right'])

K.lesson('unit', 'Unit tests with cargo test', f'''
<h3>The tests live in the same house</h3>
<p>In a workshop the gauge hangs directly beside the machine for whose parts it was made. Not in the office on another floor. In Rust the small tests are at the bottom of the same file as the code.</p>
{viz('rstest')}
<h3>Playing with the bug</h3>
<p>In the animation you see three tests. Each one is run on its own, and the result appears. Now change the body to <code>a + 3</code> and run it again. Three times FAILED, and each time the message with left and right.</p>
<p>Then think up a bug that fools the tests, for example <code>if a &gt; 100 {{ 0 }} else {{ a + 2 }}</code>. All three are green, and the function is wrong all the same. Tests only prove something about the cases that you have written down. So ask yourself with each function: what are the edges. Zero, one, the largest number, the empty list, the negative. Most mistakes sit there.</p>
{run('unit')}
{note('The output above is real. The program was compiled with <code>rustc --test</code>, which is what cargo test does for you. The order of the lines changes from run to run, because tests run in parallel.', 'tip')}
<h3>Going through the five tests</h3>
<p><code>#[cfg(test)]</code> above the module means: only take this along when testing. In the finished program not a single byte of it is included.</p>
<p><code>use super::*;</code> fetches everything from the floor above. So the tests may also see private functions, as in the second one. You remember the rule: from inside one can look out.</p>
<p>The third expects that it goes wrong. <code>#[should_panic]</code> turns the result round: if it does not crash, the test has failed. The word <code>expected</code> is important. Without it any crash would count, including one that happens for a completely different reason.</p>
<p>The fourth gives back a <code>Result</code>. This allows you to use the question mark in the test, and that makes tests in which several things can fail much shorter.</p>
<p>The fifth is marked with <code>ignore</code>. It takes too long for every day, and so it only runs if somebody asks for it.</p>
{term(['$ cargo test', '   Compiling adder v0.1.0 (/home/you/adder)', '    Finished `test` profile [unoptimized + debuginfo] target(s) in 0.09s', '     Running unittests src/lib.rs', '', 'running 5 tests', 'test tests::expensive_test ... ignored', 'test tests::private_functions_can_be_tested ... ok', 'test tests::returns_result ... FAILED', 'test tests::greater_than_100 - should panic ... ok', 'test tests::it_adds_two ... FAILED', '', 'failures:', '', '---- tests::returns_result stdout ----', 'Error: "two plus two does not equal four"', '', '---- tests::it_adds_two stdout ----', "thread 'tests::it_adds_two' (7615) panicked at src/lib.rs:37:9:", 'assertion `left == right` failed', '  left: 5', ' right: 4', 'note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace', '', 'failures:', '    tests::it_adds_two', '    tests::returns_result', '', 'test result: FAILED. 2 passed; 2 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.08s'], 'A real run after changing add_two to a + 3')}
<h3>What the red output says</h3>
<p>Here two are broken on purpose. First comes the list with one line per test. Then, under &ldquo;failures&rdquo;, the details of each one. At the end the names once more and a sum. If you have 300 tests, look at the bottom first and only then go up to the details.</p>
<h3>A good name saves a comment</h3>
<p>When something fails at half past eleven at night, the name is the first thing that you read. <code>test1</code> tells you nothing. <code>discount_is_zero_for_an_empty_basket</code> tells you everything. Let the names become long. Nobody ever has to type them.</p>
<h3>What does a good test look like inside</h3>
<p>It has three parts, and often one leaves a blank line between them. First you prepare: an order with two articles. Then you do the one thing: <code>let total = order.total();</code>. Then you check: <code>assert_eq!(total, 1250)</code>. If you notice that the preparation takes twenty lines, write a small helper function for it. If you check eleven things, make several tests out of it, because after the first failure the others no longer run.</p>
<h3>Working in small steps</h3>
<p>There is a way of working that many people come to like in Rust. You first write the test for something that does not exist yet. It does not even compile. Then you write just enough code to make it green. Then you tidy up, and the test tells you whether everything still works after it.</p>
<p>The benefit lies less in the test than in the question that you have to answer before: what should actually come out. Whoever writes <code>assert_eq!(shipping(0), 0)</code> has decided what an empty basket costs. Without this line somebody else would have decided it, by accident, at some point.</p>
<p>You do not have to do this every time. It is most helpful with functions that calculate something, and least helpful with things that you first have to look at to know whether you like them.</p>
''', kw=['unit test', '#[cfg(test)]', 'mod tests', 'use super::*', 'should_panic', 'Result test', 'cargo test'])

K.lesson('control', 'Choosing which tests run', f'''
<h3>Not the whole orchestra every time</h3>
<p>If the oboe has a difficult passage, the conductor does not let everyone play the whole symphony each time. One goes through the passage alone, ten times. Before the concert everything is played once from beginning to end.</p>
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
<h3>The two lines that you will need every day</h3>
<p><code>cargo test</code> runs all of them, and <code>cargo test discount</code> only those with &ldquo;discount&rdquo; in the name. While you are building something, you use the second, and before you hand it over the first.</p>
<p>Notice the two dashes in the middle of some commands. What stands before them is for cargo, and what comes after them is for the test program itself. <code>cargo test -- --ignored</code> therefore asks the test program for the ones put aside.</p>
<h3>Why something sometimes only goes wrong in company</h3>
<p>The tests run at the same time, on as many threads as your computer has cores. With 8 cores and 200 tests of 50 thousandths of a second each, this takes about 1.3 seconds and not 10.</p>
<p>For that they must not get in each other&rsquo;s way. If two tests write to the same file <code>test.txt</code>, then it goes well nine times, and the tenth time one reads what the other one has just written. These mistakes are nasty, since they vanish when you look closely. If you suspect one, start with <code>--test-threads=1</code>. If all is well after that, two tests are sharing something. Give each its own folder, then you are rid of it.</p>
<h3>Seeing what is printed</h3>
<p>What a passing test prints with <code>println!</code> is swallowed, so that the output stays readable. With a failing one it is shown. If you want to see it with a passing one too, take <code>--show-output</code>.</p>
''', kw=['cargo test filter', '#[ignore]', '--ignored', '--show-output', '--test-threads', 'parallel tests'])

K.lesson('integ', 'Integration tests and doc tests', f'''
<h3>From outside through the front door</h3>
<p>A house inspector can go through the cellar and look at each pipe. Afterwards somebody should still ring at the front door, walk in, turn on the tap and see whether water comes. All the pipes can be in order by themselves and still not be connected to one another.</p>
{term(['adder/', '  Cargo.toml', '  src/', '    lib.rs                  code + #[cfg(test)] unit tests + /// doc examples', '  tests/', '    integration_test.rs     uses adder like an outside user'], 'Project layout')}
{show('tests/integration_test.rs', 'use adder::add_two;\n\n#[test]\nfn it_adds_two_from_outside() {\n    assert_eq!(add_two(40), 42);\n}', {1: 'An integration test is a separate crate, so it imports the library by name, like any user.', 3: 'No cfg(test) module is needed: files in tests/ are only built by cargo test.'})}
<h3>The view of a stranger</h3>
<p>Files in the folder <code>tests</code> are packages of their own. They only see what is <code>pub</code>, exactly like somebody who uses your library. This has a useful side effect. If the test is awkward to write, because you need five things before you can do anything at all, then it will be just as awkward for everybody else. You find this out before the others do.</p>
<p>Such a test fits the paths that people really take: put an order together, pay it, ask for the receipt. Three to ten of these are often enough. The many little edge cases belong to the small tests, since those are faster and tell you more precisely where it is stuck.</p>
{show('A doc test in src/lib.rs', '/// Adds two to a number.\n///\n/// ```\n/// assert_eq!(adder::add_two(3), 5);\n/// ```\npub fn add_two(a: u64) -> u64 {\n    a + 2\n}', {1: 'Three slashes start a doc comment. rustdoc turns it into HTML documentation.', 3: 'A fenced code block in a doc comment is compiled and run as a test.'})}
<h3>Examples that cannot lie</h3>
<p>You certainly know instructions in which the example no longer works. The function has been renamed since then, and nobody thought of the text. In Rust the example in the documentation is run along with the tests. If it is out of date, <code>cargo test</code> turns red.</p>
<p>So you write a comment with three slashes, a short sentence, a small example, and get three things at once: an explanation in the editor, a page with <code>cargo doc</code>, and a test.</p>
{term(['     Running tests/integration_test.rs', 'running 1 test', 'test it_adds_two_from_outside ... ok', 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s', '', '   Doc-tests adder', 'running 1 test', 'test src/lib.rs - add_two (line 3) ... ok', 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s'], 'The rest of the same cargo test run')}
<h3>When something from outside is involved</h3>
<p>A function that asks for the weather over the internet is hard to test. Sometimes there is no network, and every time the weather is different. Here the traits from chapter 2.3 help. The function does not ask for the real weather service but for &ldquo;something that can tell the temperature&rdquo;. In the test you give it a small struct that always says 21. In the finished program the real one is there.</p>
<p>The same applies to the clock. A function that itself looks at what time it is behaves differently at midnight. Pass the time in as an input, and you can test New Year&rsquo;s Eve on an ordinary Tuesday.</p>
<h3>How many are enough</h3>
<p>Nobody can test everything. A discount function with two inputs, each between 0 and 999, already has a million cases. You take the edges, one ordinary one, and each one that has ever gone wrong.</p>
<p>This last rule is the most valuable one. When somebody reports a mistake, write a test first that shows it. It must be red. Then repair it until it turns green. This has two advantages: you know that you have really found it, and it can never come back unnoticed.</p>
<h3>A second example: the ferry timetable on Bere Island</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Fionnuala looks after the website with the ferry times for an island in the south west of Ireland. The program has a function <code>next_departure(now)</code>. It gets a time and says when the next boat goes.</p>
<p>It works well for a year. Then on a Sunday evening in March seven people are standing at the pier for a boat that is not coming. The website had said 19:30. On weekdays there is one at that time, on Sundays the last one goes at 18:00.</p>
<p>Fionnuala finds the place in four minutes and repairs it. In doing so it becomes clear how little one had known about the function. So over a pot of tea a list comes into being. An ordinary Tuesday at ten. Exactly at the minute at which a boat goes, does this one still count or the next one. After the last boat, then the first of tomorrow must come. On Saturday evening after the last boat, then the Sunday timetable applies. On the 24th of December. In the night in which the clocks change.</p>
<p>Out of these come nine small tests. Two are red at once. At exactly 9:00 the function said 9:30, although the boat was still at the pier. And on the 31st of December after the last boat it gave back nothing at all, since it looked for tomorrow in the old year.</p>
<p>Nobody had ever reported either of them. The people had shaken their heads and gone to look at the board.</p>
<p>In May the ferry company changes the summer times. Fionnuala enters them, runs <code>cargo test</code>, and one test fails: in the new timetable the 11:00 on Wednesdays is missing. A phone call reveals that this is a printing error of the company. That evening the two of them have a laugh about it. A year before, forty people would have waited.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Tests are functions marked #[test]. cargo test runs them and says ok or FAILED.</p>',
    '<p>assert!, assert_eq! and assert_ne! check results. Unit tests sit in a cfg(test) module and can test private code. should_panic and Result tests cover errors.</p>',
    '<p>Integration tests in tests/ use only the public API. Doc tests keep examples honest. Filters, ignore and test-threads control what runs.</p>',
    '<p>Beyond the built in harness: criterion for statistically sound benchmarks, proptest and quickcheck for property based tests, cargo-nextest for faster parallel runs, cargo-llvm-cov for coverage, and Miri to catch undefined behaviour in unsafe code.</p>')}
<h3>A wrong belief: tests cost time that I do not have</h3>
<p>It feels like that, since the time for writing them is visible, and the time for searching later is not. A test for a small function takes perhaps three minutes. Searching for a mistake that has been in there for four weeks easily takes an afternoon, and in the meantime others have worked with wrong numbers.</p>
<p>It is true, though, that not everything needs a test. A program that you use once and throw away does not need one. A rule of thumb: if you would be annoyed if it were wrong and nobody told you, then write one.</p>
''', kw=['integration test', 'tests folder', 'doc test', 'rustdoc', '///', 'criterion', 'proptest', 'nextest'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: choose a small thing that you do regularly, for example locking the front door or packing a bag. Write down three checks for it, one for the usual case and two for the edges. With the bag, for instance: if it rains, if I am coming back later than planned. You will notice that you think about the edges only when you are asked for them. This is what writing tests is about.</p>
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
