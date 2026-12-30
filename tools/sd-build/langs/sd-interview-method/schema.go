//@note The plan arrives as JSON, and a struct picks out the three numbers that we need. The method RowsAffected of pgx returns the number of added rows, as rowcount does in Python.
// The scan table of the parcel service in a real Postgres: a good key, a poor key, and the same scan sent twice.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

const question = "SELECT scanned_at, place, status FROM scan WHERE parcel_id = 777 ORDER BY scanned_at DESC"

type step struct {
	Rows float64 `json:"Actual Rows"`
	Hit  int     `json:"Shared Hit Blocks"`
	Read int     `json:"Shared Read Blocks"`
}

type database struct {
	ctx context.Context
	*pgx.Conn
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// do runs a command and returns the number of rows that it changed.
func (db database) do(command string) int64 {
	done, err := db.Exec(db.ctx, command)
	must(err)
	return done.RowsAffected()
}

func (db database) look(label string) {
	var text []byte
	//@ Postgres tells us how it found the rows and how many pages it touched.
	must(db.QueryRow(db.ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+question).Scan(&text))
	var plans []struct{ Plan step }
	must(json.Unmarshal(text, &plans))
	top := plans[0].Plan
	fmt.Printf("%-28s %.0f rows found, %5s pages of 8 kB read\n", label, top.Rows, thousands(top.Hit+top.Read))
}

// thousands writes 240000 as 240,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	ctx := context.Background()
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "dbname=postgres"
	}
	connection, err := pgx.Connect(ctx, dsn)
	must(err)
	defer connection.Close(ctx)
	db := database{ctx, connection}

	db.do("DROP TABLE IF EXISTS scan")
	//@ One row for each scan. No row is ever changed.
	db.do(`
		CREATE TABLE scan (
			parcel_id  bigint      NOT NULL,
			scanned_at timestamptz NOT NULL,
			event_id   bigint      NOT NULL,
			place      text        NOT NULL,
			status     text        NOT NULL
		)`)
	db.do(`
		INSERT INTO scan
		SELECT p, timestamptz '2026-12-01 08:00+00' + n * interval '3 hours', p * 100 + n, 'depot ' || n, 'moved'
		FROM generate_series(1, 12) n, generate_series(1, 20000) p`)
	db.do("ANALYZE scan")

	var count int
	must(db.QueryRow(ctx, "SELECT count(*) FROM scan").Scan(&count))
	fmt.Println("rows in the table:", thousands(count))
	db.look("no key")
	//@ A key that is unique, but does not help with our question.
	db.do("ALTER TABLE scan ADD PRIMARY KEY (event_id)")
	db.look("key on event_id")
	db.do("ALTER TABLE scan DROP CONSTRAINT scan_pkey")
	//@ Parcel first, then the time, then the event to tell two scans apart.
	db.do("ALTER TABLE scan ADD PRIMARY KEY (parcel_id, scanned_at, event_id)")
	db.look("key starts with parcel_id")

	for attempt := 1; attempt <= 2; attempt++ {
		//@ If the key exists already, do nothing and do not fail.
		added := db.do(`
			INSERT INTO scan VALUES (777, '2026-12-03 09:00+00', 77799, 'depot 13', 'delivered')
			ON CONFLICT DO NOTHING`)
		fmt.Printf("attempt %d to store event 77799: %d row added\n", attempt, added)
	}
}
