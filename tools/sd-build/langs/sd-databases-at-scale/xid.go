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

func ages(db *pgx.Conn, what string) {
	//@ xmin is a hidden column: the number of the transaction that wrote this version. age() counts how many came after it.
	row := one[int](db, "SELECT age(xmin) FROM note WHERE id = 1")
	//@ All rows of this table with older numbers are guaranteed to be frozen.
	table := one[int](db, "SELECT age(relfrozenxid) FROM pg_class WHERE relname = 'note'")
	fmt.Printf("%-34s age of the row %6d   age of the table %6d\n", what, row, table)
}

func main() {
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "host=127.0.0.1 user=postgres dbname=postgres"
	}
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	execute(db, "CREATE TABLE note (id int, text text) WITH (autovacuum_enabled = off)")
	execute(db, "INSERT INTO note VALUES (1, 'old and never changed')")

	ages(db, "just written")
	//@ Every insert is a transaction of its own and uses up one number.
	for range 5000 {
		execute(db, "INSERT INTO note VALUES (2, 'another transaction')")
	}
	ages(db, "5,000 transactions later")
	execute(db, "DELETE FROM note WHERE id = 2")
	execute(db, "VACUUM note")
	ages(db, "after an ordinary VACUUM")
	//@ Mark everything that everybody can see, now and not later.
	execute(db, "VACUUM (FREEZE) note")
	ages(db, "after VACUUM (FREEZE)")
	//@ The oldest table decides about the whole database.
	left := one[bool](db, "SELECT min(2147483648 - age(datfrozenxid)) > 2000000000 FROM pg_database")
	fmt.Println("more than two billion numbers left in this database:", left)
}
