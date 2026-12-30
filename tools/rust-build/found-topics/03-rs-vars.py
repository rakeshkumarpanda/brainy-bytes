# Foundations 2.1: variables, mutability, constants and shadowing. Follows The Rust Programming Language chapter 3.1
# (immutable by default, mut, const with a type and UPPER_SNAKE_CASE, shadowing with the x = 5, x + 1, inner x * 2
# example that prints 12 then 6), the Rust Reference on let statements, constants and statics, and real rustc 1.100.1
# errors (E0384 cannot assign twice to immutable variable, unused variable warnings).
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-vars')
K = RKit()

K.code('immut', r'''
fn main() {
    let x = 5;
    println!("The value of x is: {x}");
    x = 6;
    println!("The value of x is: {x}");
}
''', fail=True)

K.code('mutable', r'''
fn main() {
    let mut x = 5;
    println!("The value of x is: {x}");
    x = 6;
    println!("The value of x is: {x}");
    x += 10;          // the same as x = x + 10
    println!("after += 10, x is: {x}");
}
''')

K.code('shadow', r'''
fn main() {
    let x = 5;
    let x = x + 1;            // a new x that hides the old one
    {
        let x = x * 2;        // another x, only inside this block
        println!("The value of x in the inner scope is: {x}");
    }
    println!("The value of x is: {x}");
}
''')

K.code('retype', r'''
fn main() {
    let spaces = "   ";          // a piece of text
    let spaces = spaces.len();   // now a number: shadowing may change the type
    println!("there are {spaces} spaces");

    let mut total = 0;
    for price in [120, 45, 80] {
        total += price;
    }
    let total = total;           // freeze it: from here on total cannot change
    println!("bill total = {total}");
}
''')

K.code('consts', r'''
const SECONDS_IN_HOUR: u32 = 60 * 60;
const SPEED_LIMIT_KMH: u32 = 50;
static APP_NAME: &str = "Brainy Bytes";

fn main() {
    let hours = 3;
    println!("{APP_NAME}: {hours} hours is {} seconds", hours * SECONDS_IN_HOUR);
    let speed = 62;
    if speed > SPEED_LIMIT_KMH {
        println!("{speed} km/h is {} over the limit", speed - SPEED_LIMIT_KMH);
    }
}
''')

K.code('unused', r'''
fn main() {
    let total = 10;
    let _ignored = 99;     // a leading underscore says "unused on purpose"
    let (a, b) = (3, 4);   // let can unpack a tuple into two names
    println!("total = {total}, a + b = {}", a + b);
}
''')

K.lesson('let', 'let makes a variable', f'''
<h3>The label on the jam jar</h3>
<p>In autumn somebody makes jam and writes labels: &ldquo;Plum, 2026&rdquo;. The label goes on the jar, the jar goes on the shelf, and for the next two years everyone who opens the cupboard can rely on it. Nobody opens the jar in spring, fills in mustard and leaves the label on. If you want mustard, you take another jar.</p>
<p>A variable in a program is a name for a value. The name is the label, the value is what is in the jar. In most languages you may swap the contents whenever you like. In Rust the jar is closed after it has been filled, unless you have expressly asked for one with a lid.</p>
{wwh('A name bound to a value with <code>let</code>. It is <b>immutable</b> (cannot change) unless you write <code>let mut</code>.',
     'Most values never need to change. Making that the default prevents accidental changes, which matter a lot in big programs and with threads.',
     'The compiler tracks every assignment. Assigning twice to an immutable variable is error E0384.')}
<h3>Why closed is the normal case</h3>
<p>At first this seems to make things harder. Think about what the label gives you, though. If you read <code>let price = 120</code> in line 5 of a program and need the price in line 300, then you know that it is 120. You do not have to look at the 295 lines in between.</p>
<p>Without this rule you would have to. Somewhere in between there could be a line that sets the price to zero for a test, and somebody forgot to take it out. In large programs people spend far more time reading than writing, and each thing you can rely on makes reading faster.</p>
<p>Later there is a second reason. When several parts of a program work at the same time, a value that never changes is harmless, since everyone may look at it at once. You will see this in the section on threads.</p>
{run('immut')}
{compiler('Read the error from the top: what went wrong (cannot assign twice to immutable variable), where (line 4), why (first assignment on line 2), and the help line that tells you to write <code>let mut x</code>.')}
<h3>The message in your own words</h3>
<p>Read it as a conversation. In line 2 you said that x is 5. In line 4 you want to make a 6 of it. That does not fit together. Did you perhaps mean <code>let mut x</code> in line 2.</p>
<p>The compiler shows both places, not only the one where the trouble appeared. This is worth a lot, because the mistake is not always in line 4. Maybe the 6 is wrong. Maybe the <code>mut</code> is missing. Maybe you wanted a new name. The compiler cannot know which of the three it is, and so it tells you what it has seen and makes a suggestion.</p>
<p>And no program was made. In another language you would have got a program in which x is 6 now, and somebody would have noticed three weeks later.</p>
<h3>Relating the jar to the memory</h3>
<p>When the function runs, there is a workspace for it, called the stack. You can picture it as a pile of trays in a canteen. For <code>x</code> one tray is put down, with 4 bytes of space on it, and the 5 is written there. The name <code>x</code> exists only in your text. In the finished program there is no name any more, only the place.</p>
<p>That the value cannot be changed is not a lock in the memory either. It is a rule that the compiler enforces while building. When the program is running there is nothing left to be checked, and so the safety costs nothing.</p>
''', kw=['let', 'immutable', 'E0384', 'variable'])

K.lesson('mut', 'mut lets a value change', f'''
<h3>The blackboard next to the jar</h3>
<p>Some things are there to change. The score at a table tennis match, the number of people in a lift, the money left in the travel fund. For these nobody uses a jar with a label. You take a blackboard.</p>
<p>In Rust the blackboard is called <code>mut</code>, short for mutable, changeable. You write it once, when you create the variable. From then on everyone who reads the code knows: careful, this one can change, look closely.</p>
{run('mutable')}
<h3>Following the three lines</h3>
<p>First 5. Then <code>x = 6</code> wipes the board and writes 6. Then <code>x += 10</code>, and this means: take what is there, add 10, write it back. So 16, and this is what the output says.</p>
<p>What does not change is the kind of thing. If there is a whole number on the board, there can only ever be whole numbers on it. <code>x = "six"</code> would be refused, even with <code>mut</code>. The size of the tray was fixed at the beginning, and a text does not fit on it.</p>
{table(['You write', 'It means', 'Allowed when'], [
    ['<code>x = 6</code>', 'replace the value', 'x is mut'],
    ['<code>x += 10</code>', 'x = x + 10', 'x is mut'],
    ['<code>x -= 1</code>', 'x = x - 1 (Rust has no x--)', 'x is mut'],
    ['<code>x *= 2</code>, <code>x /= 2</code>, <code>x %= 3</code>', 'multiply, divide, remainder', 'x is mut'],
])}
<h3>Why there is no ++</h3>
<p>In many languages you can write <code>x++</code>. It looks practical, but it has an unpleasant twin, <code>++x</code>, and the two differ in whether the old or the new value is passed on. Generations of learners have had to answer exam questions about it. Rust left both out. <code>x += 1</code> is two characters longer, and there is nothing to be confused about.</p>
{note('If you add mut but never change the value, the compiler warns: variable does not need to be mutable. Listen to it, and keep mut only where needed.', 'tip')}
<h3>How many blackboards a program needs</h3>
<p>If you look through finished Rust programs, you will notice how rarely <code>mut</code> turns up. Suppose a function has ten variables. In most cases one or two of them really change, typically a counter and a list that is being filled. The other eight are results: calculated once and then only read.</p>
<p>A good habit follows from this. Always begin without <code>mut</code>. When the compiler complains, ask yourself for a moment whether the change is what you want. If yes, add the word. In this way every <code>mut</code> in your code is one you decided on.</p>
''', kw=['mut', 'mutable', 'compound assignment', '+='])

K.lesson('shadow', 'Shadowing: reuse a name for a new value', f'''
<h3>Two Marias in one class</h3>
<p>In a school class there is a Maria. In the middle of the year a second Maria arrives and sits down right at the front. From now on, when the teacher calls &ldquo;Maria&rdquo;, the new one answers. The first one is still there. She only does not get called any more.</p>
<p>At the end of the lesson the new one goes to another room for a course. Now the teacher calls &ldquo;Maria&rdquo; again, and the first one answers, unchanged, with the same bag and the same pencil case.</p>
<p>This is called shadowing. With <code>let</code> you create a new variable that has the same name as an old one. The old one is not changed and not deleted. It is only standing in the shadow.</p>
{run('shadow')}
{viz('rsshadow')}
<h3>Counting along with the animation</h3>
<p>Go through it step by step. In step 1 a box with 5 appears. In step 2 a second box with 6 comes, because 5 plus 1 is 6, and the first one turns pale. In step 3 the curly bracket opens a room of its own. In step 4 a third box appears in this room, with 12, since 6 times 2 is 12.</p>
<p>The first <code>print</code> shows 12. Then the room closes, and the box with 12 is gone. The second <code>print</code> shows 6 and not 12. That is the point where most people hesitate for the first time. If line 5 had been <code>x = x * 2</code> with a changeable x, 12 would stand there twice.</p>
<p>You can type your own lines in the field. Try out the tip with <code>let count = 1</code> and <code>count = 2</code> to see the mistake from the first lesson again, and then the same with <code>let mut</code>.</p>
{versus('Shadowing compared with mut', ['', 'let x = x + 1 (shadowing)', 'x = x + 1 (mut)'], [
    ['Makes a new variable', 'Yes', 'No, same box'],
    ['Can change the type', 'Yes, text to number is fine', 'No, the type is fixed'],
    ['Needs mut', 'No', 'Yes'],
    ['Old value', 'Still exists, hidden', 'Gone, overwritten'],
], 'Use shadowing to transform a value step by step (often with a new type). Use mut for values that keep changing, like counters.')}
<h3>When shadowing is useful</h3>
<p>The most common case is a value that takes on several forms on its way. Somebody types something in, and it arrives as text with a line break at the end. You cut that off. You turn it into a number. In other languages this gives you names such as <code>age_text</code>, <code>age_trimmed</code>, <code>age_number</code>, and later somebody uses the wrong one of the three. In Rust it is called <code>age</code> each time, and the earlier forms can no longer be reached by accident.</p>
{run('retype')}
<h3>The two tricks in this program</h3>
<p>In the upper part <code>spaces</code> is first a text with three spaces and after that the number 3. With <code>mut</code> this would not work, because the kind of value changes from text to number. With shadowing it does, since it is a new variable.</p>
<p>In the lower part <code>total</code> is a blackboard first. Three prices are added to it: 120 plus 45 is 165, plus 80 makes 245. Then comes the strange line <code>let total = total;</code>. It takes the finished sum and puts it into a closed jar with the same name. From here on nobody can add anything by mistake. This is a nice way of saying: the adding up is over.</p>
{mem('Each shadowed x is a separate slot on the stack. The block x disappears at the closing brace, so the outer x was never touched. That is why it still prints 6.')}
''', kw=['shadowing', 'scope', 'block', 'type change'])

K.lesson('const', 'Constants and statics', f'''
<h3>The sign at the entrance to the village</h3>
<p>At the entrance to the village there is a sign with 50 on it. This number does not depend on who is driving past. It was not worked out this morning. It is fixed, everyone may read it, and it has a clear meaning.</p>
<p>For such numbers there is <code>const</code> in Rust. A constant is fixed when the program is built, not when it runs. It is written in capital letters so that you can recognise it from afar, and you have to write down its type.</p>
{run('consts')}
<h3>Checking the output</h3>
<p>One hour has 60 times 60 seconds, that is 3,600. Three hours make 10,800, and this is what the first line says. The multiplication <code>60 * 60</code> was already done by the compiler. In the finished program only 3,600 is left. So write it the way people understand it best, as it costs nothing.</p>
<p>In the second line somebody is driving 62 where 50 is allowed, so 12 too fast.</p>
<h3>Why a name is better than a number</h3>
<p>You could just as well write 50 everywhere in the program. Two things speak against it. If the limit changes to 40, you have to look for all the places, and among the forty places with a 50 in them there are three that mean something else entirely. And whoever reads <code>if speed &gt; 50</code> has to guess what 50 means. With <code>if speed &gt; SPEED_LIMIT_KMH</code> nobody has to guess.</p>
<p>People call such naked numbers in code magic numbers, and it is not meant as praise.</p>
{table(['Kind', 'Example', 'Rules'], [
    ['<code>let</code>', '<code>let x = 5;</code>', 'Inside functions, type can be inferred, can be shadowed'],
    ['<code>let mut</code>', '<code>let mut n = 0;</code>', 'Inside functions, value can change'],
    ['<code>const</code>', '<code>const MAX: u32 = 100;</code>', 'Type required, UPPER_SNAKE_CASE, value known at compile time, never mut'],
    ['<code>static</code>', '<code>static NAME: &amp;str = "app";</code>', 'One fixed address for the whole program, type required, <code>static mut</code> needs unsafe'],
])}
<h3>const or static</h3>
<p>Both exist from the beginning to the end of the program. The difference is a little like the one between a recipe and a clock on the wall.</p>
<p>A <code>const</code> is copied into every place where it is used, like a recipe that everyone has at home. It has no place of its own. A <code>static</code> exists exactly once, at one fixed place, like the station clock that everyone looks at. For numbers and short texts take <code>const</code>. You need <code>static</code> rarely, for example for a large table that you do not want to have copied many times.</p>
{note('Naming: variables and functions use snake_case (total_price). Constants and statics use UPPER_SNAKE_CASE. Types use CamelCase. The compiler warns if you break these rules.', 'exam')}
''', kw=['const', 'static', 'naming', 'snake_case', 'compile time'])

K.lesson('more', 'Unpacking, unused names and inference', f'''
<h3>Unpacking the shopping</h3>
<p>You come home with a bag. You do not say &ldquo;the first thing in the bag&rdquo; and &ldquo;the second thing in the bag&rdquo; all evening. You unpack it once and put milk and bread next to each other.</p>
<p><code>let</code> can do this too. If a value consists of several parts, you can give each part its own name in one go.</p>
{run('unused')}
<h3>What happens in these few lines</h3>
<p><code>let (a, b) = (3, 4);</code> has a pattern on the left and a pair on the right. The first goes to the first, the second to the second. So a is 3 and b is 4, together 7.</p>
<p><code>_ignored</code> begins with an underscore. This is a message to the compiler: I know that I do not use this. Without it a warning would come. The warnings are worth taking seriously, because an unused variable is often a typing mistake. You wanted to use <code>total_new</code> and wrote <code>total</code> once more.</p>
<h3>How Rust knows the type without being told</h3>
<p>In all these programs there was almost never a type next to a variable, and still Rust knows each one. This is called inference, drawing conclusions. The compiler behaves like somebody doing a crossword: it uses every clue in the area.</p>
{steps('How the compiler infers a type', [
    '<code>let n = 5;</code> has no other clue, so a whole number defaults to <code>i32</code>.',
    '<code>let f = 2.5;</code> defaults to <code>f64</code>.',
    '<code>let v = Vec::new(); v.push(3u8);</code> the push tells it v is <code>Vec&lt;u8&gt;</code>.',
    '<code>let g = "42".parse();</code> is an error (E0284, type annotations needed) until you write <code>let g: u32 = ...</code> or <code>"42".parse::&lt;u32&gt;()</code>.',
])}
<p>In the third line you see how far this goes. At <code>Vec::new()</code> nobody knows yet what the list is supposed to contain. Only the later <code>push(3u8)</code> tells it, and the compiler goes back and fills it in. In the fourth line there are no clues at all, since text can be turned into many kinds of numbers. There it asks you. This is good behaviour: it draws conclusions when only one answer is possible, and it asks when there are several.</p>
<h3>Writing the label before the jar is filled</h3>
<p>You may also write a label first and fill the jar later. The line <code>let price;</code> creates the name without a value, and further down there is <code>price = 120;</code>. This is allowed even without <code>mut</code>, because the jar is only filled once.</p>
<p>The compiler watches very carefully here. Say the price depends on a condition: for children 60, for adults 120. If you fill the jar in both branches, everything is fine. If you forget one, the message is &ldquo;used binding isn&rsquo;t initialized&rdquo;, in plain words: there is a way through your program on which somebody would open an empty jar. In C the same program would be built, and on that one way there would be whatever was lying in the memory by chance. Such mistakes are hard to find because the program works on most days.</p>
<p>You will not need this form often. Mostly it is nicer to let the condition itself give back the value, and you will see how in the chapter on functions.</p>
<h3>Swapping two values</h3>
<p>A small everyday task: two people have sat down on the wrong chairs and are to swap. In many languages you need a third chair for this. The first person gets up and sits down there, the second moves over, and then the first one takes the free place. In Rust you write <code>(a, b) = (b, a);</code> and both move at the same moment. Both names have to be made with <code>mut</code>, of course, since both get new contents.</p>
<p>It is the same unpacking as with <code>let (a, b)</code>, only without the <code>let</code>, because the names already exist. This is worth remembering as a rule: with <code>let</code> something new is created, without <code>let</code> something that exists is changed.</p>
<h3>A second example: the ferry in Zanzibar</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Salma sells tickets for a small ferry in Zanzibar and keeps the record of each crossing on a sheet of paper. At the top of the sheet are things that never change: 80 seats, ticket 12,000 shillings. They are printed on it. Below that are the date and the name of the captain. They are written once in ink in the morning and are valid for this one trip.</p>
<p>And then there is a corner with pencil marks: how many passengers are already on board. This number changes with everyone who walks up the gangway.</p>
<p>One day a helper corrected the number of seats in pencil from 80 to 90, because ten children were travelling on laps. On the way back nobody noticed, and 88 tickets were sold. Since then there has been only one place on the sheet where a pencil may be used, and everything else is printed or in ink.</p>
<p>If you put this into Rust, then it becomes <code>const SEATS: u32 = 80;</code> for the printed part, <code>let captain = "Juma";</code> for the ink, and <code>let mut on_board = 0;</code> for the pencil. In the evening Salma draws a line under the pencil marks and writes the final number next to it in ink. That is <code>let on_board = on_board;</code>, the freezing from the second lesson.</p>
<p>Three kinds of writing on one sheet, and each says how much you may trust the number.</p>
<p>Let us also put a size to it. If the program has 40 values in total and all of them could change, you would have to keep 40 things in mind when looking for a mistake. If only 3 are written in pencil, you begin with those 3.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A variable is a labelled box. In Rust the box is sealed unless you say mut.</p>',
    '<p>let binds a pattern to a value. Bindings are immutable by default, mut allows reassignment, and shadowing introduces a new binding with the same name, possibly of a new type.</p>',
    '<p>Immutability is about the binding. Interior mutability types (Cell, RefCell, Mutex) can still change through a shared reference, which you meet in Memory and concurrency. Constants are inlined at each use, statics have one address and must be Sync.</p>',
    '<p>The type checker uses Hindley Milner style inference within a function body. Function signatures are never inferred, which keeps inference local, error messages clear and APIs stable.</p>')}
<h3>A wrong belief: mut makes things slower</h3>
<p>Some people avoid <code>mut</code> because they believe that changeable variables cost time. They do not. When the program runs there is no difference at all between a closed jar and a blackboard, both are places in memory. The word is only for the compiler and for people.</p>
<p>The opposite mistake exists as well: twisting code into knots in order to avoid a single <code>mut</code>. If you are adding up a sum in a loop, then <code>let mut sum = 0</code> is right and clear. The rule is not &ldquo;never change anything&rdquo;. The rule is &ldquo;say it when you do&rdquo;.</p>
''', kw=['tuple unpacking', 'underscore', 'unused variable', 'type inference', 'i32 default'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take a look around your kitchen or your desk and find three things with a fixed inscription and three where the content changes all the time. With each one ask yourself what would go wrong if it were the other way round. This is the same question you answer with <code>let</code> and <code>let mut</code>.</p>
{recap([
    '<b>let</b> makes an immutable variable. Assigning again is error E0384.',
    '<b>let mut</b> allows changes, including <code>+=</code>. Rust has no ++.',
    '<b>Shadowing</b> (<code>let x = x + 1</code>) makes a new variable, can change the type, and ends at the block end.',
    '<b>const</b> needs a type and an UPPER_SNAKE_CASE name. <b>static</b> has one fixed address.',
    '<b>Inference</b>: whole numbers default to i32, decimals to f64. Add a type when the compiler asks.'],
    'Foundations 2.2: the data types of Rust.')}
{files('Two tasks: a running total with mut and a step by step transform with shadowing.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'By default, a Rust variable made with let is', ['Mutable', 'Immutable', 'Global', 'Null'], 1, 'Sealed box.', 'Add mut to allow changes.')
K.quiz('e', 'Which line makes a changeable counter?', ['let count = 0;', 'let mut count = 0;', 'const count = 0;', 'mut count = 0;'], 1, 'Two words.', 'let mut.')
K.quiz('e', 'Which is the Rust way to add one?', ['x++', 'x += 1', 'x =+ 1', 'inc x'], 1, 'No ++.', 'x must be mut.')
K.quiz('e', 'How should a constant be named?', ['camelCase', 'snake_case', 'UPPER_SNAKE_CASE', 'Any way'], 2, 'Shouting letters.', 'The compiler warns otherwise.')
K.quiz('m', 'What does this print?', ['12 then 12', '12 then 6', '6 then 6', 'It does not compile'], 1, 'The inner x ends at the brace.', 'Shadowing inside a block does not touch the outer x.', code='let x = 5;\nlet x = x + 1;\n{\n    let x = x * 2;\n    println!("{x}");\n}\nprintln!("{x}");')
K.quiz('m', 'Which error code means cannot assign twice to an immutable variable?', ['E0382', 'E0384', 'E0499', 'E0308'], 1, 'Assign twice.', 'E0382 is use after move, E0499 two mutable borrows, E0308 mismatched types.')
K.quiz('m', 'Which can change the type of a name?', ['mut', 'Shadowing with a new let', 'const', 'static'], 1, 'A brand new variable.', '<code>let spaces = spaces.len();</code> is fine.')
K.quiz('m', 'Without any other clue, <code>let n = 5;</code> has type', ['u8', 'i32', 'i64', 'usize'], 1, 'Default integer.', 'Decimals default to f64.')
K.quiz('h', 'Why does this fail?', ['Strings cannot be counted', 'mut cannot change the type: len() is a usize, not a &str', 'Missing semicolon', 'spaces is a keyword'], 1, 'mut keeps the type.', 'Use shadowing: <code>let spaces = spaces.len();</code>', code='let mut spaces = "   ";\nspaces = spaces.len();')
K.quiz('h', 'What is true of const but not of let?', ['It can be mut', 'It must have a written type and a value known at compile time', 'It can be shadowed inside functions only', 'It is stored on the heap'], 1, 'Compile time.', 'The value is inlined where used.')
K.quiz('x', 'Is a static mut variable safe to change from anywhere?', ['Yes, like a global in C', 'No, reading or writing it needs unsafe because the compiler cannot prove no data race', 'Only in release builds', 'Only with const'], 1, 'Threads.', 'Prefer atomics or a Mutex for shared state.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '<code>let mut x = 5; x += 10; x -= 3;</code> What is x?', '12', 'Do each step.', ['5 + 10 = 15.', '15 minus 3.', eq('x = 12')], check=12)
K.calc('e', '<code>let x = 4; let x = x * 3; let x = x - 2;</code> What is x at the end?', '10', 'Each let uses the previous x.', ['x = 4.', 'x = 4 times 3 = 12.', eq('x = 12 - 2 = 10')], check=10)
K.calc('m', '<code>let x = 2; { let x = x * 10; } let y = x + 1;</code> What is y?', '3', 'The block x does not leak out.', ['Outer x is 2.', 'The block x (20) ends at the brace.', eq('y = 2 + 1 = 3')], check=3)
K.calc('m', 'With <code>const SECONDS_IN_HOUR: u32 = 60 * 60;</code> how many seconds are in 5 hours?', '18000', 'Multiply.', ['60 times 60 = 3,600.', '5 times 3,600.', eq('18,000 seconds')], check=18000)
K.calc('h', '<code>let mut t = 0; for p in [120, 45, 80] { t += p; } let t = t * 2;</code> What is t?', '490', 'Sum then double.', ['120 + 45 + 80 = 245.', 'Shadow t with 245 times 2.', eq('t = 490')], check=490)
K.calc('h', 'A speed limit const is 50 and the speed is 62. How many km/h over the limit?', '12', 'Subtract.', ['62 minus 50.', 'Both u32, the result fits.', eq('12 km/h over')], check=12)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('total', 'e', 'Add up a shopping list',
         '<p>Write <code>total(prices: &amp;[u32]) -&gt; u32</code>. Use <code>let mut sum = 0;</code> and a for loop over <code>prices</code> to add every price.</p>',
         '''
fn total(prices: &[u32]) -> u32 {
    todo!()
}
''', [('total(&[120, 45, 80])', '245u32'), ('total(&[])', '0u32'), ('total(&[7])', '7u32')],
         '''
fn total(prices: &[u32]) -> u32 {
    let mut sum = 0;
    for p in prices {
        sum += p;
    }
    sum
}
''', 'for p in prices gives each price, sum += p adds it.', '<p>The last line has no semicolon, so its value is returned. You learn why in Foundations 3.1. prices.iter().sum() does the same in one line.</p>')
K.assign('celsius', 'm', 'Shadow a value step by step',
         '<p>Write <code>to_fahrenheit(text: &amp;str) -&gt; i32</code>. The text is a whole Celsius number with spaces, for example " 30 ". Use shadowing: <code>let c = text.trim();</code>, then <code>let c: i32 = c.parse().unwrap();</code>, then return c times 9 divided by 5 plus 32 (whole number maths).</p>',
         '''
fn to_fahrenheit(text: &str) -> i32 {
    todo!()
}
''', [('to_fahrenheit(" 30 ")', '86'), ('to_fahrenheit("0")', '32'), ('to_fahrenheit("-40")', '-40'), ('to_fahrenheit("100\\n")', '212')],
         '''
fn to_fahrenheit(text: &str) -> i32 {
    let c = text.trim();
    let c: i32 = c.parse().unwrap();
    c * 9 / 5 + 32
}
''', 'Two lets with the same name c, the second one is an i32.', '<p>Shadowing lets one name follow a value through its changes of type, without names like c_text and c_num.</p>')

K.must('Immutable by default', 'let x = 5 cannot be reassigned. Assigning again is error E0384.')
K.must('mut', 'let mut allows reassignment and += style operators. Rust has no ++ or --.')
K.must('Shadowing', 'A new let with the same name makes a new variable, may change the type, and ends at the closing brace of its block.')
K.must('const and static', 'const NAME: Type = value, known at compile time and inlined. static has one fixed address, static mut needs unsafe.')
K.must('Inference', 'Integers default to i32 and decimals to f64. Write a type when the compiler cannot infer one, for example after parse.')

T = K.topic(
    slug='rs-vars', topic='rs-vars', step=(2, 'Values and types', 'rs-f2', 'Variables, mutability, shadowing, and every basic data type.', 'Beginner'),
    title='Variables, mutability and shadowing', short='Variables', badge='2.1', minutes=40,
    lead='How let makes immutable variables, when to add mut, how shadowing reuses a name for a new value, and how const and static differ.',
    desc='Rust variables, let, mut, immutable by default, E0384, shadowing, scope, block, const, static, UPPER_SNAKE_CASE, snake_case, type inference, unused variable underscore',
    summary='let, mut, shadowing, const and static, with the real compiler errors.',
    keywords=['let', 'mut', 'shadowing', 'const', 'static'],
    recap='<p>Variables are immutable unless you add mut. Shadowing makes a new variable with the same name, and const holds values fixed at compile time.</p>',
    added='2026-12-03')
