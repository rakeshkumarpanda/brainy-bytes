# Foundations 3.1: functions, statements and expressions, comments and printing. Follows The Rust Programming Language
# chapter 3.3 (fn, snake_case, parameters need types, statements do not return values, a block is an expression, the
# last expression without a semicolon is the return value, error E0308 with "remove this semicolon"), chapter 3.4
# (comments), the std::fmt documentation ({}, {:?}, {:#?}, width, precision, alignment, named and inline arguments),
# rustdoc comments (/// and //!) and the never type ! stable since Rust 1.100.0 (12 November 2026).
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-funcs')
K = RKit()

K.code('basic', r'''
fn main() {
    say_hello("Ravi");
    let area = rectangle_area(4, 7);
    println!("area = {area}");
    println!("bmi = {:.1}", bmi(68.0, 1.72));
}

fn say_hello(name: &str) {
    println!("Hello, {name}!");
}

fn rectangle_area(width: u32, height: u32) -> u32 {
    width * height              // no semicolon: this value is returned
}

fn bmi(weight_kg: f64, height_m: f64) -> f64 {
    weight_kg / (height_m * height_m)
}
''')

K.code('blocks', r'''
fn main() {
    let y = {
        let x = 3;
        x + 1                   // the block's value
    };
    println!("y = {y}");

    let marks = 72;
    let grade = if marks >= 90 { "A" } else if marks >= 60 { "B" } else { "C" };
    println!("grade {grade}");

    let nothing = ();          // what a block ending in ; gives back
    println!("{nothing:?}");
}
''')

K.code('semi', r'''
fn plus_one(x: i32) -> i32 {
    x + 1;
}

fn main() {
    println!("{}", plus_one(5));
}
''', fail=True)

K.code('early', r'''
fn ticket_price(age: u32) -> u32 {
    if age < 5 {
        return 0;                // leave early: small children are free
    }
    if age >= 60 {
        return 50;
    }
    100
}

fn main() {
    for age in [3, 30, 65] {
        println!("age {age}: {} rupees", ticket_price(age));
    }
}
''')

K.code('tuple', r'''
fn min_max(values: &[i32]) -> (i32, i32) {
    let mut lo = values[0];
    let mut hi = values[0];
    for &v in values {
        if v < lo { lo = v; }
        if v > hi { hi = v; }
    }
    (lo, hi)
}

fn main() {
    let temps = [31, 27, 35, 29, 33];
    let (low, high) = min_max(&temps);
    println!("lowest {low}, highest {high}, range {}", high - low);
}
''')

K.code('fmt', r'''
fn main() {
    let name = "Asha";
    let pi = 3.14159265;
    let items = vec![3, 1, 4];
    println!("{name} has {} items", items.len());
    println!("{:?}", items);             // Debug format
    println!("{:>8}|", name);            // right align in 8
    println!("{:<8}|", name);            // left align
    println!("{:^8}|", name);            // centre
    println!("{pi:.2}");                 // 2 decimals
    println!("{:08.3}", pi);             // width 8, zero padded
    println!("{:b} {:x} {:o}", 10, 255, 8);
    eprintln!("this line goes to standard error");
    let text = format!("{name}-{}", 42);
    println!("{text}");
}
''')

K.code('recur', r'''
fn factorial(n: u64) -> u64 {
    if n == 0 { 1 } else { n * factorial(n - 1) }
}

fn main() {
    println!("5! = {}", factorial(5));
}
''')

K.lesson('fn', 'Writing functions', f'''
<h3>The hatch between kitchen and dining room</h3>
<p>In some old inns there is a hatch in the wall between the kitchen and the dining room. The waiter pushes a slip through: two soups, one without onions. A while later two soups come out. What happens in between the waiter cannot see and does not need to know. If the kitchen buys a new stove tomorrow, nothing changes at the hatch.</p>
<p>A function is such a kitchen with a hatch. You push something in, something is done with it, and something comes out. What you push in are the parameters. What comes out is the return value. And the most useful thing about it is the wall: whoever uses the function only has to know the hatch.</p>
{run('basic')}
{wwh('A named block of code with typed inputs (parameters) and an optional typed output (return type).',
     'To reuse a calculation, give it a clear name and test it on its own.',
     'Call it with its name and arguments: <code>rectangle_area(4, 7)</code>. The body runs and the last expression is the result.')}
<h3>Three functions looked at closely</h3>
<p><code>say_hello(name: &amp;str)</code> takes a text and prints a greeting. Nothing comes out of the hatch. It does something, but it gives nothing back.</p>
<p><code>rectangle_area(width: u32, height: u32) -&gt; u32</code> takes two whole numbers. The arrow says: a whole number comes out. In the body there is only <code>width * height</code>. 4 times 7 is 28, and this is what the second line shows.</p>
<p><code>bmi</code> works with decimal numbers. 68 divided by 1.72 times 1.72 is 68 divided by 2.9584, and that is 22.985. In the output there is <code>23.0</code>, because <code>{{:.1}}</code> asks for one place after the decimal point.</p>
<p>Notice as well that <code>main</code> is right at the top and calls functions that only come further down. In Rust the order in the file does not matter. This is practical, since you can put the most important thing at the top, as in a newspaper.</p>
{table(['Part', 'Example', 'Rule'], [
    ['Name', '<code>rectangle_area</code>', 'snake_case'],
    ['Parameters', '<code>(width: u32, height: u32)</code>', 'Every parameter needs a type'],
    ['Return type', '<code>-&gt; u32</code>', 'Leave it out when nothing is returned (then it is unit ())'],
    ['Body', '<code>{{ width * height }}</code>', 'The last expression is the value returned'],
])}
<h3>Why the types have to be written down here</h3>
<p>With variables Rust works out the type on its own. For functions you have to write it, for each parameter and for what comes back. The compiler could work it out in many cases, but the people who made Rust decided against it.</p>
<p>Think of the hatch again. There is a small sign on it: &ldquo;Orders here, on a slip, please with table number.&rdquo; The sign is a contract. If the kitchen does something else inside, it is the kitchen&rsquo;s mistake. If the waiter pushes in a banknote, it is the waiter&rsquo;s mistake. Without the sign you could only ever say that something somehow does not fit.</p>
<p>It is the same with the compiler. Because the types are fixed at the border, it can tell you on which side of the wall the mistake is. And you can read the first line of a function and know how to use it, without looking inside.</p>
<h3>How long should a function be</h3>
<p>There is no law. A useful test is the name. If you can say in three or four words what the function does, it has the right size. If you need an &ldquo;and&rdquo; for it, such as &ldquo;reads the file and works out the average and prints it&rdquo;, these are three functions. In the end it is a question of being able to test each one on its own.</p>
''', kw=['fn', 'function', 'parameter', 'return type', 'snake_case'])

K.lesson('expr', 'Statements and expressions', f'''
<h3>The question and the remark</h3>
<p>In a conversation there are two kinds of sentences. &ldquo;What time is it&rdquo; gets something back. &ldquo;I am closing the window now&rdquo; is a remark, nobody hands you anything for it. Both are useful, but you only wait for an answer with the first.</p>
<p>In Rust this difference is called expression and statement. An expression has a value: <code>5 + 6</code> has the value 11. A statement does something and has none: <code>let x = 5;</code> creates a variable, and that is all.</p>
<p>In most languages this is a detail for specialists. In Rust it is what the whole language is built on, because surprisingly many things are expressions. A block in curly brackets has a value. An <code>if</code> has a value. Even a loop can have one.</p>
{run('blocks')}
<h3>The value of a block</h3>
<p>Look at the first part. There is a block with two lines: <code>let x = 3;</code> and <code>x + 1</code>. The first ends with a semicolon, the second does not. The value of the whole block is the last line without a semicolon, so 4. That is assigned to <code>y</code>.</p>
<p>The <code>x</code> lives only inside this block. This is a neat way of calculating something with a few intermediate steps without the helper names lying around afterwards. Like a workbench that folds away when you are finished.</p>
<p>The second part does the same with <code>if</code>. With 72 marks the first condition is not true, the second is, and the value of the whole construction is <code>"B"</code>. In other languages you would first create an empty variable and then fill it in three places. Here there is one place.</p>
{viz('rsexpr')}
<h3>Watching the semicolon</h3>
<p>Play the animation once with the values as they are. 40 times 2 is 80, plus 5 makes 85, and 85 is what comes out of the function. Then tick the box &ldquo;Put a semicolon after the last line&rdquo; and play it again. Now nothing comes out at the end, and the compiler complains.</p>
<p>One single character, and the function does something completely different. A semicolon means: do it and throw away the result. You can hear it as &ldquo;and that was that&rdquo;.</p>
{run('semi')}
{compiler('error[E0308]: mismatched types. The function promised i32, but the body gives back the unit type () because of the semicolon. The help line says exactly what to do: remove this semicolon to return this value.')}
<h3>The most frequent mistake of the first week</h3>
<p>You will make this mistake, everyone does, because in other languages there has to be a semicolon at the end of each line. So remember what the message looks like. &ldquo;expected i32, found ()&rdquo; says: a number was promised, and nothing came out of the hatch. And with it the compiler draws an arrow to the semicolon and tells you to remove it.</p>
<p>Once you have understood why the message comes, the opposite is easy too. If a function is not supposed to give anything back, then put a semicolon after the last line, and everything is fine.</p>
{table(['Code', 'Kind', 'Value'], [
    ['<code>let x = 5;</code>', 'Statement', 'none'],
    ['<code>5 + 6</code>', 'Expression', '11'],
    ['<code>{{ let a = 2; a * 3 }}</code>', 'Expression (a block)', '6'],
    ['<code>a * 3;</code>', 'Statement (expression with a semicolon)', '() unit'],
    ['<code>if x > 0 {{ 1 }} else {{ 2 }}</code>', 'Expression', '1 or 2'],
])}
''', kw=['statement', 'expression', 'semicolon', 'block', 'E0308', 'unit'])

K.lesson('return', 'return, early exits and returning several values', f'''
<h3>Leaving the queue early</h3>
<p>At the post office there is a queue. A person comes in who only wants to put a letter in the box. They do not queue. They put the letter in and leave again. Everybody else goes the normal way.</p>
<p><code>return</code> is this shortcut. It ends the function at once and gives back the value that stands behind it. In Rust you use it only for such early exits. On the normal way the last line without a semicolon is enough.</p>
{run('early')}
<h3>Following the three ages</h3>
<p>At 3 the first condition is true. <code>return 0</code> ends the function, and the rest is never looked at. At 30 neither condition is true, and so the last line counts: 100. At 65 it is the second one: 50.</p>
<p>This pattern has a name, guard clauses. You deal with the special cases first, one after the other, and send them away. What is left at the bottom is the normal case, without any indentation and easy to read. The alternative would be an <code>if</code> in an <code>else</code> in an <code>if</code>, and after the third level nobody can find the way out.</p>
{run('tuple')}
<h3>Giving back several things at once</h3>
<p>A function has only one hatch. If two things are supposed to come out, you put them on a tray. The tray is the tuple from the last chapter. <code>-&gt; (i32, i32)</code> promises two whole numbers, and <code>(lo, hi)</code> in the last line delivers them. Where the function is called, <code>let (low, high) = ...</code> unpacks the tray again.</p>
<p>Follow the search with the five temperatures 31, 27, 35, 29 and 33. At the beginning 31 is the smallest and the largest. At 27 the smallest becomes 27. At 35 the largest becomes 35. The other two change nothing. So 27 and 35, and the range is 8.</p>
<p>With two values a tuple is good. From four onwards nobody knows any more which one is which. Then you give the parts names, and for that there are structs, which come in the next section.</p>
<p>One more thing about this function, since you are learning to look closely: what happens with an empty list. <code>values[0]</code> would then reach for something that does not exist, and the program would stop. In a real program you would give back an <code>Option</code> here. The tuple would be in the box, and for an empty list there would be <code>None</code>.</p>
{note('A function that never returns at all, like one that exits the process or loops forever, has the return type <code>!</code>, called the never type. It became fully stable in Rust 1.100 (November 2026).', 'tip')}
''', kw=['return', 'early return', 'tuple return', 'never type'])

K.lesson('print', 'Printing and formatting', f'''
<h3>The form with the blanks</h3>
<p>You know forms from the council in which it says &ldquo;Name: ........ Date of birth: ........&rdquo;. The text is fixed, and the gaps are filled in. <code>println!</code> works like this. The curly brackets are the gaps, and what stands after the comma, or the name inside the bracket, is what goes in.</p>
{run('fmt')}
<h3>Going through line by line</h3>
<p>The first line has both forms in it. <code>{{name}}</code> takes the variable with this name. <code>{{}}</code> takes the next thing after the comma, here the number of items.</p>
<p><code>{{:?}}</code> is the second view of a value. There is one for people and one for programmers. For people it says Asha. For programmers it says &ldquo;Asha&rdquo; with the quotation marks, so that you can see that it is a text, and lists are shown with brackets and commas. When you are looking for a mistake, you nearly always want the second.</p>
<p>Then come three lines with the same name in a field that is eight places wide. <code>&gt;</code> pushes it to the right, <code>&lt;</code> to the left, and <code>^</code> into the middle. The vertical line at the end is only there so that you can see where the field ends. You need this when you want to print columns of numbers one below the other.</p>
<p><code>{{pi:.2}}</code> cuts to two places after the decimal point, and it rounds while doing so. <code>{{:08.3}}</code> means eight places altogether, three of them after the decimal point, and the empty ones at the front are filled with zeros: <code>0003.142</code>, count along, these are eight characters with the point.</p>
<p>In the last line but one the same three numbers are written in different number systems. 10 is <code>1010</code> in binary, 255 is <code>ff</code> with sixteen digits, and 8 is <code>10</code> with eight digits.</p>
<h3>Two exits for text</h3>
<p><code>eprintln!</code> prints as well, but through a second door. In the output here it is under &ldquo;standard error&rdquo;. Why two doors. If somebody redirects the output of your program into a file, then the results go into the file, and the messages for people still appear on the screen. Whoever writes everything through the first door has the sentence &ldquo;please wait&rdquo; in the middle of their table later.</p>
<p><code>format!</code> prints nothing at all. It fills in the form and gives you the finished text, so that you can put it into a variable.</p>
{table(['Placeholder', 'Meaning', 'Example output'], [
    ['<code>{{}}</code>', 'Display, for people', 'Asha'],
    ['<code>{{name}}</code>', 'A variable by name', 'Asha'],
    ['<code>{{:?}}</code>', 'Debug, for programmers', '[3, 1, 4]'],
    ['<code>{{:#?}}</code>', 'Debug, pretty printed on many lines', ''],
    ['<code>{{:.2}}</code>', '2 decimal places', '3.14'],
    ['<code>{{:&gt;8}}</code> <code>{{:&lt;8}}</code> <code>{{:^8}}</code>', 'Right, left, centre in 8 columns', ''],
    ['<code>{{:08.3}}</code>', 'Width 8, zero padded, 3 decimals', '0003.142'],
    ['<code>{{:b}}</code> <code>{{:x}}</code> <code>{{:o}}</code>', 'Binary, hex, octal', '1010 ff 10'],
])}
<h3>Mistakes in the form are found early</h3>
<p>If you write three gaps and deliver only two values, the program is not built. In many languages you would only notice this when the line is run, perhaps in the message for an error that occurs once a year. This is the reason why <code>println!</code> is a macro with an exclamation mark: it reads the form while the program is being built and compares the gaps with the values.</p>
''', kw=['println!', 'format!', 'eprintln!', 'Debug', 'Display', 'formatting'])

K.lesson('comments', 'Comments and documentation', f'''
<h3>The note on the fuse box</h3>
<p>In a fuse box there is often a strip with handwritten notes: &ldquo;Kitchen&rdquo;, &ldquo;Hall and bathroom&rdquo;, and next to one fuse &ldquo;do not switch off, freezer&rdquo;. The first two you could find out by trying. The third is worth gold, since it says why.</p>
<p>Comments in code are such notes. The compiler skips them. The best ones do not say what the line does, because you can see that. They say why it is there.</p>
{table(['Comment', 'Used for'], [
    ['<code>// note</code>', 'A normal comment for readers of the code'],
    ['<code>/* ... */</code>', 'A block comment, rarely used'],
    ['<code>/// Adds one.</code>', 'Documentation of the next function, struct or module'],
    ['<code>//! A crate for ...</code>', 'Documentation of the whole file or crate'],
])}
<h3>Three slashes instead of two</h3>
<p>With three slashes the note becomes part of the public description. <code>cargo doc</code> collects all of them and builds a website from them. The pages on docs.rs, where you will look up every package, were made in exactly this way.</p>
<p>There is a clever addition. If you write an example into such a comment, then <code>cargo test</code> runs it. An instruction that no longer works is noticed right away. How many instructions have you followed in your life that were out of date. Here that cannot easily happen.</p>
{run('recur')}
<h3>A function that calls itself</h3>
<p>Imagine a row of people in front of a cinema. You want to know what place you have, and it is too crowded to look. So you ask the person in front of you: what number are you. They do not know either and ask the one in front of them. This goes on up to the very first person, who says: I am number 1. And now the answers come back. 2, 3, 4, and finally you know yours.</p>
<p><code>factorial</code> works like this. 5! means 5 times 4 times 3 times 2 times 1. The function says: this is 5 times whatever comes out for 4. For 4 it asks for 3. This goes on down to 0, where the answer is known, it is 1. Then it is multiplied on the way back.</p>
{mem('Each call of factorial gets its own stack frame with its own n. factorial(5) waits for factorial(4), and so on down to factorial(0). Then the answers multiply back up: 1, 1, 2, 6, 24, 120. Press Run line by line to watch the frames.')}
<h3>What happens in the memory</h3>
<p>Each call that is still waiting for an answer needs a tray of its own on the stack, with its own <code>n</code>. For <code>factorial(5)</code> six trays lie one on top of the other at the deepest point, for 5, 4, 3, 2, 1 and 0.</p>
<p>Suppose each tray takes 50 bytes. For a depth of 6 that is 300 bytes, nothing. The main thread usually has 8 megabytes for this on Linux, so there is room for about 160,000 trays. If a function calls itself a million times deep, the stack overflows and the program is ended. For such depths you take a loop. For trees and folders within folders, which are rarely more than 30 deep, a function that calls itself is often the clearest solution.</p>
<p>The first line, <code>if n == 0</code>, is the person at the front of the queue. If you forget them, the questions never stop.</p>
<h3>A second example: the ferry timetable in Kotor</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Jelena works for a small boat company in the bay of Kotor in Montenegro. She has a program that works out what a trip costs, and it consists of one single function with 140 lines. In it the distance is worked out, then the fuel, then the discount for groups, then the text for the invoice is put together.</p>
<p>In June the tax rate changes. Jelena finds the number in two places and changes it. In August a customer calls: the invoice is right, but the offer beforehand was different. There had been a third place.</p>
<p>In the autumn she takes the program apart. <code>distance_km(from, to)</code> gives back a decimal number. <code>fuel_litres(distance)</code> takes it and gives back another one. <code>price(litres, people)</code> applies the discount, and children&rsquo;s groups are dealt with in the first two lines with an early <code>return</code>. <code>with_tax(price)</code> is one line long, and the tax rate is in it exactly once. The text at the end is only made from the finished numbers, with <code>{{:.2}}</code> for the two places after the decimal point.</p>
<p>Now she can check each part on its own. If she puts 12 kilometres into <code>fuel_litres</code>, she knows what has to come out. It takes ten minutes to find out that the mistake with the discount is in <code>price</code>, because the parts before it are right.</p>
<p>The total number of lines went up from 140 to 160. Nobody has to read 160 lines, though. You read the names of five functions and then look into one with 20.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A function is a named recipe. You give it inputs and it gives back an answer.</p>',
    '<p>Functions have typed parameters and a return type. The last expression of the body is the result. A semicolon turns an expression into a statement whose value is unit.</p>',
    '<p>Rust is expression oriented: if, match, loop and blocks are all expressions. Diverging expressions like return, break, panic!() and loop without break have type ! and can stand in for any type.</p>',
    '<p>The calling convention, inlining and tail position matter for performance. Rust does not guarantee tail call elimination, so deep recursion can overflow the stack. The become keyword for guaranteed tail calls is still an unstable feature.</p>')}
<h3>A wrong belief: more functions make a program slower</h3>
<p>Each call costs something, one thinks. Something has to be put on the stack and fetched again. That is true, it is a few billionths of a second. But in the version built with <code>--release</code> the compiler simply copies short functions into the place where they are called. This is called inlining. Of the five functions of Jelena there may not be a single call left in the finished program.</p>
<p>So cut your code up in the way that lets people read it best. The rest is the business of the compiler.</p>
''', kw=['comments', 'doc comments', 'cargo doc', 'recursion', 'stack frame'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take a recipe that you know by heart and write it as a row of functions with inputs and outputs. <code>chop(onions) -&gt; onion_pieces</code>, <code>fry(onion_pieces, oil) -&gt; base</code>. You will notice that you suddenly have to say precisely what each step needs. This is the whole art of it.</p>
{recap([
    '<b>fn</b> name(param: Type) -&gt; Return {{ body }}. Every parameter has a type.',
    '<b>Expressions</b> give values, <b>statements</b> do not. A semicolon turns an expression into a statement.',
    '<b>The last expression</b> of a block is its value, so functions usually end without a semicolon. Use return for early exits.',
    '<b>Formatting</b>: {{}}, {{name}}, {{:?}}, {{:.2}}, {{:&gt;8}}. format! makes a String.',
    '<b>Comments</b>: // for readers, /// for documentation that cargo doc publishes and tests.'],
    'Foundations 3.2: if, match, loop, while and for.')}
{files('Two tasks: a ticket price with early return and a min and max returned as a tuple.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which keyword starts a function?', ['func', 'function', 'fn', 'def'], 2, 'Two letters.', 'fn name() { }')
K.quiz('e', 'Must every parameter have a type?', ['No, it is inferred', 'Yes', 'Only in main', 'Only for numbers'], 1, 'Signatures are written out.', 'Inference stays inside function bodies.')
K.quiz('e', 'What does <code>{:?}</code> print?', ['Nothing', 'The Debug view of a value', 'A question mark', 'An error'], 1, 'For programmers.', '[3, 1, 4] for a Vec.')
K.quiz('m', 'Why does a function body often end without a semicolon?', ['Style only', 'The last expression is the return value, a semicolon would throw it away', 'Semicolons are optional in Rust', 'It is faster'], 1, 'Expression versus statement.', 'Otherwise you get E0308.')
K.quiz('m', 'What is the value of this block?', ['3', '4', '()', 'It does not compile'], 1, 'Last expression.', 'x + 1 with x = 3.', code='{\n    let x = 3;\n    x + 1\n}')
K.quiz('m', 'What does a block that ends with <code>a * 3;</code> give back?', ['a * 3', '()', '0', 'null'], 1, 'The unit type.', 'A statement has no value.')
K.quiz('m', 'How do you return two values?', ['return a, b', 'Return a tuple like (lo, hi)', 'Use two return lines', 'It is impossible'], 1, 'Group them.', 'Unpack with <code>let (lo, hi) = f();</code>')
K.quiz('h', 'Which comment becomes documentation on docs.rs and runs its examples as tests?', ['// comment', '/// comment', '# comment', '-- comment'], 1, 'Three slashes.', 'cargo test runs doc examples.')
K.quiz('h', 'What does <code>println!("{:>5}|", "ab")</code> print?', ['ab   |', '   ab|', ' ab  |', 'ab|'], 1, 'Right align in 5.', 'Three spaces then ab.')
K.quiz('h', 'Is <code>if</code> an expression in Rust?', ['No, a statement', 'Yes, it gives a value, so both branches must have the same type', 'Only with else if', 'Only inside match'], 1, 'let grade = if ...', 'Mismatched branch types give E0308.')
K.quiz('x', 'What type does <code>std::process::exit(1)</code> return?', ['()', 'i32', '! (never)', 'Result'], 2, 'It never comes back.', 'The never type coerces to any type, stable since 1.100.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'rectangle_area(4, 7) returns width times height. What is it?', '28', 'Multiply.', ['width 4.', 'height 7.', eq('4 &times; 7 = 28')], check=28)
K.calc('e', 'With a block <code>let y = { let x = 3; x + 1 };</code> what is y?', '4', 'Last expression of the block.', ['x is 3 inside.', 'x + 1 has no semicolon.', eq('y = 4')], check=4)
K.calc('m', 'ticket_price returns 0 below age 5, 50 from age 60 and 100 otherwise. What do ages 3, 30 and 65 pay together?', '150', 'Add each price.', ['age 3: 0.', 'age 30: 100, age 65: 50.', eq('0 + 100 + 50 = 150')], check=150)
K.calc('m', 'What is factorial(6)?', '720', '6 times 5!.', ['5! = 120.', '6 times 120.', eq('720')], check=720)
K.calc('h', 'BMI is weight divided by height squared. For 68 kg and 1.72 m, give 1 decimal.', '23.0', 'Square the height first.', ['1.72 &times; 1.72 = 2.9584.', '68 / 2.9584 = 22.99.', eq('about 23.0')], check=23.0, tol=0.05)
K.calc('h', 'min_max([31, 27, 35, 29, 33]) gives (27, 35). What is the range high minus low?', '8', 'Subtract.', ['low 27.', 'high 35.', eq('35 - 27 = 8')], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fare', 'e', 'Bus fare with early return',
         '<p>Write <code>fare(km: u32) -&gt; u32</code>. Up to 2 km costs 10. Above that, each extra km costs 5 more. Use <code>return</code> for the short trip and let the last expression handle the rest.</p>',
         '''
fn fare(km: u32) -> u32 {
    todo!()
}
''', [('fare(1)', '10u32'), ('fare(2)', '10u32'), ('fare(5)', '25u32'), ('fare(0)', '10u32')],
         '''
fn fare(km: u32) -> u32 {
    if km <= 2 {
        return 10;
    }
    10 + (km - 2) * 5
}
''', 'For 5 km: 10 + 3 &times; 5.', '<p>The early return keeps the main formula simple and safe: km - 2 is never below zero.</p>')
K.assign('stats', 'm', 'Return a tuple',
         '<p>Write <code>sum_and_avg(values: &amp;[i32]) -&gt; (i32, f64)</code> that returns the sum and the average. Assume the slice is not empty.</p>',
         '''
fn sum_and_avg(values: &[i32]) -> (i32, f64) {
    todo!()
}
''', [('sum_and_avg(&[2, 4, 6])', '(12, 4.0)'), ('sum_and_avg(&[5])', '(5, 5.0)'), ('sum_and_avg(&[1, 2])', '(3, 1.5)')],
         '''
fn sum_and_avg(values: &[i32]) -> (i32, f64) {
    let mut sum = 0;
    for v in values {
        sum += v;
    }
    (sum, sum as f64 / values.len() as f64)
}
''', 'Convert both sum and len to f64 before dividing.', '<p>Returning a tuple is the light way to give back two related values. For more, use a struct.</p>')

K.must('Function shape', 'fn name(param: Type) -> Return { body }. Parameters always need types. Names are snake_case.')
K.must('Expressions', 'Blocks, if and function calls are expressions with values. let is a statement.')
K.must('Semicolon rule', 'The last expression without a semicolon is the value. Adding a semicolon gives unit () and often E0308.')
K.must('return', 'Use return for early exits. Return several values as a tuple.')
K.must('Formatting', '{} Display, {:?} Debug, {:.2} decimals, {:>8} alignment, format! builds a String, /// writes docs.')

T = K.topic(
    slug='rs-funcs', topic='rs-funcs', step=(3, 'Functions and flow', 'rs-f3', 'Functions, expressions, decisions and loops.', 'Beginner'),
    title='Functions, statements and expressions', short='Functions', badge='3.1', minutes=45,
    lead='Write functions with typed parameters and return values, learn the expression rule that makes the last line the result, format output and document your code.',
    desc='Rust functions, fn, parameters, return type, statements and expressions, semicolon, block value, unit type, E0308, early return, tuple return, println format, Debug, Display, doc comments, recursion, never type',
    summary='Functions, the expression rule, return, formatting and comments.',
    keywords=['fn', 'expression', 'statement', 'return', 'println', 'format'],
    recap='<p>Rust functions return their last expression. A semicolon turns a value into a statement, which is the most common beginner error and the compiler explains it.</p>',
    added='2026-12-03')
