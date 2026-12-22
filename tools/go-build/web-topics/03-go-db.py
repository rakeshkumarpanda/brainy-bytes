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
{talk('A bank has a few counters and a queue of customers. The customers are your requests, the counters are database connections. Opening a new connection is slow, so Go keeps a pool of them and lends one to each query, then takes it back. The database slash sql package gives you that pool in a value called sql dot DB, and a driver teaches it one database: PostgreSQL, MySQL, SQLite and others. You open sql dot DB once when the program starts and share it everywhere, because it is safe for many goroutines.')}
{viz('godbpool')}
{table(['Setting', 'Meaning', 'Typical start'], [
    ['<code>SetMaxOpenConns(n)</code>', 'At most n connections in use plus idle', 'Below the database limit, shared by all app copies'],
    ['<code>SetMaxIdleConns(n)</code>', 'Keep n spare connections ready', 'Same as or a little below max open'],
    ['<code>SetConnMaxLifetime(d)</code>', 'Replace connections after d', 'A few minutes, below any proxy timeout'],
    ['<code>db.Stats()</code>', 'InUse, Idle, WaitCount, WaitDuration', 'Export as metrics']])}
''', kw=['database/sql', 'connection pool', 'sql.DB', 'driver', 'SetMaxOpenConns', 'db.Stats'])

K.lesson('crud', 'Create, query and scan', f'''
{talk('Here is a real program against SQLite, using modernc dot org slash sqlite, a driver written in pure Go, so no C compiler is needed. ExecContext runs statements that change data and tells you the new id or how many rows changed. QueryContext returns rows you walk through with Next and Scan into variables. QueryRowContext is for exactly one row, and returns sql dot ErrNoRows when nothing matches. Always close rows, and check rows dot Err after the loop.')}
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
''', kw=['ExecContext', 'QueryContext', 'QueryRowContext', 'rows.Scan', 'sql.ErrNoRows', 'LastInsertId', 'RowsAffected', 'SQLite'])

K.lesson('inject', 'SQL injection and placeholders', f'''
{talk('SQL injection is one of the oldest and most damaging web attacks. It happens when a program glues user text straight into a SQL string. If a user types a name like quote OR 1 equals 1 dash dash, the database reads it as part of the command and returns every row, or worse. The cure is simple: never build SQL with string concatenation or Sprintf. Pass values as placeholders, question marks for SQLite and MySQL, dollar 1 and dollar 2 for PostgreSQL, and the driver sends them separately so they can never change the command.')}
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
{note('Placeholders protect values only. Table names, column names and ORDER BY directions cannot be placeholders. If they come from users, pick them from a fixed allow list in your code.', 'warn')}
''', kw=['SQL injection', 'placeholders', 'prepared statements', 'security', 'allow list'])

K.lesson('tx', 'Transactions', f'''
{talk('Moving 500 rupees from Asha to Ravi is two updates: take from one, add to the other. If the program crashes between them, money disappears. A transaction groups statements so that they all happen or none do. In Go you call BeginTx, run statements on the tx value, and Commit at the end. The trick is to defer tx dot Rollback right after BeginTx. If anything returns early with an error, the rollback undoes the work. After a successful Commit, the deferred Rollback does nothing.')}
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
{table(['Tool', 'Style', 'Good for'], [
    ['<code>database/sql</code> plus a driver', 'Plain SQL', 'Full control, small services'],
    ['<code>pgx</code>', 'PostgreSQL driver and toolkit', 'Fast Postgres, COPY, LISTEN'],
    ['<code>sqlc</code>', 'Writes typed Go code from your SQL files', 'Type safety without an ORM'],
    ['GORM', 'ORM with structs and methods', 'Quick CRUD, many relations'],
    ['golang-migrate, goose', 'Versioned schema migrations', 'Changing tables safely over time']])}
''', kw=['transactions', 'BeginTx', 'Commit', 'Rollback', 'pgx', 'sqlc', 'GORM', 'migrations'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Open a database, insert and select rows, Scan into variables.</p>',
        '<p>Placeholders always, context on every call, rows.Close and rows.Err, sql.ErrNoRows.</p>',
        '<p>Transactions with defer Rollback, pool settings from db.Stats, migrations, sqlc or pgx.</p>',
        '<p>Isolation levels and locking, read replicas, connection limits across many pods, query plans and indexes.</p>')}
{grow('Run queries.', 'Write safe data code.', 'Run databases at scale.')}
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
