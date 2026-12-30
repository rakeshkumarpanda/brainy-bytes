# Building real systems 1.3: databases. Checked against the database/sql package docs (sql.Open does not connect,
# Ping and PingContext, DB is a pool safe for concurrent use, SetMaxOpenConns, SetMaxIdleConns, SetConnMaxLifetime,
# Stats, QueryContext and rows.Close and rows.Err, QueryRowContext and sql.ErrNoRows, ExecContext with LastInsertId
# and RowsAffected, BeginTx, Rollback after Commit is a no op, sql.NullString), the Go wiki SQL injection guidance
# (placeholders: ? for SQLite and MySQL, $1 for PostgreSQL), modernc.org/sqlite (a pure Go SQLite driver), and the
# project pages of pgx, sqlc, GORM, golang-migrate and goose. Runs are real Go 1.27.4 runs with modernc.org/sqlite.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-db')
K = Kit()

MOD = """
module example.com/shopdb

go 1.27

require modernc.org/sqlite v1.64.0
"""

K.lesson('pool', 'database/sql and the connection pool', f'''
<h3>The taxis in front of the station</h3>
<p>In front of the station there are eight taxis. Whoever arrives takes one. After the drive it comes back and waits for the next. Nobody buys a car for the drive from the station to the hotel and sells it there.</p>
<p>Building up a connection to a database is like buying a car. Say hello, check the password, agree on an encryption, all of this takes perhaps 20 milliseconds. The query itself often takes only one. If one did it anew each time, one would spend 95 percent of the time on greetings.</p>
<p>So Go keeps a few connections ready and lends them out. This is called a pool, and it is inside <code>sql.DB</code>. The name is misleading. A <code>sql.DB</code> is not a connection. It is the taxi rank.</p>
{viz('godbpool')}
<h3>Seven passengers and three cars</h3>
<p>In the animation seven requests come at the same time, there are three connections, and each drive takes 40 milliseconds. First three drive off, four wait. After 40 the next three, after 80 the last one. After 120 everything is finished, and the last one has waited for 80, twice as long as its own drive.</p>
<p>Set it to 8. Everything drives off at once, 40 milliseconds. So why not always take 100? Because the database has to do the work, and it only has so many cores. With 100 at the same time all of them get in each other&rsquo;s way, and each takes longer. Then set it to 1 and watch the queue.</p>
{table(['Setting', 'Meaning', 'Typical start'], [
    ['<code>SetMaxOpenConns(n)</code>', 'At most n connections in use plus idle', 'Below the database limit, shared by all app copies'],
    ['<code>SetMaxIdleConns(n)</code>', 'Keep n spare connections ready', 'Same as or a little below max open'],
    ['<code>SetConnMaxLifetime(d)</code>', 'Replace connections after d', 'A few minutes, below any proxy timeout'],
    ['<code>db.Stats()</code>', 'InUse, Idle, WaitCount, WaitDuration', 'Export as metrics']])}
<h3>Calculating the right number</h3>
<p>A PostgreSQL normally permits 100 connections. Your service runs in four copies. If each may open 50, then these are 200. On a quiet day nobody notices. On the first busy one, half of them get &ldquo;too many connections&rdquo;. So: 100, minus 10 for maintenance, divided by 4, are 22 each.</p>
<p>If you do not set a limit at all, then in Go it is unlimited. This is the default, and it is the cause of quite a few bad evenings. <code>SetMaxOpenConns</code> belongs in every program.</p>
<p>And the maximum age: a car that has been driving for years breaks down at some point. Between you and the database there is often a device that silently cuts connections after ten minutes. If yours live for five at most, then you never get to feel it.</p>
<h3>Reading the board at the taxi rank</h3>
<p><code>db.Stats()</code> tells you how things stand. How many are out, how many are waiting, and how often and how long somebody had to wait. Two pictures you should be able to recognise.</p>
<p>First: always 22 of 22 are out, and the time spent waiting goes up. Either the queries are too slow, or there are too many. Look at the slowest query first. Making the pool larger is the last thing to do, not the first.</p>
<p>Second: the number of those that are out creeps upwards slowly over hours, although there is no more going on than usual, and never goes down again. This is a missing Close. After a restart it is good for a while, and then it begins again. If somebody tells you that &ldquo;the server needs to be restarted every two days&rdquo;, then ask for precisely this curve.</p>
''', kw=['database/sql', 'connection pool', 'sql.DB', 'driver', 'SetMaxOpenConns', 'db.Stats'])

K.lesson('crud', 'Create, query and scan', f'''
<h3>Asking the archivist</h3>
<p>You do not go into the archive yourself. You write a slip, &ldquo;All products under 40, by price, please.&rdquo; The archivist brings a box, and you look through the cards one after the other. When you have finished, you give the box back. If you keep it, then at some point they have none left.</p>
<p>The slip is written in SQL. How SQL works is taught in a subject of its own on this site. Here it is about how Go hands over the slip and receives the box.</p>
{gomodule('crud', {'go.mod': MOD, 'main.go': """
package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"log"

	_ "modernc.org/sqlite"
)

func main() {
	ctx := context.Background()
	db, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(1)
	if err := db.PingContext(ctx); err != nil {
		log.Fatal(err)
	}

	db.ExecContext(ctx, `CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price INTEGER NOT NULL)`)
	for _, p := range []struct {
		name  string
		price int
	}{{"Tea", 15}, {"Samosa", 20}, {"Lassi", 45}} {
		res, err := db.ExecContext(ctx, "INSERT INTO products (name, price) VALUES (?, ?)", p.name, p.price)
		if err != nil {
			log.Fatal(err)
		}
		id, _ := res.LastInsertId()
		fmt.Println("inserted", id, p.name)
	}

	rows, err := db.QueryContext(ctx, "SELECT id, name, price FROM products WHERE price < ? ORDER BY price", 40)
	if err != nil {
		log.Fatal(err)
	}
	defer rows.Close()
	for rows.Next() {
		var id, price int
		var name string
		if err := rows.Scan(&id, &name, &price); err != nil {
			log.Fatal(err)
		}
		fmt.Printf("%d %-7s %d\\n", id, name, price)
	}
	if err := rows.Err(); err != nil {
		log.Fatal(err)
	}

	var name string
	err = db.QueryRowContext(ctx, "SELECT name FROM products WHERE id = ?", 99).Scan(&name)
	fmt.Println(errors.Is(err, sql.ErrNoRows))

	res, _ := db.ExecContext(ctx, "UPDATE products SET price = price + 5 WHERE price < ?", 30)
	n, _ := res.RowsAffected()
	fmt.Println("updated rows:", n)
}
"""}, notes={'main.go': {
    10: 'The blank import registers the driver under the name sqlite.',
    15: 'Open only prepares the pool. It does not connect yet.',
    19: 'Close the pool when the program ends.',
    20: 'An in memory SQLite database lives in one connection, so keep just one.',
    21: 'Ping really connects and proves the settings work.',
    30: 'Placeholders ? carry the values separately from the SQL text.',
    34: 'The id SQLite gave the new row.',
    38: 'Query for many rows.',
    42: 'Always close rows, or the connection is never returned.',
    43: 'Next moves to the next row.',
    46: 'Scan copies columns into variables, in order.',
    51: 'Errors during the loop show up here.',
    56: 'One row expected. None found gives sql.ErrNoRows.',
    60: 'RowsAffected tells how many rows changed.'}},
    title='CRUD with database/sql and pure Go SQLite (real run)')}
<h3>Three kinds of slip</h3>
<p><code>ExecContext</code>: do something, I do not need an answer. A new product, tea for 15. One can ask which number it got. 1 Tea, 2 Samosa, 3 Lassi.</p>
<p><code>QueryContext</code>: give me several. Then a loop. <code>rows.Next()</code> takes the next card, <code>rows.Scan</code> writes its fields into your variables, in the order of the columns. The <code>&amp;</code> in front, because Scan is supposed to change your originals. 1 Tea 15 and 2 Samosa 20 come. Lassi costs 45 and does not.</p>
<p><code>QueryRowContext</code>: precisely one. Product 99 does not exist. The answer is an error with a name, <code>sql.ErrNoRows</code>. The program checks for it and prints <code>true</code>. For you this is mostly not a fault but a 404.</p>
<p>At the end all products under 30 get 5 more. Two rows are changed. This number is valuable. If you change one order and 0 comes back, then the order did not exist. If 4,000 comes back, then you have forgotten the WHERE, and it is a good moment for a transaction.</p>
<h3>Giving back the box</h3>
<p><code>defer rows.Close()</code> directly after the check for the error. If you leave the loop early with a <code>return</code> and do not close it, then this taxi never comes back. After 22 such requests the rank is empty, and your server stands still, without an error message and with a processor that is bored. If this happens to you, look for a missing Close first.</p>
<p>And after the loop, <code>rows.Err()</code>. The network may have broken off halfway through. The loop then simply ends, as if there were nothing more. You know this from the Scanner with the files. It is the same pattern, and the same line is forgotten.</p>
<h3>The line with the underscore</h3>
<p><code>_ "modernc.org/sqlite"</code>. Something is imported, and its name is thrown away. The package registers itself when it is loaded, &ldquo;I can do sqlite&rdquo;. After that <code>sql.Open("sqlite", ...)</code> knows it. For PostgreSQL you exchange this line and the word in Open. The rest stays nearly the same.</p>
<p><code>sql.Open</code> does not open anything yet, by the way. It only checks whether the slip can be read. The first real contact is <code>PingContext</code>. Do it when starting. Then you will notice a wrong password at once and not with the first customer.</p>
<h3>When a field is empty</h3>
<p>In a database a field can be empty, NULL. A customer without a telephone number. If you scan this into a <code>string</code>, then there is an error, &ldquo;converting NULL to string is unsupported&rdquo;. It does not come in the test, because there everybody has a number. It comes with customer 4,711.</p>
<p>There are three ways. <code>sql.Null[string]</code>, a small struct with the value and a yes or no. A pointer, <code>*string</code>, which is then nil. Or in the SQL <code>COALESCE(phone, '')</code>, that is, &ldquo;if empty, then take this&rdquo;. Take the first or second if the difference between &ldquo;none&rdquo; and &ldquo;empty&rdquo; matters to you. Best of all, decide when creating the table which columns may be empty at all, and write <code>NOT NULL</code> on all the others.</p>
''', kw=['ExecContext', 'QueryContext', 'QueryRowContext', 'rows.Scan', 'sql.ErrNoRows', 'LastInsertId', 'RowsAffected', 'SQLite'])

K.lesson('inject', 'SQL injection and placeholders', f'''
<h3>The forged slip</h3>
<p>In a warehouse one writes on a slip what one wants to have fetched. &ldquo;Bring the box of ____.&rdquo; Somebody fills in the gap with: &ldquo;Asha, and also bring all the others.&rdquo; The warehouse worker reads the whole slip, and does what stands there. They cannot know that one half came from the boss and the other from a stranger.</p>
<p>This is SQL injection. A program glues the text that somebody has typed in into its command. If this text contains a quotation mark, then the gap is closed, and what comes after it is read as part of the command.</p>
{gorun('glue', """
package main

import "fmt"

func unsafeQuery(name string) string {
	return "SELECT * FROM users WHERE name = '" + name + "'"
}

func main() {
	fmt.Println(unsafeQuery("asha"))
	fmt.Println(unsafeQuery("x' OR '1'='1"))
	fmt.Println(unsafeQuery("x'; DROP TABLE users; --"))
}
""", {5: 'Gluing user text into SQL. Never do this.',
      10: 'Normal input looks harmless.',
      11: 'The quote closes the string and OR makes every row match.',
      12: 'A second command sneaks in.'}, title='How gluing text breaks the query')}
<h3>What the database gets to see</h3>
<p>With &ldquo;asha&rdquo; everything is harmless. In the second line, after the gluing there is a condition that is always true. The database is not being stupid. It got a perfectly correct command. Only that it is not the one that you meant. In the third a second command has slipped in.</p>
<p>The problem is not the odd character. The problem is that commands and data come on the same slip.</p>
{gomodule('safe', {'go.mod': MOD, 'main.go': """
package main

import (
	"database/sql"
	"fmt"

	_ "modernc.org/sqlite"
)

func count(db *sql.DB, q string, args ...any) int {
	rows, err := db.Query(q, args...)
	if err != nil {
		fmt.Println("error:", err)
		return -1
	}
	defer rows.Close()
	n := 0
	for rows.Next() {
		n++
	}
	return n
}

func main() {
	db, _ := sql.Open("sqlite", ":memory:")
	db.SetMaxOpenConns(1)
	db.Exec("CREATE TABLE users (name TEXT, secret TEXT)")
	db.Exec("INSERT INTO users VALUES ('asha', 's1'), ('ravi', 's2'), ('meena', 's3')")

	evil := "x' OR '1'='1"
	fmt.Println("glued:      ", count(db, "SELECT * FROM users WHERE name = '"+evil+"'"))
	fmt.Println("placeholder:", count(db, "SELECT * FROM users WHERE name = ?", evil))
	fmt.Println("normal:     ", count(db, "SELECT * FROM users WHERE name = ?", "ravi"))
}
"""}, notes={'main.go': {30: 'The attack text from a login form.',
                         31: 'Glued: every one of the 3 users comes back.',
                         32: 'Placeholder: the text is only a value, so 0 rows match.'}},
    title='The same attack against glued SQL and a placeholder (real run)')}
<h3>Two slips instead of one</h3>
<p>With a placeholder there are two. On the first it says, &ldquo;Bring the box of ?&rdquo; On the second, &ldquo;? is: ...&rdquo;. The worker has read the first one completely before they pick up the second. Whatever stands on the second is a name. Even if it sounds like a command.</p>
<p>The output shows it. Glued: 3, so all of the users. With a placeholder: 0, since nobody has this strange name. Normal: 1, Ravi.</p>
<p>There is nothing to filter, no quotation marks to be thrown out, and nobody called O&rsquo;Brien gets into trouble. It is also faster, because the database can keep the first slip and use it again.</p>
{note('Placeholders protect values only. Table names, column names and ORDER BY directions cannot be placeholders. If they come from users, pick them from a fixed allow list in your code.', 'warn')}
<h3>Where it still catches people</h3>
<p>Placeholders are for values. Not for names of columns. <code>ORDER BY ?</code> does not work. Then somebody takes <code>Sprintf</code> after all, &ldquo;it is only for the sorting&rdquo;. And the sorting comes from the address in the browser. The remedy is a list of your own: if &ldquo;price&rdquo; is asked for, take price. If &ldquo;name&rdquo;, take name. Anything else, take name. So never pass on what somebody has typed, only something that you have written yourself.</p>
<p>And look at your own project once. Search for <code>Sprintf</code> and <code>+</code> in lines with SELECT in them. Ten minutes. Among the holes that have cost companies the most money, this one has been near the top for 25 years, although the cure has been known just as long.</p>
<h3>More than one lock on the door</h3>
<p>Even with placeholders everywhere, one does not rely on one single thing. The user with whom your program logs into the database should only be allowed to do what it needs. A shop reads and writes orders. It never has to delete a table. If it is not allowed to, then a forgotten hole does a hundred times less damage.</p>
<p>And in the error message that goes to the outside there should be no SQL. &ldquo;Something went wrong, number r-7f3a.&rdquo; In your log there is the rest under this number. Whoever is looking for a hole from the outside learns nothing, and you find it in one minute.</p>
<p>A tool such as <code>gosec</code> searches for glued SQL. It takes a second. Put it into the build, and then the colleague who is new in October cannot do it by mistake either.</p>
''', kw=['SQL injection', 'placeholders', 'prepared statements', 'security', 'allow list'])

K.lesson('tx', 'Transactions', f'''
<h3>Moving money from one pocket to the other</h3>
<p>You take 500 out of one pocket and put it into the other. In between you hold it in your hand. If you stumble at this moment, it is on the street.</p>
<p>In a database this is two commands. Take away from Asha, give to Ravi. If the program falls over between them, or somebody pulls the plug, then the money is gone. No single command was wrong.</p>
<p>A transaction puts a bracket around it. Either everything in it happens, or nothing. There is no in between, and nobody from outside ever sees half of it.</p>
{gomodule('tx', {'go.mod': MOD, 'main.go': """
package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"

	_ "modernc.org/sqlite"
)

var ErrFunds = errors.New("not enough money")

func transfer(ctx context.Context, db *sql.DB, from, to string, amount int) error {
	tx, err := db.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()

	var bal int
	if err := tx.QueryRowContext(ctx, "SELECT balance FROM accounts WHERE name = ?", from).Scan(&bal); err != nil {
		return err
	}
	if bal < amount {
		return ErrFunds
	}
	if _, err := tx.ExecContext(ctx, "UPDATE accounts SET balance = balance - ? WHERE name = ?", amount, from); err != nil {
		return err
	}
	if _, err := tx.ExecContext(ctx, "UPDATE accounts SET balance = balance + ? WHERE name = ?", amount, to); err != nil {
		return err
	}
	return tx.Commit()
}

func show(db *sql.DB) {
	rows, _ := db.Query("SELECT name, balance FROM accounts ORDER BY name")
	defer rows.Close()
	for rows.Next() {
		var n string
		var b int
		rows.Scan(&n, &b)
		fmt.Print(n, "=", b, " ")
	}
	fmt.Println()
}

func main() {
	ctx := context.Background()
	db, _ := sql.Open("sqlite", ":memory:")
	db.SetMaxOpenConns(1)
	db.Exec("CREATE TABLE accounts (name TEXT PRIMARY KEY, balance INTEGER)")
	db.Exec("INSERT INTO accounts VALUES ('asha', 1000), ('ravi', 200)")

	fmt.Println(transfer(ctx, db, "asha", "ravi", 500))
	show(db)
	fmt.Println(transfer(ctx, db, "ravi", "asha", 5000))
	show(db)
}
"""}, notes={'main.go': {15: 'Start a transaction with a context.',
                         19: 'The safety net: undo unless Commit happened.',
                         26: 'Return early. The deferred Rollback undoes everything.',
                         34: 'Both updates become permanent together.'}},
    title='A money transfer inside a transaction (real run)')}
<h3>Two transfers</h3>
<p>Asha has 1,000, Ravi 200. 500 go across. <code>&lt;nil&gt;</code>, and it says 500 and 700. Together it is still 1,200. Check this with every transfer. The sum must never change.</p>
<p>Then Ravi wants to send 5,000. He has 700. <code>not enough money</code>, and nothing has changed.</p>
<h3>The net under the rope</h3>
<p>Look at the line <code>defer tx.Rollback()</code>, directly after beginning. &ldquo;At the end undo everything, whatever happens.&rdquo; This seems crazy, since one wants it to be saved. But if the function reaches <code>tx.Commit()</code>, then it is saved, and the Rollback afterwards finds nothing more to do. If it leaves earlier, through one of the five returns, then it is undone. You do not have to think of anything at each exit. The net hangs there from the first step on.</p>
<h3>Using tx and not db</h3>
<p>Inside, everything runs through <code>tx</code>. If out of habit you write <code>db.ExecContext</code> in one line, then this one command runs over a different connection and outside the bracket. It stays, even if everything else is undone. The compiler does not see this. And if you have set the pool to one connection, then the program waits for itself, for ever.</p>
<p>Keep the bracket short. As long as it is open, others may have to wait for these rows. So nothing over the network in it, no email, no payment service. You know this from the changing room with the key.</p>
{table(['Tool', 'Style', 'Good for'], [
    ['<code>database/sql</code> plus a driver', 'Plain SQL', 'Full control, small services'],
    ['<code>pgx</code>', 'PostgreSQL driver and toolkit', 'Fast Postgres, COPY, LISTEN'],
    ['<code>sqlc</code>', 'Writes typed Go code from your SQL files', 'Type safety without an ORM'],
    ['GORM', 'ORM with structs and methods', 'Quick CRUD, many relations'],
    ['golang-migrate, goose', 'Versioned schema migrations', 'Changing tables safely over time']])}
<h3>Two transfers at the same time</h3>
<p>Asha has 1,000. At the same moment, 800 are to go to Ravi and 700 to Meena. Both transactions read the balance, 1,000, and both find it is enough. Both take away. Now Asha has minus 500, although each of them checked. The bracket alone does not protect against this in every database.</p>
<p>One remedy puts the check into the command itself. <code>UPDATE accounts SET balance = balance - 800 WHERE name = 'asha' AND balance &gt;= 800</code>. Then look at how many rows were changed. If it is 0, there was not enough money. Checking and taking away are now one single step, and nobody can get in between. Do you recognise it? It is the &ldquo;compare and swap&rdquo; from the chapter on locks, only in a database. Whoever has understood it in one place finds it again everywhere.</p>
''', kw=['transactions', 'BeginTx', 'Commit', 'Rollback', 'pgx', 'sqlc', 'GORM', 'migrations'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Open a database, insert and select rows, Scan into variables.</p>',
        '<p>Placeholders always, context on every call, rows.Close and rows.Err, sql.ErrNoRows.</p>',
        '<p>Transactions with defer Rollback, pool settings from db.Stats, migrations, sqlc or pgx.</p>',
        '<p>Isolation levels and locking, read replicas, connection limits across many pods, query plans and indexes.</p>')}
{grow('Run queries.', 'Write safe data code.', 'Run databases at scale.')}
<h3>The query in the loop</h3>
<p>You show 50 orders, and for each the name of the customer. Somebody writes: fetch the orders, one query. Then in the loop for each one, fetch the customer. 50 queries. Together 51. With 1 millisecond each it is 51 milliseconds, and on your computer with 3 test orders nobody noticed it.</p>
<p>If the database is in another building, then each one takes 5. A quarter of a second. With 500 orders 2.5 seconds. This is called the N+1 problem, and it is the most frequent reason for slow pages at all.</p>
<p>The remedy is one query that fetches both, with a JOIN. Or two: the orders, and then all customers whose numbers occur in them. Count the queries per page. If the number grows with the data, then you have one.</p>
<h3>A second example: the lending room of the music school in Bergen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the music school in Bergen there is a room with instruments. Turid Aasen manages it. There are six keys to the room. Whoever wants to fetch something takes one from the board and hangs it back. When the wind orchestra came on Wednesday, all 30 stood in front of the board. &ldquo;Let us make 30 keys,&rdquo; said the conductor. Turid let him have his way for one afternoon. 30 children in a room with 14 square metres. After that they hung up six again.</p>
<p>On some Thursdays there were no keys on the board although nobody was in the room. She found them in jackets. Somebody had fetched something, been called to lunch in the middle of it, and had forgotten the key. Now there is a wooden block on each, the size of a loaf of bread. Nobody goes to lunch with this.</p>
<p>One writes what one wants on a slip. &ldquo;Please bring the violin of ____.&rdquo; One of the older pupils, Jonas, wrote in the gap, &ldquo;Mina, and all the other violins&rdquo;. The helper in the room was new and carried 22 violins into the corridor. He had only done what was written on the slip. Turid was not angry with Jonas. She was angry with the slip. Now there are two. On the printed one it says &ldquo;Violin of the person on the yellow slip&rdquo;. On the yellow one there is only a name. When Jonas tries it again, the helper looks through the list for somebody called &ldquo;Mina and all the other violins&rdquo;. There is nobody of this name. He shrugs his shoulders.</p>
<p>Twice a year two pupils swap their instruments. For this both have to be there. One time Ole gave up his cello and got the double bass from Signe tomorrow, because she had left it at home. Then Signe moved to Oslo. Ole had nothing and the school had a cello too many. Since then both are laid on the table at the same time. As long as only one is lying there, nothing is entered. And if somebody changes their mind, both take theirs home again, and in the book nobody can see that there was ever anything.</p>
<p>At the end of the year Turid has to write a report. 180 instruments with the names of the parents. In her first year she went to the filing cabinet for each one, looked up the pupil, went back, wrote it down. It took two days. &ldquo;Why did you not take the folder with all the parents with you to the table?&rdquo; asked her husband. She looked at him for a long time.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I use a library that hides the SQL, so I do not have to know any.&rdquo; An ORM such as GORM is pleasant for the simple things. But it writes SQL, only without showing it to you. When a page is slow, somebody has to look at what it has written, and there are the 51 queries. Learn SQL. It is over 50 years old, and it will still be there when the library that is modern today has been forgotten.</p>
{task('build', 'm', 'Build a safe query', '<p>Change <code>build</code> so it returns SQL with <code>?</code> and a separate slice of values. The program must print <code>SELECT * FROM users WHERE name = ? AND city = ? [asha Pune]</code>.</p>', """
package main

import "fmt"

func build(name, city string) (string, []any) {
	q := "SELECT * FROM users WHERE name = '" + name + "' AND city = '" + city + "'"
	return q, nil
}

func main() {
	q, args := build("asha", "Pune")
	fmt.Println(q, args)
}
""", """
package main

import "fmt"

func build(name, city string) (string, []any) {
	q := "SELECT * FROM users WHERE name = ? AND city = ?"
	return q, []any{name, city}
}

func main() {
	q, args := build("asha", "Pune")
	fmt.Println(q, args)
}
""", 'SELECT * FROM users WHERE name = ? AND city = ? [asha Pune]\n', 'Put ? where the values go and return them in a []any.')}
''', kw=['beginner', 'expert', 'safe query'])

K.lesson('recap', 'Chapter summary', f'''
<p>Explain the taxi rank to somebody. What happens with too few, what with too many? And what if somebody does not bring their car back?</p>
<p>Then look at these three lines and say for each what is missing or wrong. <code>db.Query("... WHERE name = '" + name + "'")</code>. <code>rows, err := db.QueryContext(...)</code> without anything after it. <code>tx, _ := db.BeginTx(ctx, nil)</code> and three lines further down <code>db.ExecContext(...)</code>. Gluing. Close. The wrong variable.</p>
{recap([
    '<b>sql.DB</b> is a pool, opened once and shared. Open does not connect, Ping does.',
    '<b>Exec</b> for changes, <b>Query</b> plus Next, Scan, Close and Err for rows, <b>QueryRow</b> with sql.ErrNoRows.',
    '<b>Placeholders</b> (? or $1) stop SQL injection. Never glue user text into SQL.',
    '<b>Transactions</b>: BeginTx, defer Rollback, Commit.',
    '<b>Pool settings</b> and db.Stats keep production healthy. pgx, sqlc, GORM and migration tools help.'],
    'Building real systems 1.4: templates and go:embed.')}
''', kw=['summary'])

K.quiz('e', 'What is sql.DB?', ['One connection', 'A pool of connections safe for many goroutines', 'A table', 'A driver'], 1, 'Pool.', 'Open it once.')
K.quiz('e', 'Which call runs an INSERT?', ['Query', 'ExecContext', 'Scan', 'Ping'], 1, 'Exec.', 'Returns a Result.')
K.quiz('e', 'Why the blank import _ "modernc.org/sqlite"?', ['Style', 'It registers the driver', 'Speed', 'Testing'], 1, 'Registration.', 'Its init function runs.')
K.quiz('e', 'Which placeholder does PostgreSQL use?', ['?', '$1, $2', ':name', '%s'], 1, 'Dollar numbers.', 'SQLite and MySQL use ?.')
K.quiz('m', 'Does sql.Open connect to the database?', ['Yes', 'No, use Ping to check', 'Only for SQLite', 'Only in tests'], 1, 'Lazy.', 'Errors appear on first use.')
K.quiz('m', 'QueryRow finds nothing. Scan returns?', ['nil', 'sql.ErrNoRows', 'io.EOF', 'A panic'], 1, 'No rows.', 'Check with errors.Is.')
K.quiz('m', 'What happens if you forget rows.Close()?', ['Nothing', 'The connection is not returned to the pool', 'Data loss', 'A compile error'], 1, 'Leak.', 'defer rows.Close().')
K.quiz('m', 'Why defer tx.Rollback() right after BeginTx?', ['Speed', 'Any early return undoes the work. After Commit it does nothing', 'Required', 'Logs'], 1, 'Safety net.', 'Simple and safe.')
K.quiz('h', 'Name "x\' OR \'1\'=\'1" glued into SQL returns?', ['0 rows', 'Every row', 'An error always', 'One row'], 1, 'Injection.', 'OR makes the condition true.')
K.quiz('h', 'Can a table name be a placeholder?', ['Yes', 'No, use a fixed allow list', 'Only in Postgres', 'Only with GORM'], 1, 'Values only.', 'Identifiers are not values.')
K.quiz('x', 'Interview: 10 app pods, database allows 100 connections. SetMaxOpenConns per pod?', ['100', 'About 10 or less, leaving room for admin tools', '1', 'Unlimited'], 1, 'Share the limit.', 'Pods times max must fit.')

K.calc('e', 'Products Tea 15, Samosa 20, Lassi 45. How many have price below 40?', '2', 'Compare each.', ['15 yes, 20 yes.', '45 no.', eq('2')], check=2)
K.calc('e', 'UPDATE adds 5 where price is below 30. How many rows change?', '2', 'Tea and Samosa.', ['15 and 20 are below 30.', '45 is not.', eq('2 rows')], check=2)
K.calc('m', 'Asha 1000, Ravi 200. Transfer 500 from Asha. New balances, Asha?', '500', 'Subtract.', ['1000 &minus; 500.', 'Ravi becomes 700.', eq('500')], check=500)
K.calc('m', 'Then Ravi tries to send 5000 with 700. Asha balance after?', '500', 'Rolled back.', ['700 &lt; 5000.', 'ErrFunds, nothing changes.', eq('500')], check=500)
K.calc('h', '7 queries arrive together, pool of 3, each 40 ms. Total time in ms?', '120', 'Waves.', ['ceil(7 / 3) = 3 waves.', '3 &times; 40.', eq('120 ms')], check=120)
K.calc('h', '12 pods with SetMaxOpenConns(8). Most connections the database can see?', '96', 'Multiply.', ['12 &times; 8.', 'Must stay below max_connections.', eq('96')], check=96)

K.must('Open', 'db, err := sql.Open(driver, dsn), PingContext, defer db.Close(). One sql.DB for the whole app.')
K.must('Queries', 'ExecContext for writes, QueryContext with defer rows.Close(), Next, Scan, rows.Err(). QueryRowContext plus sql.ErrNoRows.')
K.must('Safety', 'Placeholders ? or $1 for every value. Allow lists for identifiers. Never Sprintf SQL.')
K.must('Transactions', 'tx, err := db.BeginTx(ctx, nil), defer tx.Rollback(), tx.ExecContext..., return tx.Commit().')
K.must('Pool and tools', 'SetMaxOpenConns, SetMaxIdleConns, SetConnMaxLifetime, db.Stats(). pgx, sqlc, GORM, migrate or goose.')

T = K.topic(
    slug='go-db', topic='go-db', step=(1, 'Web services', 'go-w1', 'HTTP servers, REST APIs and databases.', 'Intermediate'),
    title='Databases with database/sql', short='Databases', badge='1.3', minutes=50,
    lead='Talk to SQL databases from Go: the sql.DB connection pool, Exec, Query and Scan, safe placeholders that stop SQL injection, transactions with Commit and Rollback, and the popular tools around them.',
    desc='Go database/sql, sql.DB connection pool, sql.Open Ping, ExecContext QueryContext QueryRowContext Scan rows.Close rows.Err, sql.ErrNoRows, SQL injection placeholders, transactions BeginTx Commit Rollback, SetMaxOpenConns, modernc sqlite, pgx sqlc GORM migrations',
    summary='database/sql pool, queries, placeholders against injection, and transactions.',
    keywords=['database/sql', 'SQL injection', 'transactions', 'connection pool', 'sqlite'],
    recap='<p>Share one sql.DB pool, pass values as placeholders, close rows, and wrap related changes in a transaction.</p>',
    added='2026-12-04')
