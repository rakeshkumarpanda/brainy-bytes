//@note The customer is a goroutine with a connection of its own. It ends when the channel stop is closed, and sends back the longest time that it waited.
// Thirteen changes on a table with a million rows, while one customer keeps writing. How long is the customer locked out?
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"slices"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
)

var (
	ctx      = context.Background()
	dsn      = cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
	strength = []string{"AccessExclusive", "Exclusive", "ShareRowExclusive", "Share", "ShareUpdateExclusive", "RowExclusive"}
)

var changes = []struct{ name, sql string }{
	{"add a column with a fixed default    ", "ALTER TABLE person ADD COLUMN level int DEFAULT 1"},
	//@ Each row needs a value of its own, so there is no way around writing.
	{"add a column with a random default   ", "ALTER TABLE person ADD COLUMN code uuid DEFAULT gen_random_uuid()"},
	{"allow longer names, 40 to 80         ", "ALTER TABLE person ALTER COLUMN name TYPE varchar(80)"},
	{"int becomes bigint                   ", "ALTER TABLE person ALTER COLUMN visits TYPE bigint"},
	//@ Reads the whole table with the door shut.
	{"NOT NULL                             ", "ALTER TABLE person ALTER COLUMN visits SET NOT NULL"},
	//@ Check only what comes from now on, and leave the old rows for later.
	{"CHECK city IS NOT NULL, NOT VALID    ", "ALTER TABLE person ADD CONSTRAINT c1 CHECK (city IS NOT NULL) NOT VALID"},
	{"   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT c1"},
	{"   then NOT NULL, already proved     ", "ALTER TABLE person ALTER COLUMN city SET NOT NULL"},
	{"foreign key, checked at once         ", "ALTER TABLE person ADD CONSTRAINT f1 FOREIGN KEY (city) REFERENCES city"},
	{"foreign key, NOT VALID               ", "ALTER TABLE person ADD CONSTRAINT f2 FOREIGN KEY (city) REFERENCES city NOT VALID"},
	{"   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT f2"},
	{"CREATE INDEX                         ", "CREATE INDEX i1 ON person (name)"},
	//@ The only one that cannot run inside a transaction.
	{"CREATE INDEX CONCURRENTLY            ", "CREATE INDEX CONCURRENTLY i2 ON person (name)"},
}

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

func execute(db *pgx.Conn, sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

// customer returns the longest time that it had to wait.
//@ One person who writes the same row again and again and measures how long it takes.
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
			execute(mine, "UPDATE person SET name = 'Asha' WHERE id = 7")
			longest = max(longest, time.Since(start))
		}
	}
}

// lock runs the command once in a transaction that is taken back, and looks which lock it holds on the table.
//@ We run the command once in a transaction, look into pg_locks, and take it back.
func lock(db *pgx.Conn, sql string) string {
	execute(db, "BEGIN")
	execute(db, sql)
	rows, err := db.Query(ctx, "SELECT mode FROM pg_locks WHERE pid = pg_backend_pid() AND relation = 'person'::regclass")
	must(err)
	held, err := pgx.CollectRows(rows, pgx.RowTo[string])
	must(err)
	execute(db, "ROLLBACK")
	for _, mode := range strength {
		if slices.Contains(held, mode+"Lock") {
			return mode
		}
	}
	return "none"
}

func fileOnDisk(db *pgx.Conn) (file uint32) {
	//@ The name of the file on disk. If it changes, the table was written anew.
	must(db.QueryRow(ctx, "SELECT pg_relation_filenode('person')").Scan(&file))
	return file
}

func main() {
	db := connect()
	defer db.Close(ctx)
	execute(db, "CREATE TABLE city (id int PRIMARY KEY)")
	execute(db, "INSERT INTO city SELECT generate_series(1, 100)")
	execute(db, "CREATE TABLE person (id int PRIMARY KEY, name varchar(40), city int, visits int)")
	execute(db, "INSERT INTO person SELECT n, 'person ' || n, n % 100 + 1, 0 FROM generate_series(1, 1000000) n")
	execute(db, "VACUUM ANALYZE person")

	fmt.Println("change                                  lock                  new file  customer waited")
	for _, change := range changes {
		mode := "ShareUpdateExclusive"
		if !strings.Contains(change.sql, "CONCURRENTLY") {
			mode = lock(db, change.sql)
		}
		stop, waited := make(chan struct{}), make(chan time.Duration)
		go func() { waited <- customer(stop) }()
		time.Sleep(100 * time.Millisecond)
		before := fileOnDisk(db)
		execute(db, change.sql)
		file := "no"
		if fileOnDisk(db) != before {
			file = "yes"
		}
		time.Sleep(50 * time.Millisecond)
		close(stop)
		fmt.Printf("%s   %-20s  %-3s     %8d ms\n", change.name, mode, file, (<-waited).Milliseconds())
	}
}
