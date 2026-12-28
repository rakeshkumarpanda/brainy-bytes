// 6.6 Anatomy of a production service
// Program "limits" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run limits.go.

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

	must(app.Exec(ctx, "SET statement_timeout = '300ms'"))
	attempt("a slow query", app, "SELECT pg_sleep(10)")

	// This one opens a transaction and never ends it.
	must(forgetful.Exec(ctx, "SET idle_in_transaction_session_timeout = '1s'"))
	tx := must(forgetful.Begin(ctx))
	must(tx.Exec(ctx, "UPDATE seat SET guest = 'Asha' WHERE id = 1"))

	must(app.Exec(ctx, "SET statement_timeout = '5s'"))
	must(app.Exec(ctx, "SET lock_timeout = '200ms'"))
	attempt("a row that is locked", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
	attempt("another row", app, "UPDATE seat SET guest = 'Ben' WHERE id = 2")

	time.Sleep(1200 * time.Millisecond) // Postgres loses patience with the forgetful one
	attempt("the forgetful session", forgetful, "SELECT 1")
	attempt("the row, once more", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1")
	var guest string
	if err := setup.QueryRow(ctx, "SELECT guest FROM seat WHERE id = 1").Scan(&guest); err != nil {
		log.Fatal(err)
	}
	fmt.Println("seat 1 belongs to", guest)
}
