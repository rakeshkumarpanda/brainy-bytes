// @note The broken connection arrives as an error value of Exec. Every new connection is tried in a loop until the server answers again.
// A real crash. We kill one server process of Postgres in the middle of the work and look at what is left.
// Run this only on a database that you can throw away. It needs the superuser and Linux or macOS.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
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

func knockUntilOpen() *pgx.Conn {
	for range 100 { // the server restarts and reads its log
		//@ We knock until the server has finished its recovery.
		if db, err := pgx.Connect(ctx, dsn); err == nil {
			return db
		}
		time.Sleep(100 * time.Millisecond)
	}
	log.Fatal("the server did not come back")
	return nil
}

func main() {
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	for _, sql := range []string{
		"CREATE TABLE orders (id integer)",
		//@ Faster to write, and without any protection.
		"CREATE UNLOGGED TABLE clicks (id integer)", // unlogged: changes are not written to the WAL
		"CHECKPOINT", // all pages are on disk now, both tables are empty
		//@ Runs in its own transaction and is committed at once.
		"INSERT INTO orders SELECT generate_series(1, 5000)", // committed, but only the WAL knows it for certain
		"INSERT INTO clicks SELECT generate_series(1, 5000)",
	} {
		_, err := db.Exec(ctx, sql)
		must(err)
	}
	other, err := pgx.Connect(ctx, dsn)
	must(err)
	unfinished, err := other.Begin(ctx)
	must(err)
	//@ This transaction stays open when the crash comes.
	_, err = unfinished.Exec(ctx, "INSERT INTO orders SELECT generate_series(5001, 9000)") // no Commit
	must(err)
	fmt.Println("before the crash: 5,000 orders and 5,000 clicks committed, 4,000 orders not committed")

	victim := other.PgConn().PID()
	//@ A superuser may start a program on the server. Here it kills one of the processes.
	_, err = db.Exec(ctx, fmt.Sprintf("COPY (SELECT 1) TO PROGRAM 'kill -9 %d'", victim)) // the hardest way to stop a process
	if err == nil {
		time.Sleep(time.Second)
		_, err = db.Exec(ctx, "SELECT 1")
	}
	fmt.Println("our connection broke:", err)

	db = knockUntilOpen()
	defer db.Close(ctx)
	var orders, clicks int
	must(db.QueryRow(ctx, "SELECT (SELECT count(*) FROM orders), (SELECT count(*) FROM clicks)").Scan(&orders, &clicks))
	fmt.Println("after recovery:  ", orders, "orders,", clicks, "clicks")
}
