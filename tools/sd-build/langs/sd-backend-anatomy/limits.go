//@note In Go a transaction begins with Begin. Single statements of the other connection are committed at once. Go programs often set a limit with context.WithTimeout as well, and then the program and not the database ends the waiting.
// Three limits that Postgres offers, tried on a real server.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var ctx = context.Background()

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func connect() *pgx.Conn {
	return must(pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1")))
}

func attempt(name string, conn *pgx.Conn, sql string) {
	start := time.Now()
	result := "done"
	if _, err := conn.Exec(ctx, sql); err != nil {
		result = err.Error()
		if refused, ok := errors.AsType[*pgconn.PgError](err); ok {
			result = refused.Message
		}
	}
	fmt.Printf("%-22s %.1f s  %s\n", name, time.Since(start).Seconds(), result)
}

func main() {
	setup, app, forgetful := connect(), connect(), connect()
	defer setup.Close(ctx)
	defer app.Close(ctx)
	must(setup.Exec(ctx, "CREATE TABLE seat (id int PRIMARY KEY, guest text)"))
	must(setup.Exec(ctx, "INSERT INTO seat VALUES (1, NULL), (2, NULL)"))

	//@ No statement of this connection may run longer than 0.3 seconds.
	must(app.Exec(ctx, "SET statement_timeout = '300ms'"))
	attempt("a slow query", app, "SELECT pg_sleep(10)")

	// This one opens a transaction and never ends it.
	//@ Whoever begins a transaction and then does nothing for a second is thrown out.
	must(forgetful.Exec(ctx, "SET idle_in_transaction_session_timeout = '1s'"))
	tx := must(forgetful.Begin(ctx))
	//@ The row is locked from here on, and no commit follows.
	must(tx.Exec(ctx, "UPDATE seat SET guest = 'Asha' WHERE id = 1"))

	must(app.Exec(ctx, "SET statement_timeout = '5s'"))
	//@ We are willing to wait 0.2 seconds for a lock, and no longer.
	must(app.Exec(ctx, "SET lock_timeout = '200ms'"))
	attempt("a row that is locked", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
	attempt("another row", app, "UPDATE seat SET guest = 'Ben' WHERE id = 2")

	time.Sleep(1200 * time.Millisecond) // Postgres loses patience with the forgetful one
	//@ The sleeper wakes up and wants to go on.
	attempt("the forgetful session", forgetful, "SELECT 1")
	attempt("the row, once more", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
	var guest string
	if err := setup.QueryRow(ctx, "SELECT guest FROM seat WHERE id = 1").Scan(&guest); err != nil {
		log.Fatal(err)
	}
	fmt.Println("seat 1 belongs to", guest)
}
