# Foundations 3.2: control flow. Follows The Rust Programming Language chapter 3.5 (if needs a bool condition, error
# E0308 for if number, if in a let, loop with break value, loop labels with 'outer, while, for over ranges and arrays,
# rev()), the Rust Reference on match (exhaustiveness, ranges, guards, _), and let else (stable since Rust 1.65) and
# if let chains (stable in edition 2024 since Rust 1.88, June 2025). Outputs come from real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene, flow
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
<h3>The umbrella at the front door</h3>
<p>You stand at the front door, look up at the sky, and decide. If it is raining, you take the umbrella. If it only looks like rain, the thin jacket. Otherwise nothing. You ask these questions in a certain order, and as soon as one answer is yes, you stop asking.</p>
<p>A program without such decisions would do precisely the same thing every time, like a music box. With <code>if</code> it can look at the sky.</p>
{run('ifelse')}
<h3>Going through with 31 degrees</h3>
<p>First question: is it more than 35. No. Second question: is it more than 25. Yes, so the line with the water is printed, and the rest is skipped. The <code>else</code> at the end is only for those cases in which every question before it was answered with no.</p>
<p>Then comes the line with the clothes. Here <code>if</code> stands to the right of an equals sign. You already know from the last chapter that nearly everything in Rust has a value. So does <code>if</code>: its value is that of the branch that was taken. 31 is more than 25, so &ldquo;cotton&rdquo;.</p>
<p>Both branches have to give back the same kind of thing. If the first gives a text and the second a number, the compiler refuses, because it has to know beforehand which kind of value will be in <code>clothes</code>.</p>
{run('notbool')}
{compiler('Rust never treats a number as true or false. Write the comparison you mean, such as <code>if number != 0</code>.')}
<h3>Why a number is not a yes</h3>
<p>In C, Python and JavaScript you can write <code>if number</code>, and it means: if the number is not zero. That is short, but it is a riddle. Does the zero mean that there is nothing there, or that somebody really measured zero. Here is a typical story from it: a form asks for the number of children, someone enters 0, and the program says that the field has not been filled in.</p>
<p>Rust does not guess. It wants a yes or a no, and if you mean &ldquo;not zero&rdquo;, you write <code>number != 0</code>. A few characters more, and nobody who reads it has to think about what was meant.</p>
<p>There is a second advantage. In C, <code>if (x = 5)</code> is allowed. It looks like a question, but it sets x to 5 and always counts as yes. In Rust an assignment has no truth value, so this slip is found while building.</p>
{note('No round brackets are needed around the condition. Curly braces around each branch are always required, even for one line.', 'tip')}
{flow('rust', 'cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested')}
<h3>Trying out the four flowcharts</h3>
<p>There are four small animations above, and in each one the box that is just being worked on lights up. In the first there is only a yes. In the second there are two paths. In the third there is a ladder of questions about marks. Set the marks there to 75, exactly on the edge, and watch which grade comes out. With <code>&gt;=</code> it is the B. If only <code>&gt;</code> stood there, it would be the C. Many mistakes with conditions sit precisely on such an edge, and so you should always test the edge itself as well as one below it.</p>
<p>In the fourth there is a question inside a question. Choose &ldquo;No ticket&rdquo; and you will see that the age is never asked. It would be pointless as well.</p>
''', kw=['if', 'else if', 'condition', 'bool', 'E0308'])

K.lesson('match', 'match: choose by pattern', f'''
<h3>The coin sorter</h3>
<p>In a bank there is a machine for coins. You tip a bag into it at the top, and the coins roll along a rail with holes of different sizes. Each coin falls into the first hole that it fits through. At the end of the rail there is a box for everything that has fitted nowhere: foreign coins, buttons, a washer.</p>
<p><code>match</code> is this rail. A value rolls along, from top to bottom, and falls into the first place that fits it. The holes are called patterns, and each line with an arrow <code>=&gt;</code> is called an arm.</p>
{run('matchit')}
<h3>Which hole does each number take</h3>
<p><code>90..=100</code> is a range, and both ends belong to it. 95 falls in there. 80 falls in the second one, 50 exactly on the edge of the third one. 12 goes in the fourth. 140 fits nowhere and lands in the box at the end, <code>_</code>, &ldquo;not a valid mark&rdquo;.</p>
<p>In the second part you see two further kinds of holes. <code>6 | 7</code> means 6 or 7. And <code>n if n &gt; 7</code> takes any number at first, gives it the name n, and then asks an additional question. This is called a guard, like the person at the door of a club who looks at the ticket and also at the shoes.</p>
<p>And here too <code>match</code> gives back a value, which goes directly into <code>kind</code>.</p>
{table(['Pattern', 'Matches'], [
    ['<code>5</code>', 'exactly 5'],
    ['<code>6 | 7</code>', '6 or 7'],
    ['<code>90..=100</code>', '90 to 100, both included'],
    ['<code>n if n &gt; 7</code>', 'any value bigger than 7, bound to n (a guard)'],
    ['<code>_</code>', 'anything else'],
])}
<h3>The best thing about it: you cannot forget anything</h3>
<p>Suppose you delete the line with the <code>_</code>. Then the compiler asks what is to happen with the marks from 101 onwards. It does not say &ldquo;something is missing&rdquo;. It names the gap precisely. The machine is not switched on until there is a place for each possible coin.</p>
<p>This becomes really valuable later. Imagine a program that knows three ways of paying, and it looks at them in twelve different places. Now a fourth is added. In other languages you search for the twelve places and find eleven. In Rust you add the fourth way, and the compiler gives you a list of all twelve. This only works if you do not use <code>_</code> everywhere out of habit, because the box at the end swallows new things without a word.</p>
{note('If you remove the _ arm from describe, rustc says error[E0004]: non-exhaustive patterns: 101_u32..=u32::MAX not covered. It names exactly which values you forgot.', 'exam')}
{flow('rust', 'cf-switch')}
<h3>The traffic light in the flowchart</h3>
<p>Choose the colours one after the other and at the end blue. At blue all three questions are answered with no, and it lands in the last arm: &ldquo;Careful, light is broken&rdquo;. In code you should always think about what the blue light is in your case. Things you thought impossible do turn up, usually on a Sunday.</p>
''', kw=['match', 'pattern', 'range pattern', 'guard', 'exhaustive', 'E0004'])

K.lesson('loop', 'loop, break with a value, and labels', f'''
<h3>Trying until the door opens</h3>
<p>You have a bunch with eight keys and stand in front of a cellar door. You take the first, try it, take the next one. You do not know beforehand how many attempts it will be. What you do know is when you will stop: as soon as the door opens. And then you are holding the right key in your hand.</p>
<p>This is <code>loop</code>. It repeats what is in the brackets until somebody says <code>break</code>. And <code>break</code> can bring something with it, like the key in your hand.</p>
{run('loopval')}
<h3>Counting along</h3>
<p>The counter goes up by one in each round. At 10 the condition is true, and <code>break counter * 2</code> ends the loop and gives back 20. This value goes to <code>result</code>. In other languages you would have to create a variable before the loop and fill it inside. Here the loop itself is the answer.</p>
{viz('rsloop')}
<h3>Watching with your own numbers</h3>
<p>In the animation you can set four things: where it starts, where it ends, which multiples are left out, and from when on it stops. With the values as they are, 1, 2, 4 and 5 are added, and that makes 12. The 3 and the 6 are skipped with <code>continue</code>. At 7 comes <code>break</code>, although the 8 would still have been in the range.</p>
<p>The difference between the two words is like the one at a buffet. <code>continue</code> means: I do not like this dish, on to the next. <code>break</code> means: I am full, I am going back to my seat.</p>
<p>Then set the start to 9 and the end to 4. The loop does not run at all, not even once. This is not a mistake, it is an empty range, and you should know that it causes no complaint.</p>
{run('labels')}
<h3>Loops inside loops</h3>
<p>Think of looking for a word in a book. The outer loop goes from page to page, the inner one from line to line. If you have found the word, you do not only want to stop with this page. You want to close the book.</p>
<p>A plain <code>break</code> only leaves the innermost loop. If you mean the outer one, it needs a name. <code>'counting_up:</code> is such a name, with an apostrophe at the front. And <code>break 'counting_up</code> says: out of this one.</p>
<p>Go through the output with it. With count 0 the inner loop prints 10 and 9 and then stops with the plain <code>break</code>. The same with count 1. With count 2 it only prints the 10, because then the second question is true, and everything ends at once. This is why the last line says 2 and not 3.</p>
{flow('rust', 'cf-dowhile', 'cf-break', 'cf-infinite')}
<h3>The three flowcharts for this</h3>
<p>The first one shows how to ask only at the end. A telephone wants the PIN at least once, no matter what. Rust has no special word for this. You write <code>loop</code> and put the <code>if</code> with the <code>break</code> at the bottom.</p>
<p>The second shows searching through drawers. Look for a number that is right at the front and then for one that is missing. With the first there are two rounds, with the second one all drawers are opened.</p>
<p>The third shows a mistake that you will also make. Press &ldquo;Forget it&rdquo; and the counter is no longer moved. The question gets the same answer for ever. On your computer the fan gets loud, and you stop the program with Ctrl and C. After that look for the line that was supposed to bring you closer to the end.</p>
''', kw=['loop', 'break', 'continue', 'loop label', 'break value'])

K.lesson('while', 'while and for', f'''
<h3>Bailing out the boat and dealing out the cards</h3>
<p>There are two further ways of repeating. In a boat there is water, and you bail as long as water is in it. Before each bucket you look. You do not know how many it will be. That is <code>while</code>.</p>
<p>Dealing cards is different. There are 32, and each one is dealt once. Nobody counts along and nobody asks whether it is enough. When the pile is empty, you are done. That is <code>for</code>.</p>
{run('whilefor')}
<h3>Going through the output</h3>
<p><code>while number != 0</code> counts 3, 2, 1. At 0 the answer to the question is no, and then comes LIFTOFF.</p>
<p><code>for p in planets</code> takes one planet after the other. There is no counter that could be wrong, no end that you could overshoot. That is why this is the form you will use in nine out of ten cases.</p>
<p><code>enumerate()</code> gives you the number of the place as well, starting from zero. The last two lines show how a range can be turned round and how one can jump: <code>(1..4).rev()</code> gives 3, 2, 1, and <code>(0..10).step_by(3)</code> gives 0, 3, 6, 9.</p>
{table(['Range', 'Values'], [
    ['<code>1..4</code>', '1, 2, 3'],
    ['<code>1..=4</code>', '1, 2, 3, 4'],
    ['<code>(1..4).rev()</code>', '3, 2, 1'],
    ['<code>(0..10).step_by(3)</code>', '0, 3, 6, 9'],
    ['<code>..</code> in a slice', 'the whole thing: <code>&amp;a[..]</code>'],
])}
<h3>The fence and the posts</h3>
<p><code>1..4</code> ends before the 4. It is three numbers. This takes getting used to and has a good reason: 4 minus 1 is 3, so the length can be read off directly. And <code>0..len</code> hits exactly all the places of a list, because the last place is always one less than the length.</p>
<p>If you want the end to be included, you write <code>1..=4</code>. The equals sign says: up to and including.</p>
<p>The mistake that comes from this has a name of its own, the fence post error. If you put up a fence that is 10 metres long with a post at every metre, you need 11 posts and not 10. Whenever something is wrong by exactly one, look at the edges.</p>
{versus('Which loop?', ['Loop', 'Use it when', 'Example'], [
    ['for', 'You go through items or a range (most of the time)', 'for p in planets'],
    ['while', 'You repeat while a condition holds', 'while fuel > 0'],
    ['loop', 'You repeat until you decide to break, maybe with a value', 'retry until success'],
], 'Prefer for. Index based while loops can go out of bounds and are slower because each index is checked.')}
<h3>Why for is also the fastest</h3>
<p>With <code>while i &lt; list.len()</code> and <code>list[i]</code> Rust checks in each round whether the place exists. With <code>for</code> it does not have to, because the list itself hands out its things, and it knows how many it has. With a million entries that is a million questions fewer. Mostly you will not notice it. But it is pleasant that the safest way of writing it is also the quickest.</p>
{flow('rust', 'cf-while', 'cf-for', 'cf-foreach', 'cf-nested-loops', 'cf-continue')}
<h3>Five flowcharts to play with</h3>
<p>In the first one you save up for a cricket bat. 500 rupees, 120 each week. After four weeks there are 480, and it is not enough. After the fifth there are 600. So the answer is 5, and this shows that a <code>while</code> loop often shoots a little past the goal.</p>
<p>The second adds up numbers, the third washes fruit. The fourth builds a multiplication table, and with 3 rows and 4 columns the inner part runs 12 times. Remember this multiplication. With 1,000 rows and 1,000 columns it is a million times, and that is the most frequent reason why a program that was fast with small data is suddenly slow.</p>
<p>The fifth one leaves out the days on which the step counter was not worn. That is <code>continue</code> again.</p>
''', kw=['while', 'for', 'range', 'rev', 'step_by', 'enumerate'])

K.lesson('letelse', 'let else and if let chains', f'''
<h3>The ticket inspection at the entrance</h3>
<p>At a concert the tickets are checked at the entrance. Whoever has none goes home, there and then. Everyone inside has a ticket, and nobody has to ask again. It would be tiresome if inside, at the bar, at the cloakroom and at your seat somebody asked each time whether you have a ticket at all.</p>
<p><code>let else</code> is this inspection. It unpacks something, and if the thing is not there, you have to leave the function at once. After that you can work with the value as if there had never been any doubt.</p>
{run('letelse')}
<h3>What the three calls do</h3>
<p>&ldquo;14&rdquo; can be turned into a number, so 14. &ldquo; 30 &rdquo; has spaces round it, <code>trim</code> takes them away, and 30 comes out. &ldquo;abc&rdquo; is not a number. Here the <code>else</code> part steps in, and <code>return 0</code> leaves the function.</p>
<p>Look at where <code>age</code> can be used. Without <code>let else</code> you would have an <code>if</code> or a <code>match</code>, and all the further work would be indented inside it. With three such checks one after the other everything would slide to the right. Like this the code stays straight, and at the top is what has to be fulfilled.</p>
<p>The compiler insists that the <code>else</code> part really leaves: with <code>return</code>, <code>break</code>, <code>continue</code> or by stopping the program. An inspector who sends somebody home but lets them in is not allowed.</p>
<h3>Two questions in one breath</h3>
<p><code>if let Some(v) = reading &amp;&amp; v &gt; 40</code> asks two things. Is there a value in the box at all, and if yes, is it above 40. The second question already uses the <code>v</code> that the first one has unpacked. Before Rust 1.88 you had to put two <code>if</code> inside each other for this.</p>
<p>It only works with the edition of 2024. If you see an error at this point in an older project, look in <code>Cargo.toml</code>.</p>
<h3>A second example: the lock keeper on the Saimaa canal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Aino looks after a lock on a canal in Finland. In her working day all the forms from this chapter turn up, and she has never written a line of code.</p>
<p>In the morning she asks a yes and no question: is the ice off the gate. If not, everything stops there, and she calls the office. This is <code>let else</code>. The rest of the day only happens if this is fulfilled.</p>
<p>When a boat arrives, she looks at what it is. Freight ship: whole chamber, radio first. Sailing boat with a mast over 12 metres: have the bridge raised. Motor boat: wait until there are three of them. Something else, a raft for instance: call and ask. This is a <code>match</code>, with a guard for the mast and a box at the end for the raft.</p>
<p>Then the chamber is filled. As long as the water inside is lower than outside, the valve stays open, and she looks every minute. That is <code>while</code>. She does not know beforehand whether it will take 8 minutes or 11.</p>
<p>After that she goes along the boats and writes down the name of each one. That is <code>for</code>. If a boat has already been written down, she skips it, <code>continue</code>. If the siren sounds in between, she drops everything, <code>break</code>.</p>
<p>And the whole thing begins again from the front until the last boat before closing time. This is the <code>loop</code> around it, and when the siren sounds she does not only want to leave the list of names but the whole operation, so the outer loop would need a name.</p>
<p>Let us count: on a summer day there are 14 lockings with on average 5 boats. The inner part, writing down a name, happens 14 times 5, so 70 times. If the writing takes half a minute, that is 35 minutes in a day. If Aino wants to save time, she does not have to think about the 14 but about the 70.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>if makes a choice, match sorts a value into the right box, and loops repeat work.</p>',
    '<p>if and match are expressions, so they produce values. match must be exhaustive. for loops over iterators, loop can break with a value, and labels pick which loop to leave.</p>',
    '<p>The compiler checks match exhaustiveness with a usefulness algorithm over the pattern space, which is why it can name the exact missing range. A for loop is sugar for calling IntoIterator::into_iter and then next in a loop until it gives None.</p>',
    '<p>Control flow is lowered to MIR as a graph of basic blocks. The borrow checker (NLL, non lexical lifetimes) works on this graph, which is why a borrow can end in the middle of a block, after its last use.</p>')}
<h3>A wrong belief: match is only a prettier if</h3>
<p>You can replace every <code>match</code> by a chain of <code>if</code>, that is true. But something gets lost on the way. With a chain of <code>if</code> the compiler does not know whether you have thought of all the cases. It only sees questions. With <code>match</code> it sees the whole rail and can check whether there is a gap.</p>
<p>A simple rule for choosing: if you ask about the same thing again and again, take <code>match</code>. If you ask about different things, for example first the weather and then the time, take <code>if</code>.</p>
''', kw=['let else', 'if let', 'if let chains', 'Rust 2024'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: watch yourself doing some work at home, such as laying the table or sorting the washing. Which part is a <code>for</code>, which one a <code>while</code>, where do you make a <code>match</code>. With the washing the rail with the holes is very easy to see, and you will certainly also find the box for the things that fit nowhere.</p>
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
