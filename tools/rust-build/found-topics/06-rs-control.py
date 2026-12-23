# Foundations 3.2: control flow. Follows The Rust Programming Language chapter 3.5 (if needs a bool condition, error
# E0308 for if number, if in a let, loop with break value, loop labels with 'outer, while, for over ranges and arrays,
# rev()), the Rust Reference on match (exhaustiveness, ranges, guards, _), and let else (stable since Rust 1.65) and
# if let chains (stable in edition 2024 since Rust 1.88, June 2025). Outputs come from real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-control')
K = RKit()

K.code('ifelse', r'''
fn main() {
    let temperature = 31;
    if temperature > 35 {
        println!("Very hot. Stay inside.");
    } else if temperature > 25 {
        println!("Warm. Drink water.");
    } else {
        println!("Pleasant.");
    }
    let clothes = if temperature > 25 { "cotton" } else { "sweater" };
    println!("wear {clothes}");
}
''')

K.code('notbool', r'''
fn main() {
    let number = 3;
    if number {
        println!("number was three");
    }
}
''', fail=True)

K.code('matchit', r'''
fn describe(marks: u32) -> &'static str {
    match marks {
        90..=100 => "excellent",
        75..=89 => "very good",
        50..=74 => "pass",
        0..=49 => "try again",
        _ => "not a valid mark",
    }
}

fn main() {
    for m in [95, 80, 50, 12, 140] {
        println!("{m}: {}", describe(m));
    }
    let day = 6;
    let kind = match day {
        6 | 7 => "weekend",
        1..=5 => "weekday",
        n if n > 7 => "no such day",
        _ => "unknown",
    };
    println!("day {day} is a {kind}");
}
''')

K.code('loopval', r'''
fn main() {
    let mut counter = 0;
    let result = loop {
        counter += 1;
        if counter == 10 {
            break counter * 2;      // break can carry a value out of loop
        }
    };
    println!("The result is {result}");
}
''')

K.code('labels', r'''
fn main() {
    let mut count = 0;
    'counting_up: loop {
        println!("count = {count}");
        let mut remaining = 10;
        loop {
            println!("remaining = {remaining}");
            if remaining == 9 {
                break;                    // leaves the inner loop only
            }
            if count == 2 {
                break 'counting_up;       // leaves the outer loop
            }
            remaining -= 1;
        }
        count += 1;
    }
    println!("End count = {count}");
}
''')

K.code('whilefor', r'''
fn main() {
    let mut number = 3;
    while number != 0 {
        println!("{number}!");
        number -= 1;
    }
    println!("LIFTOFF!!!");

    let planets = ["Mercury", "Venus", "Earth"];
    for p in planets {
        println!("hello {p}");
    }
    for (i, p) in planets.iter().enumerate() {
        println!("{i}: {p}");
    }
    for n in (1..4).rev() {
        print!("{n} ");
    }
    println!();
    for n in (0..10).step_by(3) {
        print!("{n} ");
    }
    println!();
}
''')

K.code('letelse', r'''
fn parse_age(text: &str) -> u32 {
    let Ok(age) = text.trim().parse::<u32>() else {
        return 0;                       // the else block must leave the function
    };
    age
}

fn main() {
    println!("{} {} {}", parse_age("14"), parse_age(" 30 "), parse_age("abc"));
    let reading: Option<i32> = Some(42);
    if let Some(v) = reading && v > 40 {     // an if let chain, Rust 2024
        println!("high reading {v}");
    }
}
''')

K.lesson('if', 'if, else if and else', f'''
{talk('if lets a program choose. If the condition is true, the first block runs, otherwise the else block. You can chain choices with else if. In Rust the condition must be a real bool. Writing if number, as you might in C or JavaScript, is an error. Because if is an expression, you can use it on the right side of a let, as long as both branches give the same type.')}
{run('ifelse')}
{run('notbool')}
{compiler('Rust never treats a number as true or false. Write the comparison you mean, such as <code>if number != 0</code>.')}
{note('No round brackets are needed around the condition. Curly braces around each branch are always required, even for one line.', 'tip')}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-if" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-ifelse" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-elif" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-nested" data-lang="rust"></div>
''', kw=['if', 'else if', 'condition', 'bool', 'E0308'])

K.lesson('match', 'match: choose by pattern', f'''
{talk('match compares a value against patterns, top to bottom, and runs the first arm that fits. Patterns can be exact values, several values joined with a vertical bar, ranges like 90 to 100, or guards that add an if. The underscore matches anything. match must be exhaustive, which means every possible value must be covered, so you cannot forget a case. Think of a coin sorting machine where every coin must fall into some slot.')}
{run('matchit')}
{table(['Pattern', 'Matches'], [
    ['<code>5</code>', 'exactly 5'],
    ['<code>6 | 7</code>', '6 or 7'],
    ['<code>90..=100</code>', '90 to 100, both included'],
    ['<code>n if n &gt; 7</code>', 'any value bigger than 7, bound to n (a guard)'],
    ['<code>_</code>', 'anything else'],
])}
{note('If you remove the _ arm from describe, rustc says error[E0004]: non-exhaustive patterns: 101_u32..=u32::MAX not covered. It names exactly which values you forgot.', 'exam')}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-switch" data-lang="rust"></div>
''', kw=['match', 'pattern', 'range pattern', 'guard', 'exhaustive', 'E0004'])

K.lesson('loop', 'loop, break with a value, and labels', f'''
{talk('loop repeats forever until you break out. break can carry a value out, which makes loop handy for retrying until something works. When loops are inside loops, a plain break leaves only the innermost one. Give the outer loop a label that starts with an apostrophe, like counting up, and break with that label to leave it.')}
{run('loopval')}
{run('labels')}
{viz('rsloop')}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-dowhile" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-break" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-infinite" data-lang="rust"></div>
''', kw=['loop', 'break', 'continue', 'loop label', 'break value'])

K.lesson('while', 'while and for', f'''
{talk('while repeats as long as a condition is true. for walks through every item of a collection or a range, and it is the loop Rust programmers use most, because it can never run past the end. 1 dot dot 4 is the range 1, 2, 3, without the 4. 1 dot dot equals 4 includes the 4. rev goes backwards, step by skips, and enumerate gives the position with each item.')}
{run('whilefor')}
{table(['Range', 'Values'], [
    ['<code>1..4</code>', '1, 2, 3'],
    ['<code>1..=4</code>', '1, 2, 3, 4'],
    ['<code>(1..4).rev()</code>', '3, 2, 1'],
    ['<code>(0..10).step_by(3)</code>', '0, 3, 6, 9'],
    ['<code>..</code> in a slice', 'the whole thing: <code>&amp;a[..]</code>'],
])}
{versus('Which loop?', ['Loop', 'Use it when', 'Example'], [
    ['for', 'You go through items or a range (most of the time)', 'for p in planets'],
    ['while', 'You repeat while a condition holds', 'while fuel > 0'],
    ['loop', 'You repeat until you decide to break, maybe with a value', 'retry until success'],
], 'Prefer for. Index based while loops can go out of bounds and are slower because each index is checked.')}

<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>
<div class="viz" data-viz="pk" data-pk="cf-while" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-for" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-foreach" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-nested-loops" data-lang="rust"></div>
<div class="viz" data-viz="pk" data-pk="cf-continue" data-lang="rust"></div>
''', kw=['while', 'for', 'range', 'rev', 'step_by', 'enumerate'])

K.lesson('letelse', 'let else and if let chains', f'''
{talk('Two newer tools make code flatter. let else unpacks a value and, if the pattern does not fit, runs an else block that must leave, for example with return. It became stable in Rust 1.65. if let chains, stable in Rust 1.88 for the 2024 edition, let you join an if let with more conditions using double ampersand.')}
{run('letelse')}
{ladder(
    '<p>if makes a choice, match sorts a value into the right box, and loops repeat work.</p>',
    '<p>if and match are expressions, so they produce values. match must be exhaustive. for loops over iterators, loop can break with a value, and labels pick which loop to leave.</p>',
    '<p>The compiler checks match exhaustiveness with a usefulness algorithm over the pattern space, which is why it can name the exact missing range. A for loop is sugar for calling IntoIterator::into_iter and then next in a loop until it gives None.</p>',
    '<p>Control flow is lowered to MIR as a graph of basic blocks. The borrow checker (NLL, non lexical lifetimes) works on this graph, which is why a borrow can end in the middle of a block, after its last use.</p>')}
''', kw=['let else', 'if let', 'if let chains', 'Rust 2024'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>if</b> needs a bool. It is an expression, so <code>let x = if c {{ a }} else {{ b }};</code> works when both branches have one type.',
    '<b>match</b> tries patterns top to bottom and must cover every value. Use |, ranges, guards and _.',
    '<b>loop</b> repeats until break, and break can carry a value. Labels like <code>\'outer</code> choose the loop to leave.',
    '<b>for</b> over ranges and collections is the safest loop. <code>..</code> excludes the end, <code>..=</code> includes it.',
    '<b>let else</b> and <b>if let chains</b> keep code flat.'],
    'Ownership and data 1.1: ownership, the heart of Rust.')}
{files('Two tasks: FizzBuzz with match and the digit sum with a while loop.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Does <code>if number { }</code> compile when number is an i32?', ['Yes', 'No, the condition must be a bool', 'Only if number is 1', 'Only in release'], 1, 'No truthy numbers.', 'E0308: expected bool, found integer.')
K.quiz('e', 'Which loop does Rust code use most to go through a list?', ['while', 'loop', 'for', 'goto'], 2, 'It cannot run past the end.', 'for x in list.')
K.quiz('e', 'Which values does <code>1..4</code> give?', ['1, 2, 3, 4', '1, 2, 3', '2, 3, 4', '0, 1, 2, 3'], 1, 'End excluded.', 'Use 1..=4 to include 4.')
K.quiz('m', 'What does <code>_</code> match in a match arm?', ['Nothing', 'Anything', 'Only zero', 'Only strings'], 1, 'The catch all.', 'Put it last.')
K.quiz('m', 'What is printed?', ['10', '20', '0', 'It does not compile'], 1, 'break carries a value.', 'counter is 10, times 2 is 20.', code='let mut c = 0;\nlet r = loop {\n    c += 1;\n    if c == 10 { break c * 2; }\n};\nprintln!("{r}");')
K.quiz('m', 'How do you leave an outer loop from an inner one?', ['break twice', 'Label it and use break with the label', 'return', 'continue outer'], 1, 'An apostrophe name.', "<code>break 'counting_up;</code>")
K.quiz('m', 'A match without a _ arm on a u32 that covers only 0..=100 gives', ['A warning', 'error[E0004] non-exhaustive patterns', 'A panic at run time', 'Nothing'], 1, 'Exhaustive.', 'It names 101 to u32::MAX.')
K.quiz('h', 'What is true about the else block of a let else?', ['It is optional', 'It must diverge, for example return, break or panic', 'It runs after the let', 'It must return a value'], 1, 'It cannot fall through.', 'The bound names would not exist otherwise.')
K.quiz('h', 'Which loop is sugar for IntoIterator and next() until None?', ['while', 'for', 'loop', 'match'], 1, 'Iterators.', 'You build iterators in Building abstractions 3.2.')
K.quiz('h', 'Both branches of <code>let x = if c { 5 } else { "five" };</code> must', ['Be the same type', 'End with semicolons', 'Use return', 'Be numbers'], 0, 'An expression has one type.', 'Otherwise E0308: if and else have incompatible types.')
K.quiz('x', 'Why is a for loop over a slice often faster than a while loop with an index?', ['for uses threads', 'The iterator knows the length, so per item bounds checks can be removed', 'while is interpreted', 'for skips items'], 1, 'Bounds checks.', 'Indexing checks every access unless the optimiser proves it safe.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many times does the body of <code>for n in 3..8</code> run?', '5', 'End minus start.', ['3, 4, 5, 6, 7.', '8 is excluded.', eq('8 - 3 = 5')], check=5)
K.calc('e', 'A while loop starts with number = 3 and subtracts 1 until it is 0. How many lines like 3! does it print?', '3', 'Count down.', ['3!, 2!, 1!.', 'At 0 the loop stops.', eq('3 lines')], check=3)
K.calc('m', 'Sum of every n in <code>1..=10</code> that is not a multiple of 3.', '37', 'Total minus multiples of 3.', ['1 + ... + 10 = 55.', 'Multiples of 3: 3 + 6 + 9 = 18.', eq('55 - 18 = 37')], check=37)
K.calc('m', 'What does <code>(0..20).step_by(4)</code> give as its last number?', '16', 'Count by 4.', ['0, 4, 8, 12, 16.', '20 is excluded.', eq('16')], check=16)
K.calc('h', 'In the labels example, what is the End count?', '2', 'The outer break happens when count is 2.', ['count 0 and 1 finish their inner loop.', 'At count 2 the inner loop breaks the outer one before count += 1.', eq('End count = 2')], check=2)
K.calc('h', 'A loop doubles x from 1 until x is over 1000 and breaks with x. What value does it give?', '1024', 'Powers of 2.', ['1, 2, 4, ..., 512 are not over 1000.', 'The next one is 1024.', eq('1024')], check=1024)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fizz', 'e', 'FizzBuzz with match',
         '<p>Write <code>fizzbuzz(n: u32) -&gt; String</code>. Return "FizzBuzz" if n divides by 15, "Fizz" if by 3, "Buzz" if by 5, otherwise the number as text. Try <code>match (n % 3, n % 5)</code>.</p>',
         '''
fn fizzbuzz(n: u32) -> String {
    todo!()
}
''', [('fizzbuzz(15)', '"FizzBuzz"'), ('fizzbuzz(9)', '"Fizz"'), ('fizzbuzz(10)', '"Buzz"'), ('fizzbuzz(7)', '"7"')],
         '''
fn fizzbuzz(n: u32) -> String {
    match (n % 3, n % 5) {
        (0, 0) => "FizzBuzz".to_string(),
        (0, _) => "Fizz".to_string(),
        (_, 0) => "Buzz".to_string(),
        _ => n.to_string(),
    }
}
''', 'Match on a tuple of two remainders.', '<p>Matching on a tuple handles all four cases with no nested if.</p>')
K.assign('digits', 'm', 'Digit sum with while',
         '<p>Write <code>digit_sum(n: u64) -&gt; u64</code> that adds the digits of n. Use <code>while n &gt; 0</code>, <code>n % 10</code> and <code>n /= 10</code> (make a mutable copy first).</p>',
         '''
fn digit_sum(n: u64) -> u64 {
    todo!()
}
''', [('digit_sum(1234)', '10u64'), ('digit_sum(0)', '0u64'), ('digit_sum(9999)', '36u64')],
         '''
fn digit_sum(n: u64) -> u64 {
    let mut n = n;
    let mut sum = 0;
    while n > 0 {
        sum += n % 10;
        n /= 10;
    }
    sum
}
''', '<code>let mut n = n;</code> shadows the parameter with a changeable copy.', '<p>% 10 gives the last digit and /= 10 removes it.</p>')

K.must('if', 'The condition must be a bool. if is an expression and both branches must have the same type.')
K.must('match', 'Arms are tried top to bottom. Every possible value must be covered (E0004 otherwise). Patterns: values, |, ranges, guards, _.')
K.must('loop', 'loop repeats until break, and break can return a value. Labels pick which loop break or continue applies to.')
K.must('for and ranges', 'for is the main loop. 1..4 excludes 4, 1..=4 includes it. rev, step_by and enumerate change the walk.')
K.must('Newer forms', 'let else (1.65) leaves early when a pattern fails. if let chains joined with && are stable in edition 2024.')

T = K.topic(
    slug='rs-control', topic='rs-control', step=(3, 'Functions and flow', 'rs-f3', 'Functions, expressions, decisions and loops.', 'Beginner'),
    title='Control flow: if, match and loops', short='Control flow', badge='3.2', minutes=45,
    lead='Make decisions with if and match, repeat with loop, while and for, break out of nested loops with labels, and use let else and if let chains.',
    desc='Rust control flow, if else, bool condition, match, patterns, guard, exhaustive, E0004, loop, break value, loop labels, while, for, range, rev, step_by, enumerate, let else, if let chains',
    summary='if, match, loop, while, for, labels, let else and if let chains.',
    keywords=['if', 'match', 'loop', 'while', 'for', 'range'],
    recap='<p>if needs a real bool, match must cover every case, and for over ranges and collections is the everyday loop.</p>',
    added='2026-12-03')
