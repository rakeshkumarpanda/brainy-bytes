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
{talk('A Vec lives in memory and disappears when the program stops. A database keeps data safely on disk, lets many programs read it at once, finds things fast with indexes, and makes sure a half finished change never leaves a mess. You talk to most databases in SQL, a language of commands like SELECT and INSERT. Rust has excellent libraries for all the popular ones.')}
{see('sql', 'sql-select', 'New to SQL', 'The SQL and Databases subject teaches SELECT, joins, indexes and transactions from the start.')}
{stack([
    ['rusqlite', 'SQLite, a database in one file, no server', 'Apps, tools, tests, learning'],
    ['sqlx', 'Async Postgres, MySQL and SQLite, queries checked while compiling', 'Web services with Tokio'],
    ['Diesel', 'A typed query builder and ORM', 'When you want no hand written SQL'],
    ['SeaORM', 'An async ORM built on sqlx', 'Async apps that like ORMs'],
])}
{setup('a rusqlite project', [
    ('Create it', '<code>cargo new school-db</code> then <code>cd school-db</code>'),
    ('Add rusqlite', '<code>cargo add rusqlite --features bundled</code>. bundled compiles SQLite into your program, so nothing else is needed on Windows, macOS or Linux'),
    ('Open a file', '<code>Connection::open("school.db")</code> creates the file if it is missing'),
])}
{run('basics')}
''', kw=['database', 'SQL', 'SQLite', 'rusqlite', 'Connection', 'execute', 'query_map', 'prepare'])

K.lesson('params', 'Parameters, never string gluing', f'''
{talk('The most important database rule: never build SQL by gluing user text into it with format. If the text contains a quote, it can change the meaning of your query. This is called SQL injection and it is one of the most common security holes on the web. Instead, write ?1 in the SQL and pass the value separately. The database then treats it purely as data, whatever characters it contains.')}
{scene('Heartland Payment Systems', '<p>In 2008 attackers used SQL injection on a web form to get into the network of Heartland Payment Systems, a card payment processor. About 130 million card numbers were stolen, one of the largest breaches of its time, according to the US Department of Justice. A parameterised query on that form would have kept the typed text as plain data.</p>')}
{run('params')}
{note('Always use parameters for values. Table and column names cannot be parameters, so if those come from users, check them against a fixed list you wrote yourself.', 'warn')}
''', kw=['SQL injection', 'parameters', 'params!', '?1', 'optional', 'Heartland', 'OWASP'])

K.lesson('tx', 'Transactions: all or nothing', f'''
{talk('Moving money takes two steps: take it from one account, add it to another. If the program crashes in the middle, money vanishes. A transaction groups steps so they happen completely or not at all. In rusqlite, transaction starts one, commit saves it, and if the transaction value is dropped without commit, everything rolls back automatically. That is Rust’s ownership working for you again.')}
{run('tx')}
{viz('rsdb')}
{table(['Letter', 'ACID promise', 'Meaning'], [
    ['A', 'Atomic', 'All steps or none'],
    ['C', 'Consistent', 'Rules like NOT NULL always hold'],
    ['I', 'Isolated', 'Other users do not see half done work'],
    ['D', 'Durable', 'After commit it survives a crash'],
])}
''', kw=['transaction', 'commit', 'rollback', 'ACID', 'atomic', 'Drop'])

K.lesson('async', 'Async databases with sqlx', f'''
{talk('A web server should not block a thread while it waits for the database. sqlx is async, works with Tokio, and talks to Postgres, MySQL and SQLite. Its query macro is special: while compiling, it connects to your development database and checks the SQL and the types. A misspelled column becomes a compile error. A pool keeps a few connections open and shares them between requests.')}
{show('A Postgres query with sqlx', 'use sqlx::postgres::PgPoolOptions;\n\n#[derive(Debug, sqlx::FromRow)]\nstruct Student {\n    id: i64,\n    name: String,\n}\n\n#[tokio::main]\nasync fn main() -> Result<(), sqlx::Error> {\n    let pool = PgPoolOptions::new()\n        .max_connections(5)\n        .connect(&std::env::var("DATABASE_URL").unwrap())\n        .await?;\n    let top: Vec<Student> = sqlx::query_as("SELECT id, name FROM student WHERE marks > $1")\n        .bind(80)\n        .fetch_all(&pool)\n        .await?;\n    println!("{top:?}");\n    Ok(())\n}', {3: 'FromRow maps columns to fields by name.', 11: 'A pool of up to 5 connections, shared by every request.', 13: 'The address comes from an environment variable, never from the code.', 15: 'Postgres writes parameters as $1, $2.', 16: 'bind passes the value safely, like params!.'})}
{steps('Set up sqlx with Postgres', [
    'Install Postgres, or run it with Docker: <code>docker run -e POSTGRES_PASSWORD=pw -p 5432:5432 postgres</code>.',
    '<code>cargo add sqlx --features runtime-tokio,postgres</code> and <code>cargo add tokio --features full</code>.',
    'Set <code>DATABASE_URL=postgres://postgres:pw@localhost/postgres</code> in a .env file or your shell.',
    '<code>cargo install sqlx-cli</code>, then <code>sqlx migrate add create_students</code> and <code>sqlx migrate run</code> to manage table changes.',
    'Use <code>sqlx::query!</code> for compile time checked queries. Run <code>cargo sqlx prepare</code> so CI can build without a database.'])}
{ladder(
    '<p>A database keeps data safely on disk. rusqlite runs SQLite inside your program.</p>',
    '<p>execute changes data, query_map and query_row read it. Always pass values with params, never format!.</p>',
    '<p>Transactions make several steps all or nothing, and rusqlite rolls back on drop. sqlx is async and checks queries at compile time.</p>',
    '<p>Use a connection pool, migrations in version control, indexes for frequent WHERE columns, and EXPLAIN QUERY PLAN to see if an index is used.</p>')}
''', kw=['sqlx', 'Postgres', 'async database', 'pool', 'query!', 'migrations', 'DATABASE_URL', 'Diesel'])

K.lesson('recap', 'Chapter summary', f'''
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
