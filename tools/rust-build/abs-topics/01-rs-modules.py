# Building abstractions 2.1: packages, crates and modules. Follows The Rust Programming Language chapter 7 (packages
# and crates, binary and library crates, the crate root, the restaurant example, mod, paths absolute and relative,
# pub, super, pub structs with private fields, pub enums, use, idiomatic use paths, as, pub use re-exports, nested
# paths, glob imports, modules in separate files with the src/front_of_house/hosting.rs layout), the Cargo Book
# (Cargo.toml, src/main.rs and src/lib.rs, src/bin, cargo add, semver ranges, Cargo.lock) and the Rust Reference on
# visibility (pub(crate), pub(super), pub(in path)). The cargo run output below is a real run with cargo 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term

chapter('rs-modules')
K = RKit()

K.code('restaurant', r'''
mod front_of_house {
    pub mod hosting {
        pub fn add_to_waitlist() -> &'static str {
            "added to the waitlist"
        }
        fn seat_at_table() {}          // private: only code inside hosting can call it
    }
}

mod back_of_house {
    pub fn fix_incorrect_order() -> String {
        cook_order();
        super::deliver_order()         // super: the parent module, here the crate root
    }
    fn cook_order() {}
}

fn deliver_order() -> String {
    String::from("order fixed and delivered")
}

pub fn eat_at_restaurant() {
    // absolute path
    println!("{}", crate::front_of_house::hosting::add_to_waitlist());
    // relative path
    println!("{}", front_of_house::hosting::add_to_waitlist());
    println!("{}", back_of_house::fix_incorrect_order());
}

fn main() {
    eat_at_restaurant();
}
''')

K.code('private', r'''
mod front_of_house {
    mod hosting {
        fn add_to_waitlist() {}
    }
}

fn main() {
    crate::front_of_house::hosting::add_to_waitlist();
}
''', fail=True)

K.code('fields', r'''
mod back_of_house {
    pub struct Breakfast {
        pub toast: String,
        seasonal_fruit: String,        // private field
    }

    impl Breakfast {
        pub fn summer(toast: &str) -> Breakfast {
            Breakfast {
                toast: String::from(toast),
                seasonal_fruit: String::from("peaches"),
            }
        }
        pub fn fruit(&self) -> &str {
            &self.seasonal_fruit
        }
    }

    #[derive(Debug)]
    pub enum Appetizer {
        Soup,                          // variants of a pub enum are all pub
        Salad,
    }
}

fn main() {
    let mut meal = back_of_house::Breakfast::summer("Rye");
    meal.toast = String::from("Wheat");          // allowed: toast is pub
    println!("I'd like {} toast please, with {}", meal.toast, meal.fruit());
    // meal.seasonal_fruit = String::from("blueberries");   // error E0616: field is private
    let order = (back_of_house::Appetizer::Soup, back_of_house::Appetizer::Salad);
    println!("{order:?}");
}
''')

K.code('use', r'''
use std::collections::HashMap;
use std::fmt::Result;
use std::io::Result as IoResult;               // rename to avoid a clash
use std::{cmp::Ordering, mem};                 // nested paths

mod shapes {
    pub mod circle {
        pub fn area(r: f64) -> f64 {
            std::f64::consts::PI * r * r
        }
    }
    pub use self::circle::area as circle_area; // re-export under a new name
}

use shapes::circle;                            // bring the module, call circle::area

fn check() -> Result {
    Ok(())
}

fn read() -> IoResult<u8> {
    Ok(7)
}

fn main() {
    let mut map = HashMap::new();
    map.insert(1, 2);
    println!("{map:?}");
    println!("{:.2} {:.2}", circle::area(1.0), shapes::circle_area(2.0));
    println!("{:?} {:?} {:?}", check(), read(), 3.cmp(&5) == Ordering::Less);
    println!("an i64 is {} bytes", mem::size_of::<i64>());
}
''')

K.code('vis', r'''
mod library {
    pub(crate) fn for_this_crate() -> &'static str {
        "visible anywhere in this crate"
    }

    pub mod shelf {
        pub(super) fn for_parent() -> &'static str {
            "visible in library only"
        }
        pub(in crate::library) fn also_parent() -> &'static str {
            "same, written as a path"
        }
    }

    pub fn tour() -> String {
        format!("{} | {}", shelf::for_parent(), shelf::also_parent())
    }
}

fn main() {
    println!("{}", library::for_this_crate());
    println!("{}", library::tour());
}
''')

K.lesson('crates', 'Packages, crates and Cargo', f'''
<h3>The moving boxes</h3>
<p>When people move for the first time, they throw everything into boxes as it comes. In the new flat they open the third box looking for the tin opener and find a boot, two books and a lamp. When they move for the second time, they write &ldquo;Kitchen 1&rdquo; on it and put only kitchen things in.</p>
<p>A program with 100 lines fits into one single box. With 1,000 you begin to search. With 10,000 nobody finds anything any more unless somebody has sorted it. Rust gives you three sizes of container for this, and the names are a little unusual.</p>
{table(['Word', 'What it is', 'Example'], [
    ['Package', 'A Cargo.toml plus its crates', 'The restaurant folder'],
    ['Crate', 'One unit the compiler builds', 'restaurant (library) and restaurant (binary)'],
    ['Crate root', 'The file the compiler starts from', 'src/lib.rs, src/main.rs'],
    ['Module', 'A named group of items inside a crate', 'front_of_house, hosting'],
    ['Path', 'The name of an item, step by step', 'crate::front_of_house::hosting'],
])}
<h3>Package, crate, module</h3>
<p>A package is the lorry. It has a freight list, the file <code>Cargo.toml</code>, and everything travels together.</p>
<p>A crate is a box on the lorry. For the compiler this is the unit: it always translates one whole crate. There are two sorts. A binary crate becomes a program that one can start, and it has a <code>main</code>. A library crate becomes a collection of tools that others can use, and has none.</p>
<p>A module is a compartment in the box. It exists only so that people can find their way around. For the compiler you could just as well throw everything together.</p>
<p>And a path is the description of the way there: lorry, box, compartment, thing.</p>
{steps('Rules Cargo follows', [
    'A package can have at most one library crate.',
    'It can have any number of binary crates. Extra ones go in <code>src/bin/</code>, one file each.',
    'It must have at least one crate.',
    '<code>cargo new name</code> makes a binary package, <code>cargo new --lib name</code> a library.',
])}
<h3>Why at most one library</h3>
<p>These rules look arbitrary. The thought behind them: if somebody writes <code>rand = "0.9"</code>, then they want to get one thing and not have to choose from three. So a package offers at most one library to the outside. Programs, on the other hand, may be several, for example a server and next to it a small tool for tidying up, and both use the same library.</p>
<p>This gives you a good structure for almost every project. Put what the program can do into the library, <code>src/lib.rs</code>. Leave in <code>src/main.rs</code> only what is needed for starting: read the command line, call the library, print the result. Then you can test everything without starting the program, and if one day you want a website on top of it, the library is already there.</p>
{show('Cargo.toml with dependencies', '[package]\nname = "restaurant"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\nrand = "0.9"\nserde = {{ version = "1", features = ["derive"] }}', {7: 'Means any 0.9.x version: Cargo follows semantic versioning, so 0.9 to below 0.10.', 8: 'Means 1.x, at least 1.0.0 and below 2.0.0. features turns on optional parts of the crate.'}, 'toml')}
{note('<code>cargo add rand</code> writes the line for you with the newest version. Cargo.lock records the exact versions picked, so every build of an application uses the same code. Commit Cargo.lock for applications.', 'tip')}
<h3>Reading the version numbers</h3>
<p>A version has three numbers: large, medium, small. If the last one goes up, something was repaired. If the middle one goes up, something was added. If the first one goes up, something may have been changed so that your code no longer fits.</p>
<p><code>serde = "1"</code> therefore means: anything from version 1, but not 2. For packages that still begin with a 0, the rule is stricter, because they are still moving a lot. There the middle number counts as the large one. This is why <code>rand = "0.9"</code> does not take 0.10.</p>
<h3>What comes along with one package</h3>
<p>If you write one line into the freight list, more than one thing often arrives. <code>rand</code> needs other packages for its own work, and these need others again. With <code>cargo tree</code> you see the whole family as a tree. A small web server of a few hundred lines easily comes to 80 or 100 crates.</p>
<p>This is not bad in itself. These people have done work that you do not have to do. But each one is code by strangers that runs in your program with all your rights. Two questions are worth asking before you add one. Would it be twenty lines if I wrote it myself. And is somebody still looking after it, that is, when was the last version published. For a package that pads a text with spaces on the left, the answer to the first is yes. For encryption it is always no.</p>
''', kw=['package', 'crate', 'binary crate', 'library crate', 'crate root', 'Cargo.toml', 'cargo add', 'Cargo.lock'])

K.lesson('mods', 'Modules and paths', f'''
<h3>The restaurant with two worlds</h3>
<p>A restaurant has a front and a back. In the front there are tables, guests, a book with reservations. At the back it is hot, and somebody shouts for more parsley. The two have different people, different rules, and a door in between.</p>
<p>The official Rust book uses this restaurant for its explanation of modules, and we stay with it, since the picture fits so well.</p>
{run('restaurant')}
<h3>Who calls whom</h3>
<p>There are two modules, <code>front_of_house</code> and <code>back_of_house</code>. In the front one there is another one, <code>hosting</code>, for receiving guests. Modules can contain modules, as folders contain folders.</p>
<p><code>eat_at_restaurant</code> stands outside both. It goes to the reception in two ways. The first begins with <code>crate::</code>, that is, at the very top, like an address with town, street and house number. The second begins where you are standing, like &ldquo;second door on the left&rdquo;.</p>
<p>In the kitchen there is a third way. <code>super::deliver_order()</code> means: go one floor up and look there. The kitchen has repaired an order, and the delivery is a matter of the house and not of the kitchen.</p>
{versus('Path styles', ['Starts with', 'Meaning', 'Example'], [
    ['crate::', 'From the crate root (absolute)', '<code>crate::front_of_house::hosting</code>'],
    ['a name', 'From the current module (relative)', '<code>front_of_house::hosting</code>'],
    ['super::', 'From the parent module', '<code>super::deliver_order()</code>'],
    ['self::', 'From the current module, said clearly', '<code>self::circle::area</code>'],
], 'Absolute paths keep working when you move the calling code. Relative paths keep working when you move a whole group of modules together.')}
<h3>Which form when</h3>
<p>If you are not sure, take the one with <code>crate::</code>. It works from everywhere and can be searched for. The relative one is shorter and has an advantage when a whole module moves: what is inside it does not have to be changed.</p>
<p><code>super</code> is most common in tests. There is a small module <code>tests</code> at the bottom of the file, and with <code>use super::*;</code> it fetches everything from the floor above. You will see this in the chapter on testing.</p>
''', kw=['module', 'mod', 'path', 'crate::', 'super', 'self', 'module tree'])

K.lesson('privacy', 'Private by default, pub to share', f'''
<h3>The staff door</h3>
<p>In a restaurant there is a door with a sign, &ldquo;Staff only&rdquo;. A guest does not go in there. Not because there is a secret behind it, but because they would be in the way, and because the cook wants to be able to move the pots around without having to ask the guests.</p>
<p>In Rust each door is a staff door at first. If the guests are to go through, you write <code>pub</code> on it, for public.</p>
{viz('rsmod')}
<h3>Door by door</h3>
<p>The path has several stations, and each one has to be open. In the animation <code>hosting</code> and <code>add_to_waitlist</code> are marked as <code>pub</code>. The first station is the house itself. <code>front_of_house</code> is not marked and is nevertheless visible, because <code>eat_at_restaurant</code> stands on the same corridor. Neighbours see each other. Then come two open doors, and the call works.</p>
<p>Now delete <code>hosting</code> in the field and play it again. Now it already ends at the second door, although the function behind it is open. An open cupboard in a locked room is of no use to you.</p>
{run('private')}
{compiler('error E0603: module hosting is private. The note points at the line where hosting is declared without pub. Fix it by writing <code>pub mod hosting</code> and <code>pub fn add_to_waitlist</code>.')}
{run('fields')}
<h3>The breakfast with the secret ingredient</h3>
<p>A <code>Breakfast</code> has two boxes. The guest may choose the toast, so <code>toast</code> is public. Which fruit there is is decided by the kitchen depending on the season, so <code>seasonal_fruit</code> is not.</p>
<p>That is why the guest cannot put a breakfast together themselves. They would have to fill in all the boxes, and they cannot reach one of them. They have to ask the kitchen: <code>Breakfast::summer("Rye")</code>. After that they may change the toast to Wheat, but not the fruit. The output says &ldquo;Wheat toast please, with peaches&rdquo;.</p>
<p>With the enum it is different. If the starters are public, all of them are. A menu with a secret starter would be of no use to anybody.</p>
{table(['Item', 'pub makes public', 'Still private'], [
    ['pub struct', 'The type name', 'Every field, until each field gets pub'],
    ['pub enum', 'The type and all its variants', 'Nothing, variants are always public'],
    ['pub mod', 'The module name', 'Its contents, until each item gets pub'],
    ['pub fn', 'The function', 'Nothing'],
])}
<h3>What the locks are good for</h3>
<p>It is not about secrets. Anyone can open the file and read everything. It is about promises.</p>
<p>Everything that is <code>pub</code> is a promise to all the others: this exists, and it stays. Everything without <code>pub</code> you may change tomorrow. If you make a box private and offer a function for it, you can later store the thing differently, and nobody notices anything.</p>
<p>A small calculation shows how much this matters. Say a module has 40 functions, 6 of which are public. If you want to rebuild something, you have to look at the use of 6 functions in the whole program. If all 40 were public, it would be 40. So open as few doors as possible. You can always open one later. To close one again you first have to ask everybody who goes through it.</p>
{note('A struct with a private field cannot be built with braces from outside its module. That is why Breakfast needs a constructor such as summer. This is how libraries protect rules about their data.', 'exam')}
<h3>A rule that cannot be broken any more</h3>
<p>Here is what private boxes are really good for. A discount must be between 0 and 50 percent. If the box is public, then everyone in the program can write a 90 into it, and the rule lives only in the heads of the people who know about it.</p>
<p>If the box is private and there is only <code>Discount::new(value)</code>, which refuses everything above 50, then the rule holds in the whole program. Nobody can get past it, not by accident and not in a hurry. When reading you no longer have to wonder whether the value is right. If there is a <code>Discount</code>, then it is right.</p>
<p>You have already seen this with <code>String</code>. The bytes inside are private, and that is why every <code>String</code> contains valid text. If anyone could write into it directly, each function would have to check first.</p>
<h3>Neighbours and floors</h3>
<p>Two rules answer nearly all questions about visibility. A thing without <code>pub</code> can be seen in its own module and in everything inside it. So a child sees everything its parents have, even the private things. The parents do not see what the child keeps to itself. In the restaurant the kitchen may use <code>deliver_order</code>, which has no <code>pub</code>, because the kitchen lies inside the house.</p>
<p>If you remember this picture, you will not have to look it up: from inside one can look out, from outside one cannot look in.</p>
''', kw=['pub', 'privacy', 'E0603', 'private by default', 'pub struct', 'pub enum', 'E0616'])

K.lesson('use', 'Bringing names in with use', f'''
<h3>The speed dial</h3>
<p>You could dial the complete number of your mother each time, with the country code. Or you save it under &ldquo;Mum&rdquo;. The number remains the same, only the way there becomes shorter.</p>
<p><code>use</code> is this entry in the telephone. After <code>use std::collections::HashMap;</code> you only write <code>HashMap</code>.</p>
{run('use')}
<h3>The special forms, one after the other</h3>
<p>In the program there are two things with the name <code>Result</code>, one for formatting and one for input and output. Two contacts called &ldquo;Anna&rdquo; are a problem, so one of them gets a different name: <code>use std::io::Result as IoResult;</code>.</p>
<p><code>use std::{{cmp::Ordering, mem}};</code> fetches two things from the same house in one line.</p>
<p><code>pub use self::circle::area as circle_area;</code> is a special case. It makes a shortcut and gives it to others as well. In the output you can see both ways: <code>circle::area(1.0)</code> gives 3.14 and <code>shapes::circle_area(2.0)</code> gives 12.57. The formula is pi times the radius squared, so 3.14159 times 4 for the second one.</p>
{table(['Form', 'Example', 'Effect'], [
    ['Plain', '<code>use std::collections::HashMap;</code>', 'HashMap can be used directly'],
    ['Rename', '<code>use std::io::Result as IoResult;</code>', 'A new local name'],
    ['Nested', '<code>use std::{{cmp::Ordering, mem}};</code>', 'Several items in one line'],
    ['Self in a list', '<code>use std::io::{{self, Write}};</code>', 'io and io::Write'],
    ['Glob', '<code>use std::collections::*;</code>', 'Everything public, mostly for tests and preludes'],
    ['Re-export', '<code>pub use crate::front_of_house::hosting;</code>', 'Users can write restaurant::hosting'],
])}
<h3>Habits that others expect</h3>
<p>For functions people usually fetch the module and not the function: <code>use shapes::circle;</code> and then <code>circle::area(...)</code>. Whoever reads the line sees that <code>area</code> comes from somewhere else. For types such as <code>HashMap</code> people fetch the thing directly, since everyone knows it.</p>
<p>Avoid the star in ordinary code. <code>use something::*;</code> fetches everything that is there, and after three such lines nobody can say where a name comes from. In tests and for packages that offer a <code>prelude</code> expressly for this purpose it is in order.</p>
<h3>Why some names are simply there</h3>
<p>You have used <code>Vec</code>, <code>String</code>, <code>Option</code> and <code>println!</code> without ever fetching them with <code>use</code>. There is a short list of names that Rust puts in every file by itself. It is called the prelude, the part that is played before the actual piece begins. It contains only what practically every program needs. <code>HashMap</code> is not in it, and that is why you have to fetch it.</p>
<p>Since the 2024 edition a few more names belong to it, for example <code>Future</code>. If you see an example on the internet in which a <code>use</code> line is missing or superfluous, it may be due to this.</p>
<p>The error for a missing name is E0433 or E0425, &ldquo;cannot find&rdquo;. The compiler nearly always suggests the right <code>use</code> line along with it, and in the editor one click inserts it. You do not have to learn by heart where things live.</p>
''', kw=['use', 'as', 'pub use', 're-export', 'nested paths', 'glob import', 'idiomatic use'])

K.lesson('files', 'Modules in separate files', f'''
<h3>One folder per room</h3>
<p>So far all the modules have stood in one file. That is good for learning. In a real project each module gets its own file, and Rust makes a simple rule out of it: the name of the module is the name of the file.</p>
{term(['restaurant/', '  Cargo.toml', '  src/', '    lib.rs                  mod front_of_house;  pub use ...hosting;', '    main.rs                 fn main() calls restaurant::eat_at_restaurant()', '    front_of_house.rs       pub mod hosting;', '    front_of_house/', '      hosting.rs            pub fn add_to_waitlist()'], 'The file layout')}
{show('src/lib.rs', 'mod front_of_house;\n\npub use crate::front_of_house::hosting;\n\npub fn eat_at_restaurant() -> String {{\n    hosting::add_to_waitlist()\n}}', {1: 'A semicolon, not a block: load the module from src/front_of_house.rs.', 3: 'Re-export hosting, so main.rs and other crates can write restaurant::hosting.'})}
<h3>The one line that does everything</h3>
<p>In <code>lib.rs</code> it says <code>mod front_of_house;</code> with a semicolon in place of the curly brackets. This means: this module exists, its content is in <code>front_of_house.rs</code>. In that file it says <code>pub mod hosting;</code>, and so Rust looks in the folder <code>front_of_house</code> for <code>hosting.rs</code>.</p>
<p>Many people think that <code>mod</code> is like <code>import</code> in Python and write it at the top of every file that needs something. That is not so. <code>mod</code> is the entry in the table of contents, and each chapter is entered exactly once. For using it there is <code>use</code>.</p>
<p>If you create a file and forget the <code>mod</code> line, then the file does not exist for the compiler. You can write any nonsense in it, and there will be no message. If one day you wonder why a mistake is not being reported, look there first.</p>
{term(['$ cargo run', '   Compiling restaurant v0.1.0 (/home/you/restaurant)', '    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.39s', '     Running `target/debug/restaurant`', 'added to the waitlist', 'added to the waitlist'], 'A real run with cargo 1.100.1')}
{note('The older style <code>src/front_of_house/mod.rs</code> still works, but mixing both styles for one module is an error. Most new code uses front_of_house.rs next to a front_of_house folder.', 'tip')}
<h3>When to split</h3>
<p>There is no fixed limit. Good reasons are: you are scrolling a lot, two people often work on the same file, or you can say in one sentence what a part does. A bad reason is a number of lines that somebody once read somewhere.</p>
<p>And split by subject and not by kind. A folder &ldquo;structs&rdquo;, one &ldquo;functions&rdquo; and one &ldquo;errors&rdquo; looks tidy, but for each change you have to go into all three. &ldquo;Orders&rdquo;, &ldquo;customers&rdquo; and &ldquo;invoices&rdquo; is better.</p>
<h3>How a project grows</h3>
<p>It helps to have seen the three usual stages once.</p>
<p>At first there is one file, <code>main.rs</code>, with 150 lines. That is entirely in order. Do not begin with ten empty files.</p>
<p>At 500 lines you notice that three subjects have formed. You mark them with <code>mod prices {{ ... }}</code> in the same file. Nothing is moved yet, but the compiler now shows you who needs what from whom, because everywhere a <code>pub</code> is missing it complains. This is a free check of your structure. If you need a <code>pub</code> on nearly everything, then the border is in the wrong place.</p>
<p>After that you cut out each block and put it in its own file. Only the content of the brackets moves, and in the place of the block there is <code>mod prices;</code>. No other line in the program has to be changed, since the paths stay the same. This works in five minutes, and you can do it at any time.</p>
<p>If it grows further, several packages come into being that live in one folder and share one <code>Cargo.lock</code>. That is called a workspace, and it comes in the section on real projects.</p>
''', kw=['module files', 'mod.rs', 'src/lib.rs', 'src/main.rs', 'file layout'])

K.lesson('vis', 'Finer visibility', f'''
<h3>Keys for the staff</h3>
<p>Between &ldquo;everyone&rdquo; and &ldquo;nobody&rdquo; there is a lot. In a hotel the cook has a key to the storeroom, the cleaning staff has one to all the rooms, and the guest one to their own.</p>
{run('vis')}
<h3>Three keys</h3>
<p><code>pub(crate)</code> opens for everything in the same crate, but not for strangers who use your library. This is the most useful one by far. Inside you can work together as you like, and to the outside you have promised nothing.</p>
<p><code>pub(super)</code> opens for one floor up. <code>pub(in crate::library)</code> says the same with a complete address. You will meet the last two rarely.</p>
<p>If you write a library, the difference between <code>pub</code> and <code>pub(crate)</code> is a decision with consequences. The first is a contract with people whom you do not know. The second is an arrangement within the family.</p>
<h3>A second example: the theatre group in Turku</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A theatre group in Turku has a small program for its bookings. Eero wrote it in one file, 2,300 lines. Now Saara is to help, and on the first evening she asks where the price for pupils is worked out. Eero searches for ten minutes.</p>
<p>They take a sheet of paper and write down what the program deals with: performances, seats, prices, letters to guests. This becomes four modules, each in its own file. Then they draw lines, who needs what from whom. The letters need the name of the performance. Prices need the kind of seat. The seats need nobody.</p>
<p>Then comes the interesting part. In the module <code>seats</code> there is a list with the states of all the seats. Up to now every part of the program had access to it, and once a seat had been sold twice because the letters module had set a seat to &ldquo;free&rdquo; while testing. Now the list is private. There are three public functions: <code>is_free</code>, <code>reserve</code> and <code>release</code>. Whoever wants to change something has to go through one of these doors, and behind each one there is a check.</p>
<p>In 2,300 lines there had been 31 places that touched the list. Afterwards there are three.</p>
<p>Eero writes <code>pub(crate)</code> in front of the function that Saara needs for the evening statistics, since a visitor from outside has no use for it. And <code>main.rs</code> has 40 lines at the end. It opens the window, and everything else is in the library.</p>
<p>Saara finds the price for pupils the next time in less than a minute. It is in <code>prices.rs</code>. Nobody had to explain it to her.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A crate is a program or a library. Modules group code inside it, and paths name things. Everything is private until you write pub.</p>',
    '<p>crate::, super:: and self:: start paths. use makes shortcuts, as renames, pub use re-exports. <code>mod x;</code> loads src/x.rs.</p>',
    '<p>pub on a struct does not open its fields. Enum variants are always public. pub(crate) and pub(super) give in between visibility.</p>',
    '<p>A crate’s public API is everything reachable through pub paths, including re-exports. Tools like cargo-semver-checks compare public APIs between versions to catch breaking changes before you publish.</p>')}
<h3>A wrong belief: private means safe</h3>
<p><code>pub</code> and private are for the people who build the program. They have nothing to do with attackers. If there is a password in a private box, it is in the finished file nevertheless, and with a simple tool it can be read out in a few seconds. Secrets do not belong in the code, no matter behind how many doors.</p>
''', kw=['pub(crate)', 'pub(super)', 'pub(in path)', 'visibility', 'public API'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look at a folder on your computer that has got out of hand. If it were a program, which three or four modules would there be. And with each one: which two or three things would others really need to get at, and what could you keep to yourself.</p>
{recap([
    '<b>Package</b> = Cargo.toml + crates. <b>Crate</b> = one binary or library, starting at its crate root.',
    '<b>mod</b> groups items. Paths start with crate::, a name, super:: or self::.',
    '<b>Private by default</b>. pub opens one item. pub struct fields stay private, enum variants do not.',
    '<b>use</b> makes shortcuts, <b>as</b> renames, <b>pub use</b> re-exports.',
    '<b><code>mod x;</code></b> loads src/x.rs, children go in src/x/. pub(crate) and pub(super) fine tune access.'],
    'Building abstractions 2.2: generics, one function for many types.')}
{files('Three tasks: fix a module so it compiles, a bank account that protects its balance, and a re-export.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which file is the crate root of a binary crate?', ['Cargo.toml', 'src/main.rs', 'src/lib.rs', 'main.toml'], 1, 'The program starts there.', 'src/lib.rs is the library root.')
K.quiz('e', 'What is the default visibility of items in a module?', ['Public', 'Private', 'Crate wide', 'Depends on the edition'], 1, 'Closed doors.', 'Add pub to open.')
K.quiz('e', 'What does <code>super::</code> mean in a path?', ['The crate root', 'The parent module', 'The standard library', 'The current function'], 1, 'Up one level.', 'Like .. in folders.')
K.quiz('m', 'You write <code>pub struct Breakfast</code> with no pub fields. Can outside code read meal.toast?', ['Yes', 'No, fields stay private until marked pub', 'Only with use', 'Only in tests'], 1, 'Each field decides.', 'Error E0616.')
K.quiz('m', 'Are the variants of a pub enum public?', ['No', 'Yes, all of them', 'Only the first', 'Only with derive'], 1, 'Unlike structs.', 'An enum with private variants would be useless.')
K.quiz('m', 'Where does <code>mod garden;</code> in src/lib.rs load the module from?', ['garden.toml', 'src/garden.rs (or src/garden/mod.rs)', 'Cargo.toml', 'crates.io'], 1, 'Same folder.', 'Children go in src/garden/.')
K.quiz('m', 'What does <code>pub use crate::a::b;</code> do?', ['Copies b', 'Brings b into scope and re-exports it for others', 'Deletes b', 'Makes b private'], 1, 'Re-export.', 'Shortens public paths.')
K.quiz('h', 'Who can see an item marked <code>pub(crate)</code>?', ['Everyone', 'Any code in the same crate, not other crates', 'Only the parent module', 'Only tests'], 1, 'Crate wide.', 'Good for internal helpers.')
K.quiz('h', 'How many library crates can one package have?', ['Any number', 'At most one', 'Exactly two', 'None'], 1, 'One lib.', 'Binaries are unlimited.')
K.quiz('h', 'What is the idiomatic way to call a function from another module?', ['use the full function path', 'use the parent module, then call module::function()', 'glob import everything', 'copy it'], 1, 'Show where it is from.', 'Structs and enums are brought in by full path.')
K.quiz('x', 'What does Cargo.lock do for an application?', ['Encrypts the code', 'Records the exact dependency versions so every build uses the same code', 'Locks the files', 'Lists features'], 1, 'Reproducible builds.', 'cargo update refreshes it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The restaurant tree has crate, front_of_house, hosting, serving and back_of_house. How many modules are there under the crate root?', '4', 'Count the mod lines.', ['front_of_house, hosting, serving.', 'back_of_house.', eq('4 modules')], check=4)
K.calc('e', 'How many path segments are in <code>crate::front_of_house::hosting::add_to_waitlist</code>?', '4', 'Split at ::.', ['crate, front_of_house.', 'hosting, add_to_waitlist.', eq('4 segments')], check=4)
K.calc('m', 'To call crate::front_of_house::hosting::add_to_waitlist from eat_at_restaurant, how many items need pub?', '2', 'Siblings see each other.', ['front_of_house is a sibling, no pub needed.', 'hosting and add_to_waitlist need pub.', eq('2')], check=2)
K.calc('m', 'A version range <code>"0.9"</code> in Cargo.toml accepts which minor version as its highest? Answer the minor number.', '9', 'Caret rules for 0.x.', ['For 0.x versions, the minor acts as the major.', 'So 0.9.0 up to below 0.10.0.', eq('0.9.x only, minor 9')], check=9)
K.calc('h', 'A package has src/main.rs, src/lib.rs and three files in src/bin. How many crates does it have?', '5', 'One per root.', ['1 binary from main.rs and 1 library.', '3 more binaries from src/bin.', eq('5 crates')], check=5)
K.calc('h', 'A dependency says <code>"1.4"</code>. Is 1.9.2 allowed? Answer 1 for yes, 0 for no.', '1', 'Caret range.', ['"1.4" means at least 1.4.0 and below 2.0.0.', '1.9.2 is in that range.', eq('yes')], check=1)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('open', 'e', 'A child can use its parent',
         '<p>Finish <code>shop::counter::hello()</code> so it returns the text from the private function <code>welcome()</code> in its parent module shop, plus ", customer". Use a <code>super::</code> path. welcome stays private: a child module may use private items of its parents.</p>',
         '''
mod shop {
    fn welcome() -> String {
        String::from("hello")
    }

    pub mod counter {
        pub fn hello() -> String {
            todo!()
        }
    }
}

fn greet() -> String {
    shop::counter::hello()
}
''', [('greet()', '"hello, customer"')],
         '''
mod shop {
    fn welcome() -> String {
        String::from("hello")
    }

    pub mod counter {
        pub fn hello() -> String {
            super::welcome() + ", customer"
        }
    }
}

fn greet() -> String {
    shop::counter::hello()
}
''', '<code>super::welcome()</code> returns a String. Add the rest with +.', '<p>Privacy only blocks the outside looking in. counter is inside shop, so it sees shop’s private welcome.</p>')
K.assign('bank', 'm', 'Protect the balance',
         '<p>In module bank, finish <code>Account::open(amount) -&gt; Account</code>, <code>deposit(&amp;mut self, amount)</code> and <code>balance(&amp;self) -&gt; u32</code>. The field balance must stay private, so the test can only change it through deposit. <code>check(a, b)</code> opens with a and deposits b.</p>',
         '''
mod bank {
    pub struct Account {
        balance: u32,
    }

    impl Account {
        pub fn open(amount: u32) -> Account {
            todo!()
        }
        pub fn deposit(&mut self, amount: u32) {
            todo!()
        }
        pub fn balance(&self) -> u32 {
            todo!()
        }
    }
}

fn check(a: u32, b: u32) -> u32 {
    let mut acc = bank::Account::open(a);
    acc.deposit(b);
    acc.balance()
}
''', [('check(100, 50)', '150'), ('check(0, 0)', '0')],
         '''
mod bank {
    pub struct Account {
        balance: u32,
    }

    impl Account {
        pub fn open(amount: u32) -> Account {
            Account { balance: amount }
        }
        pub fn deposit(&mut self, amount: u32) {
            self.balance += amount;
        }
        pub fn balance(&self) -> u32 {
            self.balance
        }
    }
}

fn check(a: u32, b: u32) -> u32 {
    let mut acc = bank::Account::open(a);
    acc.deposit(b);
    acc.balance()
}
''', 'Inside the module you may build Account with braces. Outside you may not.', '<p>A field and a method can share the name balance. The getter pattern keeps the data safe from direct changes.</p>')
K.assign('reexp', 'h', 'Two functions with the same name',
         '<p>Modules rect and circle both have a function called area. Add use lines with <code>as</code> to bring them in as <code>rect_area</code> and <code>circle_area</code>, then finish <code>total(w, h, r)</code> to return the rectangle area plus the circle area. The circle uses 3.0 in place of PI to keep the numbers simple.</p>',
         '''
mod rect {
    pub fn area(w: f64, h: f64) -> f64 {
        w * h
    }
}

mod circle {
    pub fn area(r: f64) -> f64 {
        3.0 * r * r
    }
}

// add two use lines here

fn total(w: f64, h: f64, r: f64) -> f64 {
    todo!()
}
''', [('total(2.0, 3.0, 1.0)', '9.0'), ('total(0.0, 5.0, 2.0)', '12.0')],
         '''
mod rect {
    pub fn area(w: f64, h: f64) -> f64 {
        w * h
    }
}

mod circle {
    pub fn area(r: f64) -> f64 {
        3.0 * r * r
    }
}

use circle::area as circle_area;
use rect::area as rect_area;

fn total(w: f64, h: f64, r: f64) -> f64 {
    rect_area(w, h) + circle_area(r)
}
''', '<code>use rect::area as rect_area;</code> and the same for circle.', '<p>Without as, two use lines bringing in area would clash with error E0252. Writing rect::area and circle::area in full is the other common fix.</p>')

K.must('Crates', 'A package has a Cargo.toml and crates. src/main.rs and src/lib.rs are crate roots.')
K.must('Modules and paths', 'mod groups items. Paths start with crate::, a name, super:: or self::.')
K.must('Privacy', 'Private by default. pub opens one item. Struct fields need their own pub, enum variants do not.')
K.must('use', 'Makes shortcuts. as renames. pub use re-exports. Nested { } and glob * forms exist.')
K.must('Files', '<code>mod x;</code> loads src/x.rs, and its children live in src/x/. pub(crate) and pub(super) limit access.')

T = K.topic(
    slug='rs-modules', topic='rs-modules', step=(1, 'Organising code', 'rs-a1', 'Modules, generics and traits: write code once and reuse it.', 'Intermediate'),
    title='Packages, crates and modules', short='Modules', badge='2.1', minutes=50,
    lead='How Cargo packages hold crates, how mod and paths organise code, why everything is private until pub, how use and pub use shorten paths, and how modules move into files.',
    desc='Rust packages, crates, binary crate, library crate, crate root, Cargo.toml dependencies, Cargo.lock, mod, module tree, paths, crate:: super:: self::, pub, privacy E0603, pub struct fields, pub enum, use, as, pub use re-export, nested paths, glob, module files mod.rs, pub(crate) pub(super)',
    summary='Packages, crates, modules, paths, pub, use and module files.',
    keywords=['module', 'crate', 'pub', 'use', 'Cargo', 'path'],
    recap='<p>A crate is a program or library, modules group its code, and everything is private until marked pub. use makes short names and pub use shapes the public API.</p>',
    added='2026-12-03')
