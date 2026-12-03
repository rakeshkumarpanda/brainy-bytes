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
{talk('In the last chapter, giving a String to a function meant losing it. A reference fixes that. Writing an ampersand before a value, like and s1, creates a reference: a pointer that lets the function look at the value without owning it. This is called borrowing. Just like a book from a library, you can read it, then you give it back, and the owner still has it. When the reference goes out of scope, nothing is freed, because it never owned anything.')}
{run('len')}
{wwh('A reference <code>&amp;T</code> is a pointer to a value owned by someone else. Making one is called borrowing.',
     'So functions can use a value without taking ownership, and the caller keeps it.',
     'The compiler checks that every reference is used only while the owner is still alive and not in a conflicting way.')}
{mem('Like a pointer in C, a reference is just an address, 8 bytes on a 64 bit computer. Unlike a C pointer, it is guaranteed never to be null and never to point at freed memory.')}
''', kw=['reference', 'borrowing', '&', 'pointer', 'calculate_length'])

K.lesson('mutref', 'Mutable references', f'''
{talk('A plain reference is read only. If you try to change a value through it, the compiler says you cannot borrow it as mutable. To change a borrowed value, both the variable and the reference must say so: let mut s, and and mut s. Rust makes changing things visible on purpose, so when you read code you can see which calls might change your data.')}
{run('immut')}
{compiler('error E0596: cannot borrow *some_string as mutable, as it is behind a &amp; reference. The help line suggests changing the parameter to <code>&amp;mut String</code>.')}
{run('change')}
''', kw=['mutable reference', '&mut', 'E0596'])

K.lesson('rule', 'One writer or many readers', f'''
{talk('Here is the main borrowing rule. At any moment you can have either one mutable reference, or any number of shared references, but not both. Think of a shared document. Many people can read it at once with no trouble. But if someone is editing it, nobody else should be reading or editing at the same time, or they see half finished changes. Rust checks this when it compiles, so data races, two hands changing the same data at the same time, cannot happen.')}
{viz('rsborrow')}
{run('twomut')}
{compiler('error E0499: cannot borrow s as mutable more than once at a time. The labels show the first mutable borrow on line 3, the second on line 4, and the first borrow later used on line 5.')}
{run('nll')}
{note('A borrow lasts from where it is made to its last use, not to the closing brace. This is called non lexical lifetimes (NLL) and has been part of Rust since the 2018 edition. That is why r3 is allowed above.', 'tip')}
{table(['What you have', 'May you add &amp;s?', 'May you add &amp;mut s?', 'May the owner change s?'], [
    ['No borrows alive', 'Yes', 'Yes', 'Yes'],
    ['One or more &amp;s alive', 'Yes', 'No (E0502)', 'No (E0502 or E0506)'],
    ['One &amp;mut s alive', 'No (E0502)', 'No (E0499)', 'No'],
])}
''', kw=['borrow rules', 'E0499', 'E0502', 'data race', 'NLL', 'non lexical lifetimes'])

K.lesson('dangle', 'No dangling references', f'''
{talk('A dangling reference points at memory that has already been freed. In C that is a classic bug: a function returns a pointer to a local variable that no longer exists. In Rust it does not compile. The compiler sees that s will be dropped at the end of dangle, so a reference to it would point at nothing. The fix is to return the String itself, which moves ownership out.')}
{run('dangle')}
{compiler('error E0106: missing lifetime specifier. The help line explains: this function’s return type contains a borrowed value, but there is no value for it to be borrowed from. It suggests returning an owned String instead.')}
{scene('The hotel room key', '<p>You check out of a hotel but keep a copy of the key card. The next guest moves in. If your card still worked, you would walk into someone else’s room. A dangling pointer is that key card. Rust simply refuses to print a key for a room that is about to be given away.</p>')}
''', kw=['dangling reference', 'E0106', 'missing lifetime specifier'])

K.lesson('slices', 'String slices: &str', f'''
{talk('A slice is a reference to part of a collection. A string slice, written and str, points at some bytes of a String plus a length. and s from 0 to 5 is hello. A range start dot dot end includes start and stops before end. You can leave out start to begin at 0, or leave out end to go to the end. String literals in your code are slices too, pointing into the program file itself. That is why the type of "hello" is and str.')}
{viz('rsslice')}
{run('first')}
{note('Write functions that take <code>&amp;str</code> rather than <code>&amp;String</code>. Then they accept a String (through deref coercion), a literal, or a slice of either. Clippy warns about <code>&amp;String</code> parameters for this reason.', 'tip')}
{run('clear')}
{compiler('error E0502: cannot borrow s as mutable because it is also borrowed as immutable. word still points into s, and clear would free those bytes. Without slices, word would be a stale number and the bug would show up much later.')}
''', kw=['slice', '&str', 'string slice', 'range', 'first_word', 'string literal'])

K.lesson('utf8', 'Slices and UTF-8', f'''
{talk('Rust strings are always valid UTF-8. English letters take one byte, but letters like é take two, most Indian scripts take three, and emoji take four. Slice ranges are counted in bytes, not letters. If a range cuts a letter in half, Rust stops the program with a panic instead of giving you broken text.')}
{run('utf8')}
{table(['Text', 'chars().count()', 'len() in bytes'], [
    ['hello', '5', '5'],
    ['héllo', '5', '6'],
    ['नमस्ते (Hindi)', '6', '18'],
    ['A crab emoji', '1', '4'],
])}
{note('To cut text safely by letters, use <code>s.chars()</code>, <code>s.char_indices()</code>, or check with <code>s.is_char_boundary(i)</code> first. <code>s.get(0..2)</code> returns None instead of panicking.', 'warn')}
''', kw=['UTF-8', 'char boundary', 'bytes', 'chars', 'panic', 'is_char_boundary'])

K.lesson('arr', 'Array and Vec slices', f'''
{talk('Slices work for any list, not just text. and a from 1 to 4 has the type and square bracket i32, a slice of i32. A function that takes a slice can be given an array, part of an array, or a Vec, so one function serves them all.')}
{run('arrays')}
{mem('Every slice reference is a fat pointer: an address and a length, 16 bytes on a 64 bit computer. That length is how Rust checks every index.')}
{ladder(
    '<p>Borrowing lets you look at or change something without owning it. You must give it back, and the owner keeps it.</p>',
    '<p>&amp;T is shared and read only, &amp;mut T is exclusive. One &amp;mut or many &amp;, never both. Slices &amp;str and &amp;[T] borrow part of a collection.</p>',
    '<p>Borrows end at their last use (NLL). Functions should take &amp;str and &amp;[T]. Deref coercion turns &amp;String into &amp;str and &amp;Vec&lt;T&gt; into &amp;[T] automatically. Slicing panics at bad byte boundaries.</p>',
    '<p>&amp;mut T means unique access, which lets the compiler assume no aliasing, the same promise as restrict in C. The rules are checked by the borrow checker on MIR, and models like Stacked Borrows and Tree Borrows (checked by Miri) describe what unsafe code must also respect.</p>')}
''', kw=['array slice', '&[T]', 'Vec slice', 'fat pointer', 'deref coercion'])

K.lesson('recap', 'Chapter summary', f'''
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
''', [('add_all(&mut vec![1, 2, 3], 10)', '[11, 12, 13]'), ('add_all(&mut vec![], 5)', 'Vec::<i32>::new()'), ('add_all(&mut vec![-1], 1)', '[0]')],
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
