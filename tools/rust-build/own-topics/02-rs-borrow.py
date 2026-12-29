# Ownership and data 1.2: references, borrowing and slices. Follows The Rust Programming Language chapters 4.2 and 4.3
# (references and borrowing, mutable references, the one mutable or many shared rule, data races, dangling references and
# E0106, the first_word slice example, string literals as slices, &str parameters, array slices), the Rust Reference on
# non lexical lifetimes, and std::str slicing panics. Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-borrow')
K = RKit()

K.code('len', r'''
fn main() {
    let s1 = String::from("hello");
    let len = calculate_length(&s1);   // lend s1, do not give it away
    println!("The length of '{s1}' is {len}.");
}

fn calculate_length(s: &String) -> usize {
    s.len()
}   // s goes out of scope, but it does not own the String, so nothing is freed
''')

K.code('change', r'''
fn main() {
    let mut s = String::from("hello");
    change(&mut s);                    // a mutable borrow
    println!("{s}");
}

fn change(some_string: &mut String) {
    some_string.push_str(", world");
}
''')

K.code('immut', r'''
fn main() {
    let s = String::from("hello");
    change(&s);
}

fn change(some_string: &String) {
    some_string.push_str(", world");
}
''', fail=True)

K.code('twomut', r'''
fn main() {
    let mut s = String::from("hello");
    let r1 = &mut s;
    let r2 = &mut s;
    println!("{r1}, {r2}");
}
''', fail=True)

K.code('nll', r'''
fn main() {
    let mut s = String::from("hello");

    let r1 = &s;
    let r2 = &s;
    println!("{r1} and {r2}");
    // r1 and r2 are not used after this point, so their borrows end here

    let r3 = &mut s;                   // fine: no shared borrow is alive
    r3.push('!');
    println!("{r3}");
}
''')

K.code('dangle', r'''
fn dangle() -> &String {
    let s = String::from("hello");
    &s
}

fn main() {
    let r = dangle();
}
''', fail=True)

K.code('first', r'''
fn first_word(s: &str) -> &str {
    for (i, &byte) in s.as_bytes().iter().enumerate() {
        if byte == b' ' {
            return &s[0..i];
        }
    }
    &s[..]
}

fn main() {
    let my_string = String::from("hello world");
    let word = first_word(&my_string);      // a &String turns into &str by itself
    println!("first word: {word}");

    let literal = "good morning";           // a literal is already a &str
    println!("first word: {}", first_word(literal));

    let s = String::from("hello world");
    println!("{} | {} | {}", &s[0..5], &s[6..], &s[..]);
}
''')

K.code('clear', r'''
fn first_word(s: &str) -> &str {
    s.split(' ').next().unwrap_or("")
}

fn main() {
    let mut s = String::from("hello world");
    let word = first_word(&s);
    s.clear();                         // tries to change s while word borrows it
    println!("the first word is: {word}");
}
''', fail=True)

K.code('utf8', r'''
fn main() {
    let s = String::from("héllo");
    println!("{} letters, {} bytes", s.chars().count(), s.len());
    println!("{}", &s[0..1]);          // "h" is one byte, fine
    println!("{}", &s[0..2]);          // cuts é in half
}
''', panic=True)

K.code('arrays', r'''
fn sum(nums: &[i32]) -> i32 {
    let mut total = 0;
    for n in nums {
        total += n;
    }
    total
}

fn main() {
    let a = [1, 2, 3, 4, 5];
    let middle = &a[1..4];             // type &[i32]
    println!("{middle:?} sums to {}", sum(middle));

    let v = vec![10, 20, 30];
    println!("whole vec sums to {}", sum(&v));   // &Vec<i32> works as &[i32]
    println!("a &[i32] is {} bytes", std::mem::size_of::<&[i32]>());
}
''')

K.lesson('refs', 'References: borrowing instead of owning', f'''
<h3>Looking at the plans in the reading room</h3>
<p>An architect wants to have the statics of a building checked. The plans exist once, on large paper. The architect could give them away and get them back a week later. But it is simpler to say: come by, the plans are lying on the table, look at them as long as you like. When the visitor leaves, the plans are still there. Nobody had to carry anything, and nobody has to throw anything away.</p>
<p>In the last chapter each function that wanted to look at a text had to be given the text as a present. Now you learn the visit. In Rust it is called borrowing, and the invitation is called a reference. You write it with the sign <code>&amp;</code>.</p>
{run('len')}
{wwh('A reference <code>&amp;T</code> is a pointer to a value owned by someone else. Making one is called borrowing.',
     'So functions can use a value without taking ownership, and the caller keeps it.',
     'The compiler checks that every reference is used only while the owner is still alive and not in a conflicting way.')}
<h3>What the sign says</h3>
<p><code>&amp;s1</code> in the call means: here is the address of <code>s1</code>, look at it, but it stays mine. In the function it says <code>s: &amp;String</code>, &ldquo;I get an invitation to a text&rdquo;. At the end of the function the invitation is thrown away. The text itself is not touched, since the function never owned it.</p>
<p>And so the line after the call may use <code>s1</code> quite normally: &ldquo;The length of &rsquo;hello&rsquo; is 5.&rdquo;</p>
<p>Compare this with what you would have had to do without borrowing: give the text in, give it back together with the length as a pair, and unpack both. That works, but nobody would want to read it.</p>
{mem('Like a pointer in C, a reference is just an address, 8 bytes on a 64 bit computer. Unlike a C pointer, it is guaranteed never to be null and never to point at freed memory.')}
<h3>Small as a slip, whatever it points at</h3>
<p>A reference is an address, 8 bytes. It does not matter whether it points at five letters or at a video of 2 gigabytes. This is why functions in Rust nearly always take references. Passing on is always the same tiny piece of work.</p>
<p>There is one more difference from an address in C. In C such an address can lead to nowhere, or to a room that was cleared out long ago. In Rust the compiler guarantees two things: there is something there, and it is still there for as long as you are looking.</p>
''', kw=['reference', 'borrowing', '&', 'pointer', 'calculate_length'])

K.lesson('mutref', 'Mutable references', f'''
<h3>The guest with the pencil</h3>
<p>The visitor in the reading room notices a mistake in the plans. May they take a pencil and correct it. Certainly not without being asked. Being allowed to look and being allowed to change are two different invitations.</p>
{run('immut')}
{compiler('error E0596: cannot borrow *some_string as mutable, as it is behind a &amp; reference. The help line suggests changing the parameter to <code>&amp;mut String</code>.')}
<h3>The refusal, read slowly</h3>
<p>The function was given a normal invitation, and it tries to add something to the text. The message says: &ldquo;is a & reference, so it cannot be borrowed as mutable&rdquo;. In other words: you came in with a reading ticket.</p>
<p>The compiler also shows where one would have to change it: not where you wrote, but in the first line of the function, on the sign at the hatch. That is right, because it is about what was agreed.</p>
{run('change')}
<h3>Three places where it has to be written</h3>
<p>In the version that works the word <code>mut</code> turns up three times. <code>let mut s</code>, the owner allows the thing to be changed at all. <code>change(&amp;mut s)</code>, the owner hands out a ticket with a pencil. <code>some_string: &amp;mut String</code>, the function says openly that it needs one.</p>
<p>At first this feels like filling in three forms for one signature. But now think about the reading. You look at a program with 200 lines and are searching for the place where a value goes wrong. You go down the calls. Everywhere it says <code>&amp;data</code>, nothing can have changed there. In two places it says <code>&amp;mut data</code>. You have two suspects and not thirty.</p>
''', kw=['mutable reference', '&mut', 'E0596'])

K.lesson('rule', 'One writer or many readers', f'''
<h3>The notice board in the staircase</h3>
<p>In a staircase there hangs a list for the cleaning duty. If five people are standing in front of it and reading, nobody is in anybody&rsquo;s way. But if somebody takes it down in order to enter new names, the others have to wait. If they read on during that time, they see half of the old one and half of the new one. And if two people with pens are standing in front of it at once, one of them writes over what the other has just entered.</p>
<p>From this follows a simple rule that everyone understands: any number of readers, or one writer. Never both at the same time.</p>
<p>This is the main rule of borrowing in Rust, and it is the one you will have the most to do with.</p>
{viz('rsborrow')}
<h3>Playing with the checker</h3>
<p>In the field there are seven lines. <code>r1</code> and <code>r2</code> read, both are used, and only after that does <code>m</code> come with the pencil. Play it and watch the bars: each borrowing lives from the line in which it was created to the line in which it is used for the last time. The two of <code>r1</code> and <code>r2</code> have ended before <code>m</code> begins. So it is allowed.</p>
<p>Now choose the tip &ldquo;Use r1 after the mutable borrow&rdquo;. Only the last line has moved, <code>print r1</code> now stands at the very end. The bar of <code>r1</code> gets longer by this and overlaps with that of <code>m</code>. And right there it says no.</p>
<p>You can type your own lines. A good exercise: write one that you think is forbidden, say beforehand which line will be complained about, and then play it.</p>
{run('twomut')}
{compiler('error E0499: cannot borrow s as mutable more than once at a time. The labels show the first mutable borrow on line 3, the second on line 4, and the first borrow later used on line 5.')}
{run('nll')}
<h3>The end of a borrowing</h3>
<p>The second program shows what often puzzles beginners. There are two readers and one writer in the same function, and it still works. The reason is in the comment: after the line with &ldquo;hello and hello&rdquo; nobody uses <code>r1</code> and <code>r2</code> any more. For Rust they have left, even if the closing bracket is further down.</p>
<p>This was different before 2018. At that time a borrowing lasted until the bracket, and people had to put additional brackets everywhere. If you find an old piece of advice on the internet that recommends this, you know how old it is.</p>
{note('A borrow lasts from where it is made to its last use, not to the closing brace. This is called non lexical lifetimes (NLL) and has been part of Rust since the 2018 edition. That is why r3 is allowed above.', 'tip')}
{table(['What you have', 'May you add &amp;s?', 'May you add &amp;mut s?', 'May the owner change s?'], [
    ['No borrows alive', 'Yes', 'Yes', 'Yes'],
    ['One or more &amp;s alive', 'Yes', 'No (E0502)', 'No (E0502 or E0506)'],
    ['One &amp;mut s alive', 'No (E0502)', 'No (E0499)', 'No'],
])}
<h3>Using the table as a key to error messages</h3>
<p>When you see an error with borrowing, ask yourself two questions. What is already out: readers, a writer or nobody. And what do you want now: read, write, or change the thing itself.</p>
<p>The number follows from this. E0499: two pencils. E0502: readers and a pencil at the same time. E0506: the owner wants to change it while it is lent out. With these three you have covered most of the refusals of the first months.</p>
<h3>Why so strict, if nothing happens in parallel</h3>
<p>You could object that in a program with a single thread nobody is standing next to anybody. One line after the other is executed. Here is an example of why it matters nevertheless. You have a list and are holding a reference to its third element. Then you append something. The list has no more space, so it moves into a larger room, as you saw in the last chapter. Your reference still points at the old room.</p>
<p>In C++ this happens regularly, and it is hard to find, since it only goes wrong when the list happens to be full. In Rust the appending is a writer, your reference is a reader, and the rule forbids it. The same simple rule also covers the case with several threads, and you do not have to learn a second one.</p>
''', kw=['borrow rules', 'E0499', 'E0502', 'data race', 'NLL', 'non lexical lifetimes'])

K.lesson('dangle', 'No dangling references', f'''
<h3>The cloakroom that burned down</h3>
<p>You hand in your coat and get a number. In the evening the cloakroom is taken down, all coats are given away, and you are standing there with number 47. The number is not wrong. There is just nothing behind it any more.</p>
<p>A reference to something that no longer exists is called dangling, hanging in the air.</p>
{run('dangle')}
{compiler('error E0106: missing lifetime specifier. The help line explains: this function’s return type contains a borrowed value, but there is no value for it to be borrowed from. It suggests returning an owned String instead.')}
<h3>Going through the function</h3>
<p>In <code>dangle</code> a text is created. <code>&amp;s</code> makes an invitation to it. Then comes the closing bracket, and <code>s</code> is given back, together with the text. The invitation should now go out, and it would lead to an empty room.</p>
<p>The compiler says it in its own way: &ldquo;this function&rsquo;s return type contains a borrowed value, but there is no value for it to be borrowed from&rdquo;. In plain words: you are promising the outside world something borrowed, but from whom. Everything that was in the function is gone.</p>
<p>The repair is simple and is in the last suggestion: give back the text itself and not an invitation to it. Then it moves outside, has a new owner and is not given back.</p>
{scene('The hotel room key', '<p>You check out of a hotel but keep a copy of the key card. The next guest moves in. If your card still worked, you would walk into someone else’s room. A dangling pointer is that key card. Rust simply refuses to print a key for a room that is about to be given away.</p>')}
<h3>A rule of thumb</h3>
<p>If a function makes something new, it gives back the thing itself. If a function finds something in what it was given, it can give back a reference to it, because that lives outside. &ldquo;Make the first word in capital letters&rdquo; is new, so <code>String</code>. &ldquo;Show me the first word&rdquo; is already there, so <code>&amp;str</code>.</p>
''', kw=['dangling reference', 'E0106', 'missing lifetime specifier'])

K.lesson('slices', 'String slices: &str', f'''
<h3>Two bookmarks in a book</h3>
<p>You want to show a friend a passage in a book. You do not copy it out. You put in two bookmarks, one at the front, one at the back, and say: from here to there. The book stays whole, and yet you both know precisely which part is meant.</p>
<p>Such a pair of bookmarks is called a slice. For text its type is <code>&amp;str</code>, pronounced &ldquo;string slice&rdquo;. It says where it begins and how long it is.</p>
{viz('rsslice')}
<h3>Moving the bookmarks</h3>
<p>The text is &ldquo;hello world&rdquo;. With start 0 and end 5 you mark the first word. The 5 itself no longer belongs to it, as with the ranges in the chapter on loops. In step 4 you see what is stored: the address of the first letter and the length 5, 16 bytes altogether. Not a single letter was copied.</p>
<p>Move start to 6 and end to 11, and you have &ldquo;world&rdquo;. Then try the tip with &ldquo;héllo&rdquo; and the end at 2. Rust stops. The reason comes in the next lesson.</p>
{run('first')}
<h3>How first_word works</h3>
<p>The function goes through the text byte by byte. <code>enumerate</code> gives the position as well. As soon as there is a space, it gives back the piece from the start to there. If there is none, the whole text is one word, and <code>&amp;s[..]</code> means &ldquo;from the very front to the very back&rdquo;.</p>
<p>Look at who is allowed to use the function. The first time a <code>String</code> is passed in, the second time a text that is fixed in the program. Both work, because the function only asks for bookmarks, and those can be put into any text.</p>
<p>This also explains why <code>"good morning"</code> has the type <code>&amp;str</code>. The text is in the program file itself, and what you have in your hand are bookmarks to it.</p>
{note('Write functions that take <code>&amp;str</code> rather than <code>&amp;String</code>. Then they accept a String (through deref coercion), a literal, or a slice of either. Clippy warns about <code>&amp;String</code> parameters for this reason.', 'tip')}
{run('clear')}
{compiler('error E0502: cannot borrow s as mutable because it is also borrowed as immutable. word still points into s, and clear would free those bytes. Without slices, word would be a stale number and the bug would show up much later.')}
<h3>What would have happened without this rule</h3>
<p>Imagine that <code>first_word</code> did not give back a piece but a number, the position of the space: 5. Then the text is emptied. The number is still 5. Nobody notices anything. Three lines further down somebody takes the first five letters of an empty text.</p>
<p>With the slice the piece hangs on the text like a bookmark in a book. As long as the bookmark is in it, nobody may throw the book away. The mistake is no longer possible, and nobody had to pay attention.</p>
''', kw=['slice', '&str', 'string slice', 'range', 'first_word', 'string literal'])

K.lesson('utf8', 'Slices and UTF-8', f'''
<h3>Letters of different widths</h3>
<p>On an old typewriter every letter is equally wide. In printed text an i is narrow and an m is broad. If you cut such a text with scissors after exactly 2 centimetres, you may well cut through the middle of a letter.</p>
<p>It is the same with text in Rust. It is stored in UTF-8, a way of writing in which frequent characters are short and rare ones are longer. An English letter takes one byte. An é takes two. Most Indian characters take three, a crab four.</p>
{run('utf8')}
<h3>The cut through the middle</h3>
<p>&ldquo;héllo&rdquo; has five letters, but it is 6 bytes long. Byte 0 is the h, bytes 1 and 2 together are the é. The piece from 0 to 1 is &ldquo;h&rdquo;, all is well. The piece from 0 to 2 would end in the middle of the é.</p>
<p>Rust stops at this point and says so very precisely: <code>end byte index 2 is not a char boundary; it is inside 'é'</code>. Other languages would give you half a character here, and you know the result from emails in which strange signs appear where the special letters should be.</p>
{table(['Text', 'chars().count()', 'len() in bytes'], [
    ['hello', '5', '5'],
    ['héllo', '5', '6'],
    ['नमस्ते (Hindi)', '6', '18'],
    ['A crab emoji', '1', '4'],
])}
<h3>The line with the Hindi word</h3>
<p>नमस्ते needs a closer look. There are 6 characters in the sense of Unicode and 18 bytes, three each. But somebody who reads Hindi would count fewer, because some of these signs are joined with the one before them into one written unit. So there are three answers to the question of how long a text is: bytes, characters, and what a person would call a letter. The last one is not in the standard library, and there is a package called <code>unicode-segmentation</code> for it.</p>
<p>This is why <code>len()</code> gives you the bytes. It is the only one of the three numbers that is stored and does not have to be counted.</p>
{note('To cut text safely by letters, use <code>s.chars()</code>, <code>s.char_indices()</code>, or check with <code>s.is_char_boundary(i)</code> first. <code>s.get(0..2)</code> returns None instead of panicking.', 'warn')}
''', kw=['UTF-8', 'char boundary', 'bytes', 'chars', 'panic', 'is_char_boundary'])

K.lesson('arr', 'Array and Vec slices', f'''
<h3>The same trick with numbers</h3>
<p>Bookmarks can be put not only into text but into every row of things. If you have the temperatures of a year in a list and only want to look at March, you do not need to copy anything. You say: from day 59 to day 90.</p>
{run('arrays')}
<h3>Reading the output</h3>
<p><code>&amp;a[1..4]</code> takes the places 1, 2 and 3, so 2, 3 and 4, and together they make 9. After that the same function is given a whole <code>Vec</code> with 10, 20 and 30, which makes 60. The function does not care. It asked for <code>&amp;[i32]</code>, &ldquo;some row of numbers one after the other&rdquo;, and it gets that both times.</p>
<p>And 16 bytes for the bookmarks: address and length, 8 each.</p>
{mem('Every slice reference is a fat pointer: an address and a length, 16 bytes on a 64 bit computer. That length is how Rust checks every index.')}
<h3>What to write in your own functions</h3>
<p>From this follows a habit that you should take on right away. For text that is only read take <code>&amp;str</code> and not <code>&amp;String</code>. For lists that are only read take <code>&amp;[T]</code> and not <code>&amp;Vec&lt;T&gt;</code>. The second form only accepts one particular container. The first accepts everything, a whole one, a part, a fixed one, and it does not cost anything.</p>
<p>Let us put a number to it. A year of measurements, one per minute, is 525,600 numbers of 8 bytes, so around 4.2 megabytes. If you copied the month out of it for each of twelve evaluations, 4.2 megabytes would be copied once in total and twelve new rooms rented. With slices it is twelve times 16 bytes, 192 bytes.</p>
<h3>A second example: the chronicle of Tórshavn</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marjun is working on a village chronicle in Tórshavn on the Faroe Islands. It is one single thick book, written by hand, and there is no second one. Four people want to work with it.</p>
<p>At first they passed it on. Whoever had it took it home. If somebody else had a short question, they had to telephone, drive there, fetch it. Once it was away for three weeks.</p>
<p>Now it lies in a room at the community centre, and there is a list on the door. Whoever only wants to read enters themselves in blue, and there may be as many of those as want to come. Whoever wants to add something enters themselves in red. A red entry is only allowed if no blue one is open, and as long as it is there nobody else comes in.</p>
<p>For a school project a teacher needs only the pages about the winter of 1932. Marjun does not copy them. She puts in two bookmarks and writes on a slip &ldquo;pages 88 to 94&rdquo;. On that day somebody wants to have the book rebound in order to insert new pages at the front. Marjun says: not until the bookmarks are out, because after that page 88 is a different page.</p>
<p>The book has one owner, the community. The blue entries are <code>&amp;</code>, the red one is <code>&amp;mut</code>. The bookmarks are a slice. And the rebinding is the <code>clear()</code> from the example that the compiler refused. None of the four has ever heard of Rust, and yet they arrived at the same rules, because with one book and four people there are no others that work.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Borrowing lets you look at or change something without owning it. You must give it back, and the owner keeps it.</p>',
    '<p>&amp;T is shared and read only, &amp;mut T is exclusive. One &amp;mut or many &amp;, never both. Slices &amp;str and &amp;[T] borrow part of a collection.</p>',
    '<p>Borrows end at their last use (NLL). Functions should take &amp;str and &amp;[T]. Deref coercion turns &amp;String into &amp;str and &amp;Vec&lt;T&gt; into &amp;[T] automatically. Slicing panics at bad byte boundaries.</p>',
    '<p>&amp;mut T means unique access, which lets the compiler assume no aliasing, the same promise as restrict in C. The rules are checked by the borrow checker on MIR, and models like Stacked Borrows and Tree Borrows (checked by Miri) describe what unsafe code must also respect.</p>')}
<h3>A wrong belief: the borrow checker is my opponent</h3>
<p>In the first weeks there is a common sentence: &ldquo;I am fighting with the borrow checker.&rdquo; It feels like that when a program you consider right is refused. Sometimes you really are right, as the checker is careful and does not see everything. But if you look at the cases one by one, then behind most of them there is a real question that you had not asked yourself: who does this belong to, and how long does it have to live.</p>
<p>What helps is not a trick but reordering. Read first and write afterwards. Take only the part you need. Make the area smaller. If nothing helps at all, a <code>clone</code> is allowed. A program that runs and copies a little is better than none.</p>
''', kw=['array slice', '&[T]', 'Vec slice', 'fat pointer', 'deref coercion'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for a document that several people work on, such as a shared shopping list or a table at work. Has it ever happened that two people changed something at the same time and one change was lost? If so, you have seen with your own eyes what error E0499 protects you from.</p>
{recap([
    '<b>&amp;value</b> borrows. The owner keeps the value, and nothing is freed when the reference ends.',
    '<b>&amp;mut value</b> lets you change it. The variable must be <code>mut</code> too.',
    '<b>One &amp;mut or many &amp;</b>, never both at once. Errors E0499 and E0502. Borrows end at their last use.',
    '<b>No dangling references</b>: returning a reference to a local is E0106. Return the owned value instead.',
    '<b>Slices</b> &amp;str and &amp;[T] borrow part of a collection. Ranges are in bytes for text, and bad cuts panic.'],
    'Ownership and data 1.3: structs, your own types with methods.')}
{files('Three tasks: count words without taking ownership, change a value through &amp;mut, and return a slice.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does <code>&amp;s</code> create?', ['A copy of s', 'A reference that borrows s', 'A new owner', 'A slice of one byte'], 1, 'Borrow.', 'The owner keeps s.')
K.quiz('e', 'Which reference lets you change the value?', ['&amp;T', '&amp;mut T', 'Both', 'Neither'], 1, 'mut.', 'The variable must be mut too.')
K.quiz('e', 'What is the type of the literal <code>"hello"</code>?', ['String', '&amp;str', 'char', '[u8]'], 1, 'A slice into the program.', 'Its full type is &amp;\'static str.')
K.quiz('m', 'How many mutable references to s may be alive at once?', ['Zero', 'One', 'Two', 'Any number'], 1, 'Exclusive.', 'Two is E0499.')
K.quiz('m', 'What is <code>&amp;s[6..]</code> for s = "hello world"?', ['"hello"', '"world"', '" world"', '"o world"'], 1, 'Byte 6 to the end.', 'Byte 5 is the space.')
K.quiz('m', 'Why can r3 = &amp;mut s compile after r1 and r2 = &amp;s?', ['Because s is mut', 'Because r1 and r2 are not used after that point, so their borrows already ended', 'Because of clone', 'It never compiles'], 1, 'NLL.', 'Borrows end at last use.')
K.quiz('m', 'Which parameter type accepts a String, a literal and a slice?', ['String', '&amp;String', '&amp;str', '&amp;mut String'], 2, 'Deref coercion.', '&amp;String turns into &amp;str for you.')
K.quiz('h', 'What does returning <code>&amp;s</code> from a function where s is a local String give?', ['A copy', 'E0106 missing lifetime specifier', 'A null pointer', 'A move'], 1, 'Dangling.', 'Return the String instead.')
K.quiz('h', 'What happens with <code>&amp;"héllo"[0..2]</code>?', ['"hé"', '"h"', 'A panic: not a char boundary', 'A compile error'], 2, 'é is two bytes.', 'Byte 2 is inside é.')
K.quiz('h', 'How big is a <code>&amp;[i32]</code> on a 64 bit computer?', ['4 bytes', '8 bytes', '16 bytes', 'Depends on the length'], 2, 'Fat pointer.', 'Address plus length.')
K.quiz('x', 'Why does s.clear() fail while word = first_word(&amp;s) is used later?', ['clear needs &amp;mut s, but a shared borrow is still alive (E0502)', 'clear does not exist', 'word is a copy', 'Strings cannot be cleared'], 0, 'One writer or many readers.', 'This catches a stale index bug at compile time.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'For s = "hello world", how many bytes does <code>&amp;s[0..5]</code> cover?', '5', 'end minus start.', ['5 minus 0.', 'Bytes 0 to 4.', eq('5 bytes')], check=5)
K.calc('e', 'Three functions each take <code>&amp;s</code> and all three references are used on one line. How many shared borrows are alive on that line?', '3', 'Readers do not conflict.', ['Shared borrows can overlap.', 'Each &amp;s is one borrow.', eq('3 borrows, and it compiles')], check=3)
K.calc('m', 'How many bytes is "héllo" in UTF-8?', '6', 'é is two bytes.', ['h, l, l, o: 4 bytes.', 'é: 2 bytes.', eq('6 bytes')], check=6)
K.calc('m', 'A plain reference &amp;String is a thin pointer. How many bytes on a 64 bit computer?', '8', 'Just an address.', ['One usize.', 'No length is stored.', eq('8 bytes')], check=8)
K.calc('h', 'a = [1, 2, 3, 4, 5]. What is the sum of <code>&amp;a[1..4]</code>?', '9', 'Indexes 1, 2, 3.', ['Values 2, 3, 4.', '2 + 3 + 4.', eq('9')], check=9)
K.calc('h', 'The Hindi word नमस्ते has 6 chars, each 3 bytes in UTF-8. How many bytes?', '18', 'chars times bytes.', ['6 chars.', '3 bytes each.', eq('18 bytes')], check=18)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('words', 'e', 'Count words by borrowing',
         '<p>Write <code>count_words(s: &amp;str) -&gt; usize</code> that returns how many words are separated by whitespace. Use <code>split_whitespace()</code> and <code>count()</code>. The caller must still own its String afterwards.</p>',
         '''
fn count_words(s: &str) -> usize {
    todo!()
}
''', [('count_words("hello world")', '2'), ('count_words("  one   two three ")', '3'), ('count_words("")', '0')],
         '''
fn count_words(s: &str) -> usize {
    s.split_whitespace().count()
}
''', 'split_whitespace skips runs of spaces.', '<p>Taking &amp;str borrows the text, so it works for a String, a literal or a slice.</p>')
K.assign('bump', 'm', 'Change through &mut',
         '<p>Write <code>add_all(nums: &amp;mut Vec&lt;i32&gt;, by: i32) -&gt; Vec&lt;i32&gt;</code> that adds by to every number in place, then returns a clone so the test can see it. Loop with <code>for n in nums.iter_mut()</code> and write <code>*n += by</code>.</p>',
         '''
fn add_all(nums: &mut Vec<i32>, by: i32) -> Vec<i32> {
    todo!()
}
''', [('add_all(&mut vec![1, 2, 3], 10)', '[11, 12, 13]'), ('add_all(&mut vec![], 5)', '[]'), ('add_all(&mut vec![-1], 1)', '[0]')],
         '''
fn add_all(nums: &mut Vec<i32>, by: i32) -> Vec<i32> {
    for n in nums.iter_mut() {
        *n += by;
    }
    nums.clone()
}
''', 'The star in <code>*n</code> follows the reference to the number itself.', '<p>iter_mut hands out one &amp;mut i32 at a time, so the rule of one writer is kept.</p>')
K.assign('last', 'h', 'Return a slice',
         '<p>Write <code>last_word(s: &amp;str) -&gt; &amp;str</code> that returns the last space separated word, or "" for empty text. Use <code>rsplit(\' \')</code> and <code>next()</code>, or search for the last space with <code>rfind</code>.</p>',
         '''
fn last_word(s: &str) -> &str {
    todo!()
}
''', [('last_word("hello big world")', '"world"'), ('last_word("single")', '"single"'), ('last_word("")', '""')],
         '''
fn last_word(s: &str) -> &str {
    match s.rfind(' ') {
        Some(i) => &s[i + 1..],
        None => s,
    }
}
''', 'rfind gives the byte index of the last space. The word starts one byte later.', '<p>The returned slice borrows from s, so the compiler ties its lifetime to the input. Lifetimes are covered in the Abstractions section.</p>')

K.must('Borrowing', '&amp;value borrows without taking ownership. Nothing is freed when the reference ends.')
K.must('Mutable references', '&amp;mut value lets you change it. The variable must be mut.')
K.must('The rule', 'One &amp;mut or any number of &amp; at a time, never both. Borrows end at their last use (NLL).')
K.must('No dangling', 'References can never outlive the owner. Returning a reference to a local is E0106.')
K.must('Slices', '&amp;str and &amp;[T] borrow part of a collection, store pointer and length, and panic on bad byte boundaries.')

T = K.topic(
    slug='rs-borrow', topic='rs-borrow', step=(1, 'Ownership and borrowing', 'rs-o1', 'The rules that make Rust memory safe without a garbage collector.', 'Beginner'),
    title='References, borrowing and slices', short='Borrowing', badge='1.2', minutes=55,
    lead='Borrow values with & and &mut, the rule of one writer or many readers, why dangling references cannot exist, and how string and array slices point into data.',
    desc='Rust references, borrowing, mutable references, E0499, E0502, E0596, E0106 dangling reference, non lexical lifetimes, string slices &str, array slices &[T], UTF-8 char boundary panic, fat pointers',
    summary='References, the borrowing rule, dangling references and slices.',
    keywords=['borrow', 'reference', '&mut', 'slice', '&str', 'NLL'],
    recap='<p>A reference borrows a value without owning it. You may have one mutable borrow or many shared ones, and slices borrow part of a collection.</p>',
    added='2026-12-03')
