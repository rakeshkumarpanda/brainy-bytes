// 3.1 Database basics for design
// Program "rules" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run rules.go.

// The database refuses rows that break the rules of the tables. We try one good order and four bad ones.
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

const tables = `
    CREATE TABLE customer (
        id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        name  text NOT NULL,
        email text NOT NULL UNIQUE
    );
    CREATE TABLE orders (
        id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        customer_id bigint NOT NULL REFERENCES customer (id),
        amount      integer NOT NULL CHECK (amount > 0)
    );
    INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')`

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	ctx := context.Background()
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, tables)
	must(err)

	tries := []struct{ name, sql string }{
		{"a normal order", "INSERT INTO orders (customer_id, amount) VALUES (1, 450)"},
		{"same email again", "INSERT INTO customer (name, email) VALUES ('Asha K', 'asha@shop.example')"},
		{"order of nobody", "INSERT INTO orders (customer_id, amount) VALUES (77, 450)"},
		{"negative amount", "INSERT INTO orders (customer_id, amount) VALUES (1, -5)"},
		{"delete a buyer in use", "DELETE FROM customer WHERE id = 1"},
	}
	for _, try := range tries {
		_, err := db.Exec(ctx, try.sql)
		var refused *pgconn.PgError
		if errors.As(err, &refused) {
			fmt.Printf("%-22s refused  %s  %s\n", try.name, refused.Code, refused.Message)
			continue
		}
		must(err)
		fmt.Printf("%-22s accepted\n", try.name)
	}
	var customers, orders int
	must(db.QueryRow(ctx, "SELECT (SELECT count(*) FROM customer), (SELECT count(*) FROM orders)").Scan(&customers, &orders))
	fmt.Println("customers:", customers, " orders:", orders)
}
