// 3.1 Database basics for design
// Program "find_one" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run find_one.go.

// Find one customer among a million, first without an index on the email, then with one.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

type step struct {
	Name string `json:"Node Type"`
	Hit  int    `json:"Shared Hit Blocks"`
	Read int    `json:"Shared Read Blocks"`
}

var (
	ctx = context.Background()
	db  *pgx.Conn
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func exec(sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

func number(sql string, args ...any) (n int) {
	must(db.QueryRow(ctx, sql, args...).Scan(&n))
	return n
}

func pagesRead(sql string) (string, int) {
	var plans []struct{ Plan step }
	must(db.QueryRow(ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+sql).Scan(&plans))
	plan := plans[0].Plan
	return plan.Name, plan.Hit + plan.Read
}

func tablePages(name string) int {
	return number("SELECT pg_relation_size($1::text::regclass) / 8192", name)
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	exec("SET max_parallel_workers_per_gather = 0") // one worker, so the plan is easy to read
	exec("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)")
	exec(`INSERT INTO customer
	      SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n`)
	exec("VACUUM ANALYZE customer")

	const query = "SELECT * FROM customer WHERE email = 'user777777@shop.example'"
	fmt.Printf("the table has 1,000,000 rows in %s pages of 8 KB\n", thousands(tablePages("customer")))
	name, pages := pagesRead(query)
	fmt.Printf("without an index:  %s, %s pages read\n", name, thousands(pages))

	exec("CREATE UNIQUE INDEX customer_email ON customer (email)")
	name, pages = pagesRead(query)
	fmt.Printf("with an index:     %s, %s pages read\n", name, thousands(pages))

	exec("CREATE EXTENSION pageinspect") // lets us look inside the index
	var root, level int
	must(db.QueryRow(ctx, "SELECT root, level FROM bt_metap('customer_email')").Scan(&root, &level))
	fmt.Printf("the index has %s pages in %d levels\n", thousands(tablePages("customer_email")), level+1)
	fmt.Println("entries in the root page:", number("SELECT count(*) FROM bt_page_items('customer_email', $1)", root))
	for _, where := range []string{"email LIKE '%777777%'", "upper(email) = 'USER777777@SHOP.EXAMPLE'"} {
		name, _ := pagesRead("SELECT * FROM customer WHERE " + where)
		fmt.Println("cannot use it:", where, "->", name)
	}
}
