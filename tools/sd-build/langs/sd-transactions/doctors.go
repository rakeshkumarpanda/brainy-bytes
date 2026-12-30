//@note pgx has the method BeginTx for transactions. Here the program sends BEGIN and COMMIT as normal commands, so that every step can be seen. The function must stops the program at an error that nobody expects.
// At least one doctor must be on call. Two doctors go home at the same moment.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"strings"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	c, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return c
}

func run(c *pgx.Conn, sql string) {
	_, err := c.Exec(ctx, sql)
	must(err)
}

func begin(c *pgx.Conn, level string) {
	//@ We write BEGIN and COMMIT ourselves, so that you see where the error comes.
	run(c, "BEGIN ISOLATION LEVEL "+level)
}

// goHome is the last part of the program. It returns false if the database refuses.
func goHome(c *pgx.Conn, name string) bool {
	//@ Everybody changes only his own row.
	_, err := c.Exec(ctx, "UPDATE doctor SET on_call = false WHERE name = $1", name)
	if err == nil {
		_, err = c.Exec(ctx, "COMMIT")
	}
	var refused *pgconn.PgError
	if errors.As(err, &refused) && refused.Code == "40001" {
		run(c, "ROLLBACK")
		fmt.Printf("   %s: ERROR %s: %s\n", name, refused.Code, refused.Message)
		return false
	}
	must(err)
	fmt.Printf("   %s goes home, COMMIT ok\n", name)
	return true
}

func howMany(c *pgx.Conn, name string) int {
	var n int
	//@ The rule is checked here, against the picture of this transaction.
	must(c.QueryRow(ctx, "SELECT count(*) FROM doctor WHERE on_call").Scan(&n))
	fmt.Printf("   %s counts %d doctors on call\n", name, n)
	return n
}

func night(db *pgx.Conn, level string) {
	run(db, "DROP TABLE IF EXISTS doctor")
	run(db, "CREATE TABLE doctor (name text PRIMARY KEY, on_call boolean)")
	run(db, "INSERT INTO doctor VALUES ('Asha', true), ('Bilal', true)")
	asha, bilal := connect(), connect()
	defer asha.Close(ctx)
	defer bilal.Close(ctx)
	fmt.Println(level)

	begin(asha, level)
	begin(bilal, level)
	if howMany(asha, "Asha") >= 2 && howMany(bilal, "Bilal") >= 2 {
		goHome(asha, "Asha")
		if !goHome(bilal, "Bilal") {
			//@ Repeat everything, including the check. Repeating only the UPDATE would be wrong.
			begin(bilal, level) // try again from the start, with a fresh look
			if howMany(bilal, "Bilal") < 2 {
				fmt.Println("   Bilal stays")
				run(bilal, "COMMIT")
			}
		}
	}
	rows, err := db.Query(ctx, "SELECT name FROM doctor WHERE on_call")
	must(err)
	left, err := pgx.CollectRows(rows, pgx.RowTo[string])
	must(err)
	fmt.Println("   on call tonight:", cmp.Or(strings.Join(left, ", "), "NOBODY"))
}

func main() {
	db := connect()
	defer db.Close(ctx)
	night(db, "REPEATABLE READ")
	night(db, "SERIALIZABLE")
}
