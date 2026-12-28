//@note Two connections of pgx stand for the two servers. Exec tells how many rows an INSERT has written, and this number is 0 for the server that came too late, so the program needs no RETURNING.
// Two servers throw the same code at the same moment. First without a rule in the database, then with one.
package main

import (
	"cmp"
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
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return db
}

// run sends one command and says how many rows it wrote.
func run(db *pgx.Conn, sql string, values ...any) int64 {
	done, err := db.Exec(ctx, sql, values...)
	must(err)
	return done.RowsAffected()
}

func count(db *pgx.Conn, sql string, values ...any) (n int) {
	must(db.QueryRow(ctx, sql, values...).Scan(&n))
	return n
}

//@ The look that seems so careful.
func isFree(db *pgx.Conn, code string) bool {
	return count(db, "SELECT count(*) FROM link WHERE code = $1", code) == 0
}

//@ If the code is taken, do nothing. Then the number of written rows is 0.
const claim = "INSERT INTO link VALUES ($1, $2, $3) ON CONFLICT (code) DO NOTHING"

func shorten(db *pgx.Conn, target, owner string, codes ...string) (string, int) {
	//@ Whoever wrote no row takes the next code and tries again.
	for i, code := range codes {
		if run(db, claim, code, target, owner) == 1 {
			return code, i + 1
		}
	}
	return "", len(codes)
}

func main() {
	one, two := connect(), connect()
	defer one.Close(ctx)
	defer two.Close(ctx)

	run(one, "CREATE TABLE link (code text NOT NULL, target text NOT NULL, owner text NOT NULL)")
	fmt.Println("look first, then write")
	//@ Both servers look before either of them writes.
	freeOne, freeTwo := isFree(one, "aZ3kQ7x"), isFree(two, "aZ3kQ7x")
	fmt.Println("  server 1 sees it free:", freeOne, "  server 2 sees it free:", freeTwo)
	run(one, "INSERT INTO link VALUES ('aZ3kQ7x', 'https://cats.example', 'asha')")
	run(two, "INSERT INTO link VALUES ('aZ3kQ7x', 'https://dogs.example', 'ben')")
	fmt.Println("  rows with this code:", count(one, "SELECT count(*) FROM link"))

	run(one, "TRUNCATE link")
	//@ From now on the table itself refuses a second row with the same code.
	run(one, "ALTER TABLE link ADD PRIMARY KEY (code)")
	fmt.Println("write, and let the key decide")
	code, tries := shorten(one, "https://cats.example", "asha", "aZ3kQ7x")
	fmt.Println("  asha gets", code, tries, "try")
	code, tries = shorten(two, "https://dogs.example", "ben", "aZ3kQ7x", "m08TfWc")
	fmt.Println("  ben gets ", code, tries, "tries")

	rows, err := one.Query(ctx, "SELECT code, target, owner FROM link ORDER BY owner")
	must(err)
	var target, owner string
	_, err = pgx.ForEachRow(rows, []any{&code, &target, &owner}, func() error {
		fmt.Println("  row:", code, target, owner)
		return nil
	})
	must(err)
}
