//@note The four customers are goroutines with a connection of their own. The number of the last row may be NULL, so it is read into a pointer, which is nil in that case.
// Filling a new column in 500,000 rows, first in one go and then in portions, while customers keep writing.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
)

const (
	rows = 500_000
	size = 2000 // rows in one portion
)

var (
	ctx = context.Background()
	dsn = cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	return db
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

func fresh(db *pgx.Conn) {
	execute(db, "DROP TABLE IF EXISTS person")
	execute(db, "CREATE TABLE person (id int PRIMARY KEY, name text, visits int DEFAULT 0, full_name text)")
	execute(db, "INSERT INTO person (id, name) SELECT n, 'person ' || n FROM generate_series(1, $1::int) n", rows)
	execute(db, "VACUUM ANALYZE person")
}

func inOneGo(db *pgx.Conn) {
	execute(db, "UPDATE person SET full_name = name WHERE full_name IS NULL")
}

func inPortions(db *pgx.Conn) {
	//@ Where we are. If the job dies, it goes on from here.
	last := 0 // the bookmark. A real job saves it in a table
	for {
		var next *int
		must(db.QueryRow(ctx, `
			//@ The next portion after the bookmark. This never becomes slower, unlike OFFSET.
			WITH part AS (SELECT id FROM person WHERE id > $1 ORDER BY id LIMIT $2),
			     done AS (UPDATE person p SET full_name = p.name FROM part
			              //@ Whoever already has a value keeps it. So the job may also run twice.
			              WHERE p.id = part.id AND p.full_name IS NULL)
			SELECT max(id) FROM part`, last, size).Scan(&next))
		if next == nil {
			return
		}
		last = *next
		//@ The brake. A real job looks at the delay of the reading copies here.
		time.Sleep(5 * time.Millisecond) // breathe: the others want the disk too
	}
}

// customer changes random rows and returns the longest time that it had to wait.
func customer(stop <-chan struct{}) time.Duration {
	mine := connect()
	defer mine.Close(ctx)
	var longest time.Duration
	for {
		select {
		case <-stop:
			return longest
		case <-time.After(2 * time.Millisecond):
			start := time.Now()
			execute(mine, "UPDATE person SET visits = visits + 1 WHERE id = $1", 1+rand.IntN(rows))
			longest = max(longest, time.Since(start))
		}
	}
}

func race(db *pgx.Conn, title string, job func(*pgx.Conn)) {
	fresh(db)
	stop, waited := make(chan struct{}), make(chan time.Duration)
	for range 4 {
		go func() { waited <- customer(stop) }()
	}
	start := time.Now()
	job(db)
	took := time.Since(start)
	close(stop)
	var longest time.Duration
	for range 4 {
		longest = max(longest, <-waited)
	}
	var left int
	must(db.QueryRow(ctx, "SELECT count(*) FROM person WHERE full_name IS NULL").Scan(&left))
	fmt.Printf("%s: %4.1f s, longest customer %6d ms, rows without a value %d\n",
		title, took.Seconds(), longest.Milliseconds(), left)
}

func show(db *pgx.Conn, title string) {
	var name, fullName string
	must(db.QueryRow(ctx, "SELECT name, full_name FROM person WHERE id = 7").Scan(&name, &fullName))
	fmt.Printf("   %s: [%q, %q]\n", title, name, fullName)
}

func main() {
	db := connect()
	defer db.Close(ctx)
	race(db, "in one go  ", inOneGo)
	race(db, "in portions", inPortions)

	fmt.Println("a copy that passes through the program")
	fresh(db)
	var value string
	//@ The value travels through the program. From now on it can become old.
	must(db.QueryRow(ctx, "SELECT name FROM person WHERE id = 7").Scan(&value))     // 1. the job reads the old value
	execute(db, "UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7") // 2. a customer changes both
	execute(db, "UPDATE person SET full_name = $1 WHERE id = 7", value)             // 3. the job writes what it read
	show(db, "no condition    ")
	execute(db, "UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7")
	//@ The condition is checked at the moment of writing.
	execute(db, "UPDATE person SET full_name = $1 WHERE id = 7 AND full_name IS NULL", value)
	show(db, "only if empty   ")
}
