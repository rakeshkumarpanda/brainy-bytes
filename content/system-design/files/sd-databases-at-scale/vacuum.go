// 3.7 Databases at scale
// Program "vacuum" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run vacuum.go.

package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "host=127.0.0.1 user=postgres dbname=postgres"
	}
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	return db
}

func execute(db *pgx.Conn, sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

func look(db *pgx.Conn, what string) {
	var bytes int64
	must(db.QueryRow(ctx, "SELECT pg_relation_size('stock')").Scan(&bytes))
	fmt.Printf("%-52s %6.1f MB\n", what, float64(bytes)/1024/1024)
}

func changeAll(db *pgx.Conn) {
	execute(db, "UPDATE stock SET amount = amount + 1")
}

func main() {
	db := connect()
	defer db.Close(ctx)
	execute(db, "CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)")
	execute(db, "INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i")

	look(db, "100,000 rows")
	for range 3 {
		changeAll(db)
	}
	look(db, "every row changed three times, no vacuum")
	execute(db, "VACUUM stock")
	look(db, "after VACUUM")
	for range 3 {
		changeAll(db)
		execute(db, "VACUUM stock")
	}
	look(db, "changed three times more, VACUUM after each round")

	// somebody opens a transaction, looks at something and goes to lunch
	lunch := connect()
	tx, err := lunch.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead})
	must(err)
	_, err = tx.Exec(ctx, "SELECT 1")
	must(err)
	for range 5 {
		changeAll(db)
		execute(db, "VACUUM stock")
	}
	look(db, "five times more, with an open transaction elsewhere")
	var state string
	var open bool
	must(db.QueryRow(ctx, `SELECT state, now() - xact_start > interval '0' FROM pg_stat_activity
		WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()`).Scan(&state, &open))
	fmt.Println("who holds it back:", state, "/ open:", open)
	must(lunch.Close(ctx))

	execute(db, "VACUUM stock")
	look(db, "transaction closed, VACUUM again")
	execute(db, "VACUUM FULL stock")
	look(db, "VACUUM FULL writes a new, dense file")
}
