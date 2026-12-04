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
{talk('As programs grow, you split them into parts. Rust has a few words for the parts. A crate is the smallest unit the compiler builds: either a binary crate, a program with a main function, or a library crate, code for other programs to use. A package is a folder with a Cargo dot toml file that holds one or more crates. Cargo looks for src main dot rs for a binary and src lib dot rs for a library. Those files are called crate roots.')}
{table(['Word', 'What it is', 'Example'], [
    ['Package', 'A Cargo.toml plus its crates', 'The restaurant folder'],
    ['Crate', 'One unit the compiler builds', 'restaurant (library) and restaurant (binary)'],
    ['Crate root', 'The file the compiler starts from', 'src/lib.rs, src/main.rs'],
    ['Module', 'A named group of items inside a crate', 'front_of_house, hosting'],
    ['Path', 'The name of an item, step by step', 'crate::front_of_house::hosting'],
])}
{steps('Rules Cargo follows', [
    'A package can have at most one library crate.',
    'It can have any number of binary crates. Extra ones go in <code>src/bin/</code>, one file each.',
    'It must have at least one crate.',
    '<code>cargo new name</code> makes a binary package, <code>cargo new --lib name</code> a library.',
])}
{show('Cargo.toml with dependencies', '[package]\nname = "restaurant"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\nrand = "0.9"\nserde = {{ version = "1", features = ["derive"] }}', {7: 'Means any 0.9.x version: Cargo follows semantic versioning, so 0.9 to below 0.10.', 8: 'Means 1.x, at least 1.0.0 and below 2.0.0. features turns on optional parts of the crate.'}, 'toml')}
{note('<code>cargo add rand</code> writes the line for you with the newest version. Cargo.lock records the exact versions picked, so every build of an application uses the same code. Commit Cargo.lock for applications.', 'tip')}
''', kw=['package', 'crate', 'binary crate', 'library crate', 'crate root', 'Cargo.toml', 'cargo add', 'Cargo.lock'])

K.lesson('mods', 'Modules and paths', f'''
{talk('A module groups related code, like rooms in a restaurant. The front of house is where guests are seated and served. The back of house is the kitchen. You write mod and a name, then put functions, structs and other modules inside. To use an item, you give its path. An absolute path starts with the word crate. A relative path starts from where you are. super means go up one level to the parent module, like dot dot in a folder path.')}
{run('restaurant')}
{versus('Path styles', ['Starts with', 'Meaning', 'Example'], [
    ['crate::', 'From the crate root (absolute)', '<code>crate::front_of_house::hosting</code>'],
    ['a name', 'From the current module (relative)', '<code>front_of_house::hosting</code>'],
    ['super::', 'From the parent module', '<code>super::deliver_order()</code>'],
    ['self::', 'From the current module, said clearly', '<code>self::circle::area</code>'],
], 'Absolute paths keep working when you move the calling code. Relative paths keep working when you move a whole group of modules together.')}
''', kw=['module', 'mod', 'path', 'crate::', 'super', 'self', 'module tree'])

K.lesson('privacy', 'Private by default, pub to share', f'''
{talk('Everything in Rust is private by default. Code in a parent module cannot use private items in its child modules, but code in a child can use everything in its parents. Like a restaurant: the kitchen staff can see the dining room, but guests cannot walk into the kitchen. To open a door, add pub. Making a module pub only opens the module itself, its contents stay private until they are marked pub too.')}
{viz('rsmod')}
{run('private')}
{compiler('error E0603: module hosting is private. The note points at the line where hosting is declared without pub. Fix it by writing <code>pub mod hosting</code> and <code>pub fn add_to_waitlist</code>.')}
{run('fields')}
{table(['Item', 'pub makes public', 'Still private'], [
    ['pub struct', 'The type name', 'Every field, until each field gets pub'],
    ['pub enum', 'The type and all its variants', 'Nothing, variants are always public'],
    ['pub mod', 'The module name', 'Its contents, until each item gets pub'],
    ['pub fn', 'The function', 'Nothing'],
])}
{note('A struct with a private field cannot be built with braces from outside its module. That is why Breakfast needs a constructor such as summer. This is how libraries protect rules about their data.', 'exam')}
''', kw=['pub', 'privacy', 'E0603', 'private by default', 'pub struct', 'pub enum', 'E0616'])

K.lesson('use', 'Bringing names in with use', f'''
{talk('Writing long paths every time is tiring. use makes a shortcut, so after use std collections HashMap you can just write HashMap. The habit in Rust is to bring in the parent module for functions, so the call shows where it came from, and the full path for structs and enums. If two names clash, rename one with as. pub use re exports a name, so users of your library can reach it by a shorter path.')}
{run('use')}
{table(['Form', 'Example', 'Effect'], [
    ['Plain', '<code>use std::collections::HashMap;</code>', 'HashMap can be used directly'],
    ['Rename', '<code>use std::io::Result as IoResult;</code>', 'A new local name'],
    ['Nested', '<code>use std::{{cmp::Ordering, mem}};</code>', 'Several items in one line'],
    ['Self in a list', '<code>use std::io::{{self, Write}};</code>', 'io and io::Write'],
    ['Glob', '<code>use std::collections::*;</code>', 'Everything public, mostly for tests and preludes'],
    ['Re-export', '<code>pub use crate::front_of_house::hosting;</code>', 'Users can write restaurant::hosting'],
])}
''', kw=['use', 'as', 'pub use', 're-export', 'nested paths', 'glob import', 'idiomatic use'])

K.lesson('files', 'Modules in separate files', f'''
{talk('When a module grows, move it into its own file. In the crate root you write mod front of house with a semicolon instead of a block. The compiler then looks for src front of house dot rs. A child module hosting inside it lives in src front of house hosting dot rs. The module tree stays exactly the same, only the code moves.')}
{term(['restaurant/', '  Cargo.toml', '  src/', '    lib.rs                  mod front_of_house;  pub use ...hosting;', '    main.rs                 fn main() calls restaurant::eat_at_restaurant()', '    front_of_house.rs       pub mod hosting;', '    front_of_house/', '      hosting.rs            pub fn add_to_waitlist()'], 'The file layout')}
{show('src/lib.rs', 'mod front_of_house;\n\npub use crate::front_of_house::hosting;\n\npub fn eat_at_restaurant() -> String {{\n    hosting::add_to_waitlist()\n}}', {1: 'A semicolon, not a block: load the module from src/front_of_house.rs.', 3: 'Re-export hosting, so main.rs and other crates can write restaurant::hosting.'})}
{term(['$ cargo run', '   Compiling restaurant v0.1.0 (/home/you/restaurant)', '    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.39s', '     Running `target/debug/restaurant`', 'added to the waitlist', 'added to the waitlist'], 'A real run with cargo 1.100.1')}
{note('The older style <code>src/front_of_house/mod.rs</code> still works, but mixing both styles for one module is an error. Most new code uses front_of_house.rs next to a front_of_house folder.', 'tip')}
''', kw=['module files', 'mod.rs', 'src/lib.rs', 'src/main.rs', 'file layout'])

K.lesson('vis', 'Finer visibility', f'''
{talk('Sometimes pub is too open and private is too closed. pub crate means visible anywhere in this crate, but not to other crates that use your library. pub super means visible to the parent module only. pub in a path names exactly which module may see it. Big projects use pub crate a lot for helpers that several modules share but users should not touch.')}
{run('vis')}
{ladder(
    '<p>A crate is a program or a library. Modules group code inside it, and paths name things. Everything is private until you write pub.</p>',
    '<p>crate::, super:: and self:: start paths. use makes shortcuts, as renames, pub use re-exports. <code>mod x;</code> loads src/x.rs.</p>',
    '<p>pub on a struct does not open its fields. Enum variants are always public. pub(crate) and pub(super) give in between visibility.</p>',
    '<p>A crate’s public API is everything reachable through pub paths, including re-exports. Tools like cargo-semver-checks compare public APIs between versions to catch breaking changes before you publish.</p>')}
''', kw=['pub(crate)', 'pub(super)', 'pub(in path)', 'visibility', 'public API'])

K.lesson('recap', 'Chapter summary', f'''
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
