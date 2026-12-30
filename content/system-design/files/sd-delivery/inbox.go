// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "inbox" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run inbox.go.

// The same event arrives more than once and in the wrong order. A stock program with and without an inbox.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

type event struct {
	id, item string
	pieces   int
}

// writer is a connection or a transaction.
type writer interface {
	Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func soldNaive(ctx context.Context, db writer, e event) error {
	_, err := db.Exec(ctx, "UPDATE stock SET pieces = pieces - $1 WHERE item = $2", e.pieces, e.item)
	return err
}

func sold(ctx context.Context, db *pgx.Conn, e event) error {
	return pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error {
		done, err := tx.Exec(ctx, "INSERT INTO inbox VALUES ($1) ON CONFLICT DO NOTHING", e.id)
		if err != nil || done.RowsAffected() == 0 {
			return err
		}
		return soldNaive(ctx, tx, e)
	})
}

// newPrice says whether the price was taken.
func newPrice(ctx context.Context, db writer, item string, rupees, version int) bool {
	done, err := db.Exec(ctx, `INSERT INTO price VALUES ($1, $2, $3)
		ON CONFLICT (item) DO UPDATE SET rupees = excluded.rupees, version = excluded.version
		WHERE price.version < excluded.version`, item, rupees, version)
	must(err)
	return done.RowsAffected() == 1
}

func main() {
	ctx := context.Background()
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, `CREATE TABLE stock (item text PRIMARY KEY, pieces int);
		CREATE TABLE inbox (event_id text PRIMARY KEY, done_at timestamptz DEFAULT now());
		CREATE TABLE price (item text PRIMARY KEY, rupees int, version int)`)
	must(err)

	arrived := []event{
		{"e1", "tea", 2}, {"e2", "tea", 1},
		{"e2", "tea", 1},                   // the relay crashed after sending
		{"e1", "tea", 2}, {"e2", "tea", 1}, // our own restart
		{"e3", "tea", 4},
	}
	deliver := func(name string, handler func(event) error) {
		_, err := db.Exec(ctx, "DELETE FROM stock; INSERT INTO stock VALUES ('tea', 20)")
		must(err)
		for _, e := range arrived {
			must(handler(e))
		}
		var left int
		must(db.QueryRow(ctx, "SELECT pieces FROM stock").Scan(&left))
		fmt.Printf("%-11s %d deliveries of 3 events, 20 pieces became %d\n", name, len(arrived), left)
	}
	deliver("soldNaive", func(e event) error { return soldNaive(ctx, db, e) })
	deliver("sold", func(e event) error { return sold(ctx, db, e) })
	rows, err := db.Query(ctx, "SELECT event_id FROM inbox ORDER BY event_id")
	must(err)
	ids, err := pgx.CollectRows(rows, pgx.RowTo[string])
	must(err)
	fmt.Println("in the inbox:", ids)

	for _, p := range []struct{ rupees, version int }{{40, 1}, {45, 3}, {42, 2}, {45, 3}} {
		said := "ignored, it is not newer"
		if newPrice(ctx, db, "tea", p.rupees, p.version) {
			said = "taken"
		}
		fmt.Printf("price %d, version %d: %s\n", p.rupees, p.version, said)
	}
	var price int
	must(db.QueryRow(ctx, "SELECT rupees FROM price").Scan(&price))
	fmt.Println("price of tea:", price)
}
