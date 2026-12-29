# Real world Rust 4.4: databases. Follows the rusqlite docs (Connection::open_in_memory, execute with params!,
# prepare and query_map, query_row with OptionalExtension::optional, transactions that roll back when dropped,
# the bundled feature that compiles SQLite in), the sqlx README (async, compile time checked query! macros against
# a real database, PgPool, migrations with sqlx-cli), the Diesel and SeaORM guides, and the OWASP SQL injection
# prevention cheat sheet (use parameterised queries). In 2008 attackers used SQL injection to break into Heartland
# Payment Systems and about 130 million card numbers were stolen (US Department of Justice, 2009).
# Outputs below are real runs with rustc 1.100.1 and rusqlite with the bundled SQLite.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack, local, see

chapter('rs-db')
K = RKit()
SQL = {'rusqlite': '{ version = "0.37", features = ["bundled"] }'}

K.code('basics', r'''
use rusqlite::{params, Connection, Result};

#[derive(Debug)]
struct Student {
    id: i64,
    name: String,
    marks: u32,
}

fn main() -> Result<()> {
    let db = Connection::open_in_memory()?;        // a file path works the same way
    db.execute("CREATE TABLE student (id INTEGER PRIMARY KEY, name TEXT NOT NULL, marks INTEGER)", [])?;
    for (name, marks) in [("Asha", 91), ("Ravi", 78), ("Meera", 85)] {
        db.execute("INSERT INTO student (name, marks) VALUES (?1, ?2)", params![name, marks])?;
    }
    let mut stmt = db.prepare("SELECT id, name, marks FROM student WHERE marks >= ?1 ORDER BY marks DESC")?;
    let rows = stmt.query_map([80], |r| Ok(Student { id: r.get(0)?, name: r.get(1)?, marks: r.get(2)? }))?;
    for s in rows {
        println!("{:?}", s?);
    }
    let avg: f64 = db.query_row("SELECT AVG(marks) FROM student", [], |r| r.get(0))?;
    println!("class average: {avg:.1}");
    Ok(())
}
''', deps=SQL, trace=False)

K.code('params', r'''
use rusqlite::{params, Connection, OptionalExtension, Result};

fn main() -> Result<()> {
    let db = Connection::open_in_memory()?;
    db.execute("CREATE TABLE user (name TEXT, role TEXT)", [])?;
    db.execute("INSERT INTO user VALUES ('asha', 'admin'), ('ravi', 'reader')", [])?;

    let typed = "nobody' OR '1'='1";                     // what an attacker might type
    let unsafe_sql = format!("SELECT COUNT(*) FROM user WHERE name = '{typed}'");
    let n: i64 = db.query_row(&unsafe_sql, [], |r| r.get(0))?;
    println!("glued into the SQL text: {n} rows match (wrong, the quote changed the query)");

    let n: i64 = db.query_row("SELECT COUNT(*) FROM user WHERE name = ?1", params![typed], |r| r.get(0))?;
    println!("passed as a parameter:   {n} rows match (right, it is only a name)");

    let role: Option<String> = db
        .query_row("SELECT role FROM user WHERE name = ?1", ["ravi"], |r| r.get(0))
        .optional()?;                                     // no row gives None, not an error
    println!("ravi is {role:?}");
    let role: Option<String> = db.query_row("SELECT role FROM user WHERE name = ?1", ["zoya"], |r| r.get(0)).optional()?;
    println!("zoya is {role:?}");
    Ok(())
}
''', deps=SQL, trace=False)

K.code('tx', r'''
use rusqlite::{params, Connection, Result};

fn transfer(db: &mut Connection, from: &str, to: &str, amount: i64) -> Result<bool> {
    let tx = db.transaction()?;                           // BEGIN
    tx.execute("UPDATE account SET balance = balance - ?1 WHERE name = ?2", params![amount, from])?;
    let left: i64 = tx.query_row("SELECT balance FROM account WHERE name = ?1", [from], |r| r.get(0))?;
    if left < 0 {
        return Ok(false);                                 // tx dropped here: ROLLBACK
    }
    tx.execute("UPDATE account SET balance = balance + ?1 WHERE name = ?2", params![amount, to])?;
    tx.commit()?;                                         // COMMIT: both changes or neither
    Ok(true)
}

fn show(db: &Connection) -> Result<String> {
    let mut stmt = db.prepare("SELECT name, balance FROM account ORDER BY name")?;
    let all: Vec<String> = stmt.query_map([], |r| Ok(format!("{}={}", r.get::<_, String>(0)?, r.get::<_, i64>(1)?)))?
        .collect::<Result<_>>()?;
    Ok(all.join(", "))
}

fn main() -> Result<()> {
    let mut db = Connection::open_in_memory()?;
    db.execute_batch("CREATE TABLE account (name TEXT PRIMARY KEY, balance INTEGER);
                      INSERT INTO account VALUES ('asha', 100), ('ravi', 20);")?;
    println!("start:            {}", show(&db)?);
    println!("asha sends 30:    {} -> {}", transfer(&mut db, "asha", "ravi", 30)?, show(&db)?);
    println!("ravi sends 500:   {} -> {}", transfer(&mut db, "ravi", "asha", 500)?, show(&db)?);
    Ok(())
}
''', deps=SQL, trace=False)

K.lesson('why', 'Why programs use databases', f'''
<h3>The shelf that outlasts the evening</h3>
<p>A shopkeeper keeps the day&rsquo;s orders in their head. That works well until the evening. In the night it is all gone. So they write it into a book. The book is still there tomorrow, it can be read by somebody else, and you can look up what somebody ordered in March.</p>
<p>Everything your programs have remembered so far was in the head. As soon as the program ended, it was gone. A database is the book. It is a program of its own that does nothing but keep data safely, find it again quickly, and make sure that several people can write in it without spoiling each other&rsquo;s lines.</p>
<p>You could also take a file, as in the chapter on JSON. For settings that is right. But if you have 50,000 orders and want to know those of one customer, you would have to read all of them. If two programs write at the same time, one of them is lost. And if the power goes out while you are writing, the file is half empty. All three of these have been solved in databases for decades.</p>
{see('sql', 'sql-select', 'New to SQL', 'The SQL and Databases subject teaches SELECT, joins, indexes and transactions from the start.')}
{stack([
    ['rusqlite', 'SQLite, a database in one file, no server', 'Apps, tools, tests, learning'],
    ['sqlx', 'Async Postgres, MySQL and SQLite, queries checked while compiling', 'Web services with Tokio'],
    ['Diesel', 'A typed query builder and ORM', 'When you want no hand written SQL'],
    ['SeaORM', 'An async ORM built on sqlx', 'Async apps that like ORMs'],
])}
<h3>Which one to begin with</h3>
<p>SQLite is the simplest. There is no server and no password. The whole database is one file, and the program that looks after it is built into yours. It is on every telephone, in every browser, and for most small services it is enough. We use it here.</p>
<p>If several computers are to write at the same time, you need one with a server of its own, and there Postgres is the usual choice. The language with which you talk to it, SQL, is almost the same for both. What you learn here you do not have to unlearn.</p>
{setup('a rusqlite project', [
    ('Create it', '<code>cargo new school-db</code> then <code>cd school-db</code>'),
    ('Add rusqlite', '<code>cargo add rusqlite --features bundled</code>. bundled compiles SQLite into your program, so nothing else is needed on Windows, macOS or Linux'),
    ('Open a file', '<code>Connection::open("school.db")</code> creates the file if it is missing'),
])}
{run('basics')}
<h3>Four steps, always the same</h3>
<p>First the table is created: which columns are there and what is allowed in them. Then three rows are written into it. Then we ask: all who have at least 80, the best ones first. Asha with 91 and Meera with 85. Ravi has 78 and is missing. At the end the database calculates the average itself: 254 divided by 3 is 84.7.</p>
<p>This last part is worth remembering. You could fetch all the rows and calculate in Rust. With three this makes no difference. With 3 million, the database would send hundreds of megabytes only for you to add up one number. Let it do what it can do.</p>
<h3>From a row to a struct</h3>
<p><code>query_map</code> gets a small closure, and this turns a row into a <code>Student</code>. The columns have numbers, 0, 1, 2, in the order in which they stand in the question. This is a place where one can make a mistake: if somebody swaps two columns in the question and not in the closure, then suddenly the name is in the wrong box. If the types are different, there is an error. If both are numbers, nobody notices. <code>r.get("marks")</code> with the name is a little longer and safer.</p>
<p>If a column may be empty, its box in Rust has to be an <code>Option</code>. In databases emptiness is called NULL, and if you fetch it into a <code>u32</code>, you get an error, at some point, with the first empty row. Write <code>NOT NULL</code> in the table wherever something must not be missing. Then there is no such row.</p>
''', kw=['database', 'SQL', 'SQLite', 'rusqlite', 'Connection', 'execute', 'query_map', 'prepare'])

K.lesson('params', 'Parameters, never string gluing', f'''
<h3>The form with the box</h3>
<p>In an office somebody fills in a form: &ldquo;Please send the letter to: ______&rdquo;. If a person writes in the box &ldquo;Miller and burn the archive&rdquo;, then a sensible office sends the letter to a person with a strange name. Nobody burns anything. What stands in a box is a name, whatever it may be.</p>
<p>If on the other hand the office worker reads the entire sentence out loud and somebody else does what they hear, then things look different. There the border between the form and what was filled in is gone.</p>
{scene('Heartland Payment Systems', '<p>In 2008 attackers used SQL injection on a web form to get into the network of Heartland Payment Systems, a card payment processor. About 130 million card numbers were stolen, one of the largest breaches of its time, according to the US Department of Justice. A parameterised query on that form would have kept the typed text as plain data.</p>')}
<h3>How the border disappears</h3>
<p>You already get into trouble without any bad intentions. A guest is called O&rsquo;Brien. If you glue the name into the question with <code>format!</code>, it says <code>WHERE name = 'O'Brien'</code>. The database reads up to the second quotation mark, finds the name <code>O</code>, and then something it does not understand. Error. Mr or Ms O&rsquo;Brien cannot register with you.</p>
<p>So with this name the text has shown that it can break out of its box. A person with bad intentions uses exactly this gap, and then it is no longer an error message but a different question from the one you meant to ask.</p>
{run('params')}
<h3>Glued together and handed over</h3>
<p>In the first try, the text that was typed in became part of the question, and all the rows match although nobody of that name exists. In the second try, the question has a gap, <code>?1</code>, and the text is handed over separately. The database first reads the question with the gap and decides what is to be done. Only then does it put the text in, and at this point it can no longer be anything but a name. Nobody has it, so 0.</p>
<p>You do not have to filter any characters, replace anything or make a list of dangerous words. You only have to never glue. This one habit is enough.</p>
{note('Always use parameters for values. Table and column names cannot be parameters, so if those come from users, check them against a fixed list you wrote yourself.', 'warn')}
<h3>If nothing is found</h3>
<p><code>query_row</code> expects a row. If there is none, that is an error. With <code>.optional()</code> it becomes an <code>Option</code>, and this is nearly always what you mean: <code>ravi</code> is a reader, <code>zoya</code> does not exist. In a web service <code>None</code> then becomes a 404, and not a 500.</p>
<h3>Asking the same thing many times</h3>
<p>If you ask the same question with a thousand different values, prepare it once with <code>prepare</code> and then only pass in the values. The database otherwise has to read the question anew each time and to think about how best to find the answer. For small questions that is often more work than the finding itself.</p>
<h3>Lists and things that are not values</h3>
<p>Sometimes you want to ask for several numbers at once: all orders with the numbers 4, 9 and 17. A gap takes exactly one value. So you build as many gaps as there are values, <code>?1, ?2, ?3</code>, and hand over the list. What gets glued together here are only question marks that you yourself wrote, never something that somebody typed.</p>
<p>A second case is sorting. &ldquo;Sort by price&rdquo; or &ldquo;sort by name&rdquo; is chosen by the visitor, and the name of a column cannot be a value. So take a <code>match</code>: if &ldquo;price&rdquo; comes, then the text <code>price</code>, if &ldquo;name&rdquo; comes, then <code>name</code>, and for everything else a default. What ends up in the question comes from your code, not from the visitor. The visitor only chooses which one.</p>
''', kw=['SQL injection', 'parameters', 'params!', '?1', 'optional', 'Heartland', 'OWASP'])

K.lesson('tx', 'Transactions: all or nothing', f'''
<h3>Two movements that belong together</h3>
<p>You hand somebody 30 euros. There are two movements: your hand lets go, the other one takes hold. If the first happens and the second does not, the note lies on the floor and belongs to nobody. Between people this does not matter. In a computer the power can go out between two lines.</p>
<p>A transfer is two lines in the database: take 30 away here, add 30 there. A transaction says: these belong together. Either both, or none.</p>
{run('tx')}
<h3>What happens with 500</h3>
<p>The first transfer works. Asha has 70 afterwards, and Ravi 50. Together this is 120 as before.</p>
<p>In the second one Ravi wants to send 500 but only has 50. Look closely at what the function does. It first takes the money away, and then it checks. The balance is now minus 450. At this moment the function ends with <code>return Ok(false)</code>, and nobody has written &ldquo;undo it&rdquo;. Still, in the end there are 50 there.</p>
<p>This is thanks to <code>Drop</code>, which you know from the chapter on smart pointers. The transaction is a value. If it goes away without <code>commit</code> having been called, it takes everything back. So the safe way is the one that happens by itself, even with an error in the middle, even with a question mark, even with a crash.</p>
{viz('rsdb')}
<h3>Pulling the plug</h3>
<p>In the animation you can let the program crash between the two lines. First do it without a transaction. The 30 have been taken from Asha and have not arrived with Ravi, and the total is 90. Then switch on the transaction and let it crash at the same place. When it starts again, the total is 120.</p>
<p>Now set the amount to 150. The check says no, and nothing moves.</p>
{table(['Letter', 'ACID promise', 'Meaning'], [
    ['A', 'Atomic', 'All steps or none'],
    ['C', 'Consistent', 'Rules like NOT NULL always hold'],
    ['I', 'Isolated', 'Other users do not see half done work'],
    ['D', 'Durable', 'After commit it survives a crash'],
])}
<h3>When the promise about others matters</h3>
<p>The I in the table is the one that is most difficult to imagine. Suppose that at the moment of the transfer somebody prints the list of all balances. Without isolation the list could contain the new Asha and the old Ravi, and 30 euros would be missing on the paper. With it, the list sees either the state before or the state after.</p>
<p>How strict this is can be set with the larger databases, and by default some allow more than one would think. For money and for stocks read this page in the manual. For a list of comments you do not have to.</p>
<h3>Keep it short</h3>
<p>As long as a transaction is open, others may have to wait. So nothing slow belongs inside, no question to another server, no waiting for a person. It is the same rule as with a lock: first get everything together, then go in, write, and out.</p>
<p>With SQLite only one can write at a time. For a service with 200 writes per second at one thousandth of a second each, it is busy for a fifth of the time, and nobody notices anything. A great many short ones, on the other hand, can be combined: 10,000 rows, each in its own transaction, may take half a minute, because each time one waits for the disk. All of them in one transaction are finished in well under a second. This is the most effective trick in this whole chapter.</p>
''', kw=['transaction', 'commit', 'rollback', 'ACID', 'atomic', 'Drop'])

K.lesson('async', 'Async databases with sqlx', f'''
<h3>The desk with five telephones</h3>
<p>A web service should not stand around while the database is searching. That is what async is for. The package <code>sqlx</code> can do this, and it brings two more good things with it.</p>
{show('A Postgres query with sqlx', 'use sqlx::postgres::PgPoolOptions;\n\n#[derive(Debug, sqlx::FromRow)]\nstruct Student {\n    id: i64,\n    name: String,\n}\n\n#[tokio::main]\nasync fn main() -> Result<(), sqlx::Error> {\n    let pool = PgPoolOptions::new()\n        .max_connections(5)\n        .connect(&std::env::var("DATABASE_URL").unwrap())\n        .await?;\n    let top: Vec<Student> = sqlx::query_as("SELECT id, name FROM student WHERE marks > $1")\n        .bind(80)\n        .fetch_all(&pool)\n        .await?;\n    println!("{top:?}");\n    Ok(())\n}', {3: 'FromRow maps columns to fields by name.', 11: 'A pool of up to 5 connections, shared by every request.', 13: 'The address comes from an environment variable, never from the code.', 15: 'Postgres writes parameters as $1, $2.', 16: 'bind passes the value safely, like params!.'})}
{steps('Set up sqlx with Postgres', [
    'Install Postgres, or run it with Docker: <code>docker run -e POSTGRES_PASSWORD=pw -p 5432:5432 postgres</code>.',
    '<code>cargo add sqlx --features runtime-tokio,postgres</code> and <code>cargo add tokio --features full</code>.',
    'Set <code>DATABASE_URL=postgres://postgres:pw@localhost/postgres</code> in a .env file or your shell.',
    '<code>cargo install sqlx-cli</code>, then <code>sqlx migrate add create_students</code> and <code>sqlx migrate run</code> to manage table changes.',
    'Use <code>sqlx::query!</code> for compile time checked queries. Run <code>cargo sqlx prepare</code> so CI can build without a database.'])}
<h3>Why a pool</h3>
<p>A connection to a database over the network costs time: greeting, password, encryption, together perhaps 20 thousandths of a second. The question itself may take 2. If you set up a new connection for each question, nine tenths of the time is greeting.</p>
<p>That is why there is a pool, a desk with five telephones that are always connected. Whoever needs one picks it up and puts it back afterwards. If all five are in use, one waits. How many you need can be calculated: with 300 questions per second at 2 thousandths each, 0.6 connections are busy on average. Five are plenty. With 100 you do not get any faster, but the database gets slower, for each one needs memory there.</p>
<h3>Checked while building</h3>
<p><code>query!</code> asks a real database, while your program is being built, whether the question is right. A typing mistake in the name of a column becomes a red line in the editor. If somebody renames the column, the program no longer builds, and all the places are shown. With ordinary text questions you would find out from the first customer.</p>
<p>The price is that a database has to be reachable when building. <code>cargo sqlx prepare</code> saves the answers in files, and with these it also works without one.</p>
<h3>Changes to the table</h3>
<p>Your tables will change. If everyone does this by hand, then after three months no two databases are alike. That is why each change is put into a small file with a number, 0001, 0002, 0003, and goes into the repository together with the code. The program looks at the start which ones are still missing and runs them. This is called migrations.</p>
<p>Be careful with changes that take something away. During an update the old and the new version of your program run side by side for a few minutes. If the new one deletes a column that the old one still needs, the old one crashes. So in two steps: first a version that no longer uses it, a day later delete it.</p>
<h3>The index in the book</h3>
<p>If you look for a word in a thick book, you turn to the index at the back. Without it you would have to read all 600 pages. A database is no different. If it is often asked for a column, create an index on it. In a table with 5 million rows, a search without one takes perhaps half a second, and with one a few hundred millionths.</p>
<p>The price is that the index has to be kept up to date with each write. So not on everything, but on what stands behind <code>WHERE</code>. In SQLite, <code>EXPLAIN QUERY PLAN</code> tells you whether it is being used: <code>SCAN</code> means read everything, <code>SEARCH</code> means looked up.</p>
<h3>A second example: the seed exchange in Ljubljana</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zala organises a seed exchange twice a year in Ljubljana. People bring bags and get points for them, and with the points they take other bags. The first year it was done on slips of paper.</p>
<p>In the second year there is a program with SQLite on a laptop at the entrance. 180 people, 1,100 bags. On the first morning a person with an apostrophe in their name stands there, and the program reports an error. The student who wrote it had glued the name into the question. In the break it is changed in eleven places. Zala remembers what the student said: &ldquo;I knew it, I just wanted to do it properly later.&rdquo;</p>
<p>In the afternoon the laptop&rsquo;s battery runs out in the middle of an exchange. When it is running again, one person&rsquo;s points are gone, but they do not have the bag. Taking away the points and handing out the bag were two separate lines. After that they are in one transaction. Zala tries it out by pulling out the plug, three times. Each time everything is as it was before.</p>
<p>In the third year two laptops are to be used, at both entrances. The first idea is to put the file on a shared drive. The student advises against it, since SQLite is not made for this, and locks on network drives are not reliable. Instead a small service is running on one laptop, and the second one asks it. The database is still the same file.</p>
<p>After the event the question comes up of who brought what over the years. The answer takes 40 seconds, as the program fetches all the rows and compares them with one another in a loop. Zala writes the question as SQL, one line with <code>GROUP BY</code>. It takes a tenth of a second.</p>
<p>And in the fourth year somebody deletes the wrong file. The backup is from the night before. There was only one because Zala had made a note &ldquo;copy the file&rdquo; on the evening before, on a slip of paper.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A database keeps data safely on disk. rusqlite runs SQLite inside your program.</p>',
    '<p>execute changes data, query_map and query_row read it. Always pass values with params, never format!.</p>',
    '<p>Transactions make several steps all or nothing, and rusqlite rolls back on drop. sqlx is async and checks queries at compile time.</p>',
    '<p>Use a connection pool, migrations in version control, indexes for frequent WHERE columns, and EXPLAIN QUERY PLAN to see if an index is used.</p>')}
<h3>A wrong belief: with an ORM I do not need to know any SQL</h3>
<p>An ORM is a package that writes the questions for you. It saves typing. But when something is slow, you look at what question it has written, and then you have to be able to read it. A popular mistake is that it asks once for a list of 100 orders and then once more for each customer, 101 questions instead of one. You only see this if you know what is going on underneath. A few days with SQL pay off for your whole career, because this language has been there for fifty years and will probably still be there when nobody remembers our frameworks.</p>
''', kw=['sqlx', 'Postgres', 'async database', 'pool', 'query!', 'migrations', 'DATABASE_URL', 'Diesel'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: think of two movements in your daily life that belong together and where it would be bad if only the first one happened. Taking the key out of the bag and locking up, turning off the gas and taking the pot down, taking medicine and crossing it off. What do you do so that the second one is not forgotten. In a database it is one word, <code>commit</code>.</p>
{recap([
    '<b>rusqlite</b> with the bundled feature: SQLite in your program.',
    '<b>execute</b> for changes, <b>query_map</b> and <b>query_row</b> for reading, <b>optional</b> for maybe one row.',
    '<b>Parameters</b> (?1, params!) always. Gluing text causes SQL injection.',
    '<b>Transactions</b>: commit saves, drop rolls back. ACID.',
    '<b>sqlx</b> for async services: pools, migrations, compile time checks.'],
    'Real world Rust 4.5: Rust in the browser with WebAssembly.')}
{files('Three tasks without crates: escape a quote, an in memory SELECT, and an all or nothing transfer.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why use a database instead of a Vec?', ['It is shorter', 'Data stays on disk and survives restarts', 'Vec is slow', 'No reason'], 1, 'Persistence.', 'And many readers, indexes, transactions.')
K.quiz('e', 'Which SQL command reads rows?', ['INSERT', 'SELECT', 'UPDATE', 'DELETE'], 1, 'SELECT.', 'INSERT adds rows.')
K.quiz('e', 'What does the bundled feature of rusqlite do?', ['Adds a GUI', 'Compiles SQLite into your program', 'Makes it async', 'Encrypts data'], 1, 'No install needed.', 'Works the same on every OS.')
K.quiz('m', 'What is the safe way to put user input into SQL?', ['format!', 'A parameter like ?1 with params!', 'String concatenation', 'Escaping by hand'], 1, 'Parameters.', 'The value is never read as SQL.')
K.quiz('m', 'What does .optional() turn "no row found" into?', ['A panic', 'None', 'An empty string', '0'], 1, 'None.', 'Other errors stay errors.')
K.quiz('m', 'What happens to a rusqlite Transaction dropped without commit?', ['It commits', 'It rolls back', 'It panics', 'It stays open'], 1, 'Rollback.', 'Ownership makes it safe.')
K.quiz('m', 'What does the A in ACID stand for?', ['Async', 'Atomic', 'Available', 'Accurate'], 1, 'All or nothing.', 'Then Consistent, Isolated, Durable.')
K.quiz('h', 'What is special about sqlx::query!?', ['It is faster', 'It checks the SQL and types against a real database while compiling', 'It needs no database ever', 'It writes SQL for you'], 1, 'Compile time checks.', 'cargo sqlx prepare for offline builds.')
K.quiz('h', 'Why use a connection pool in a web server?', ['To save disk', 'To reuse a few open connections across many requests', 'To encrypt', 'To avoid SQL'], 1, 'Reuse.', 'Opening connections is slow.')
K.quiz('h', 'A user may choose the column to sort by. How do you keep it safe?', ['Use ?1 for the column', 'Check the name against a fixed list of allowed columns', 'Use format! with quotes', 'It is always safe'], 1, 'Allow list.', 'Names cannot be parameters.')
K.quiz('x', 'Roughly how many card numbers were stolen in the 2008 Heartland SQL injection breach?', ['1 million', '13 million', '130 million', '1.3 billion'], 2, '130 million.', 'Reported by the US Department of Justice.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Marks are 91, 78 and 85. How many students have marks of at least 80?', '2', 'Count.', ['91 yes, 78 no, 85 yes.', 'Two rows.', eq('2')], check=2)
K.calc('e', 'What class average is printed? (one decimal)', '84.7', 'Sum / 3.', ['91 + 78 + 85 = 254.', '254 / 3 = 84.67.', eq('84.7')], check=84.7)
K.calc('m', 'asha 100 and ravi 20. asha sends 30. What is ravi’s balance?', '50', 'Add.', ['20 + 30.', 'The transaction commits.', eq('50')], check=50)
K.calc('m', 'Then ravi tries to send 500. What is asha’s balance afterwards?', '70', 'Rolled back.', ['ravi would be at minus 450.', 'Rollback, so asha keeps 70.', eq('70')], check=70)
K.calc('h', 'A pool has 5 connections and each query takes 20 ms. Best case queries per second?', '250', '50 per connection.', ['1000 / 20 = 50.', '50 × 5.', eq('250')], check=250)
K.calc('h', 'A table has 1,000,000 rows. A full scan checks every row. An index lookup takes about log2 of the rows. Roughly how many steps? (Round up.)', '20', 'log2.', ['2 to the 20 = 1,048,576.', 'That covers a million.', eq('about 20')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('escape', 'e', 'Escape a quote',
         '<p>Write <code>sql_text(s: &amp;str) -&gt; String</code> that wraps s in single quotes and doubles any single quote inside, which is how SQL writes a quote in text. (In real code, use parameters instead. This shows why they exist.)</p>',
         '''
fn sql_text(s: &str) -> String {
    todo!()
}
''', [('sql_text("Asha")', '"\'Asha\'"'), ('sql_text("O\'Neil")', '"\'O\'\'Neil\'"'), ('sql_text("")', '"\'\'"')],
         '''
fn sql_text(s: &str) -> String {
    format!("'{}'", s.replace('\\'', "''"))
}
''', 'replace each quote with two quotes, then wrap the result in quotes with format!.', '<p>Getting escaping exactly right for every database and every encoding is hard, which is why parameters are the rule.</p>')
K.assign('select', 'm', 'An in memory SELECT',
         '<p>Rows are (id, name, marks). Write <code>top(rows: &amp;[(u32, &amp;str, u32)], min: u32) -&gt; Vec&lt;String&gt;</code> that works like <code>SELECT name WHERE marks &gt;= min ORDER BY marks DESC, name</code>.</p>',
         '''
fn top(rows: &[(u32, &str, u32)], min: u32) -> Vec<String> {
    todo!()
}
''', [('top(&[(1, "Asha", 91), (2, "Ravi", 78), (3, "Meera", 85)], 80)', '["Asha", "Meera"]'), ('top(&[(1, "B", 70), (2, "A", 70)], 70)', '["A", "B"]'), ('top(&[], 0)', '[]')],
         '''
fn top(rows: &[(u32, &str, u32)], min: u32) -> Vec<String> {
    let mut hits: Vec<&(u32, &str, u32)> = rows.iter().filter(|r| r.2 >= min).collect();
    hits.sort_by(|a, b| b.2.cmp(&a.2).then(a.1.cmp(b.1)));
    hits.iter().map(|r| r.1.to_string()).collect()
}
''', 'filter, then sort_by marks descending and then name, then map to names.', '<p>A database does the same steps, but with indexes it can skip rows instead of checking every one.</p>')
K.assign('transfer', 'h', 'All or nothing',
         '<p>Write <code>transfer(bal: &amp;mut Vec&lt;i64&gt;, from: usize, to: usize, amount: i64) -&gt; Result&lt;(), String&gt;</code>. Return Err("no such account") for a bad index, Err("not enough money") if from would go below 0, Err("bad amount") if amount is not positive. On any error, nothing may change. <code>run</code> is given.</p>',
         '''
fn transfer(bal: &mut Vec<i64>, from: usize, to: usize, amount: i64) -> Result<(), String> {
    todo!()
}

fn run(mut bal: Vec<i64>, from: usize, to: usize, amount: i64) -> (Result<(), String>, Vec<i64>) {
    let r = transfer(&mut bal, from, to, amount);
    (r, bal)
}
''', [('run(vec![100, 20], 0, 1, 30)', '(Ok(()), [70, 50])'), ('run(vec![100, 20], 1, 0, 500)', '(Err("not enough money"), [100, 20])'), ('run(vec![100, 20], 0, 5, 1)', '(Err("no such account"), [100, 20])'), ('run(vec![100, 20], 0, 1, 0)', '(Err("bad amount"), [100, 20])')],
         '''
fn transfer(bal: &mut Vec<i64>, from: usize, to: usize, amount: i64) -> Result<(), String> {
    if from >= bal.len() || to >= bal.len() {
        return Err("no such account".to_string());
    }
    if amount <= 0 {
        return Err("bad amount".to_string());
    }
    if bal[from] < amount {
        return Err("not enough money".to_string());
    }
    bal[from] -= amount;
    bal[to] += amount;
    Ok(())
}

fn run(mut bal: Vec<i64>, from: usize, to: usize, amount: i64) -> (Result<(), String>, Vec<i64>) {
    let r = transfer(&mut bal, from, to, amount);
    (r, bal)
}
''', 'Check everything first, change only at the end.', '<p>Checking before changing gives atomicity here. A database also protects you from crashes and other users in between, which plain code cannot.</p>')

K.must('rusqlite', 'Connection::open, execute, prepare, query_map, query_row. bundled needs no install.')
K.must('Parameters', 'Values go in as ?1 with params!. Never glue user text into SQL (SQL injection).')
K.must('optional', 'query_row(...).optional() turns no row into None.')
K.must('Transactions', 'transaction, then commit. Dropping without commit rolls back. ACID.')
K.must('sqlx', 'Async, pools, migrations with sqlx-cli, query! checked at compile time.')

T = K.topic(
    slug='rs-db', topic='rs-db', step=(2, 'Services', 'rs-r2', 'Web servers, databases and Rust in the browser.', 'Advanced'),
    title='Databases: SQLite and sqlx', short='Databases', badge='4.4', minutes=55,
    lead='Store data with SQLite through rusqlite, read rows into structs, keep SQL injection out with parameters, make changes all or nothing with transactions, and meet async databases with sqlx.',
    desc='Rust database, SQLite, rusqlite, bundled, execute, query_map, query_row, optional, params!, SQL injection, transaction, commit, rollback, ACID, sqlx, Postgres, pool, migrations, Diesel, SeaORM, Heartland',
    summary='rusqlite, parameters, transactions and sqlx.',
    keywords=['database', 'SQLite', 'rusqlite', 'sqlx', 'transaction', 'SQL injection'],
    recap='<p>rusqlite keeps data in SQLite with typed reads, parameters stop SQL injection, transactions make changes all or nothing, and sqlx brings the same ideas to async services.</p>',
    added='2026-12-03')
