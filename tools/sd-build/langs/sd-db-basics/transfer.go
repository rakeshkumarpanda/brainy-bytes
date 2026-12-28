// @note The text speaks of the with block of Python. In Go the function pgx.BeginFunc does its work. It sends BEGIN, calls our function, and then sends COMMIT, or ROLLBACK if our function returned an error.
// Move 500 rupees from Asha to Bilal while the program fails in the middle, without and with a transaction.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

// executor is a connection or a transaction. The transfer works with both.
type executor interface {
	Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
}

var (
	ctx   = context.Background()
	other *pgx.Conn // somebody else, looking at the same table
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func fill(db *pgx.Conn) {
	_, err := db.Exec(ctx, "DELETE FROM account; INSERT INTO account VALUES ('Asha', 2000), ('Bilal', 300)")
	must(err)
}

func show(label string) {
	var asha, bilal int
	must(other.QueryRow(ctx, `SELECT (SELECT balance FROM account WHERE owner = 'Asha'),
		(SELECT balance FROM account WHERE owner = 'Bilal')`).Scan(&asha, &bilal))
	fmt.Printf("  %-32s {Asha: %d, Bilal: %d}  total %d\n", label, asha, bilal, asha+bilal)
}

func transfer(db executor, amount int, crash bool) error {
	//@ The first half of the transfer.
	if _, err := db.Exec(ctx, "UPDATE account SET balance = balance - $1 WHERE owner = 'Asha'", amount); err != nil {
		return err
	}
	//@ Now the other connection looks at the table, in the middle of the transfer.
	show("another user sees in the middle")
	if crash {
		//@ The accident happens here, before the second half.
		return errors.New("the program stopped here")
	}
	_, err := db.Exec(ctx, "UPDATE account SET balance = balance + $1 WHERE owner = 'Bilal'", amount)
	return err
}

func main() {
	dsn := cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
	//@ Outside of a transaction each statement is its own small transaction and is saved at once.
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	other, err = pgx.Connect(ctx, dsn)
	must(err)
	defer other.Close(ctx)
	//@ The CHECK rule says that nobody may have less than nothing.
	_, err = db.Exec(ctx, "CREATE TABLE account (owner text PRIMARY KEY, balance integer NOT NULL CHECK (balance >= 0))")
	must(err)

	fmt.Println("without a transaction")
	fill(db)
	fmt.Println("  error:", transfer(db, 500, true))
	show("afterwards")

	fmt.Println("with a transaction")
	fill(db)
	//@ BeginFunc sends BEGIN, and at its end COMMIT. If the function returns an error, it sends ROLLBACK.
	err = pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error { return transfer(tx, 500, true) })
	fmt.Println("  error:", err)
	show("afterwards")

	fmt.Println("with a transaction and no failure")
	must(pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error { return transfer(tx, 500, false) }))
	show("afterwards")

	fmt.Println("a transfer that breaks a rule")
	//@ A transfer of more money than Asha has.
	err = pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error { return transfer(tx, 9000, false) })
	var refused *pgconn.PgError
	if errors.As(err, &refused) {
		fmt.Println("  refused:", refused.Message)
	}
	show("afterwards")
}
