//@note The programs pg_dump and pg_restore are started with os/exec. In the address of a database a later entry wins, so dbname=drill_room at the end leads to the empty database.
// Three backups lie in the cupboard, and all three files exist. Only one of them can save the shop.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"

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

func execute(db *pgx.Conn, sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

// one returns the first value of the first row.
func one[T any](db *pgx.Conn, sql string) T {
	var value T
	must(db.QueryRow(ctx, sql).Scan(&value))
	return value
}

func dump(folder, name string, options ...string) string {
	path := filepath.Join(folder, name+".dump")
	args := append([]string{"-Fc", "-d", dsn, "-f", path}, options...)
	must(exec.Command("pg_dump", args...).Run())
	return path
}

// drill restores into an empty database, then asks it questions.
func drill(db *pgx.Conn, path string) string {
	//@ Each drill gets an empty database of its own.
	execute(db, "CREATE DATABASE drill_room")
	//@ The room is cleaned up again, whatever happened.
	defer execute(db, "DROP DATABASE drill_room WITH (FORCE)")
	roomDSN := dsn + " dbname=drill_room"
	//@ The real test: pg_restore reads the file as it would on the bad day.
	if said, err := exec.Command("pg_restore", "--exit-on-error", "-d", roomDSN, path).CombinedOutput(); err != nil {
		parts := strings.Split(strings.TrimSpace(string(said)), "error: ")
		return "FAIL  pg_restore: " + parts[len(parts)-1]
	}
	room, err := pgx.Connect(ctx, roomDSN)
	must(err)
	defer room.Close(ctx)
	//@ Then we ask questions: are the tables there, and are nearly all rows in them.
	for _, table := range []string{"customer", "orders"} {
		if !one[bool](room, "SELECT to_regclass('"+table+"') IS NOT NULL") {
			return fmt.Sprintf("FAIL  the table %s is missing", table)
		}
		want := one[int](db, "SELECT count(*) FROM "+table)
		have := one[int](room, "SELECT count(*) FROM "+table)
		if float64(have) < float64(want)*0.95 {
			return fmt.Sprintf("FAIL  %s: %d of %d rows", table, have, want)
		}
	}
	var n, cents int
	must(room.QueryRow(ctx, "SELECT count(*), sum(cents) FROM orders").Scan(&n, &cents))
	return fmt.Sprintf("PASS  %d orders worth %d cents", n, cents)
}

func size(path string) int64 {
	info, err := os.Stat(path)
	must(err)
	return info.Size()
}

func main() {
	folder, err := os.MkdirTemp("", "drill-")
	must(err)
	defer os.RemoveAll(folder)
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	execute(db, "CREATE TABLE customer (id int PRIMARY KEY, name text)")
	execute(db, "CREATE TABLE orders (id int PRIMARY KEY, customer int REFERENCES customer, cents int)")
	execute(db, "INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 500) n")
	//@ A shop with 500 customers and 20,000 orders.
	execute(db, "INSERT INTO orders SELECT n, 1 + n % 500, n % 900 FROM generate_series(1, 20000) n")

	files := []string{
		//@ Two complete dumps and one that forgets the orders.
		dump(folder, "good"), dump(folder, "broken"), dump(folder, "partial", "--table=customer"), // the last one forgets a table
	}
	//@ We cut the second file. It still exists, and it is still large.
	must(os.Truncate(files[1], size(files[1])*6/10)) // the disk was full, or the network broke off
	for _, path := range files {
		filled := "no"
		if size(path) > 0 {
			filled = "yes"
		}
		fmt.Printf("%-13s exists: yes   not empty: %s   drill: %s\n", filepath.Base(path), filled, drill(db, path))
	}
}
