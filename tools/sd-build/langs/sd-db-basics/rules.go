// @note In Go an error is a value that Exec returns. The function errors.As asks if it is an error of Postgres and gives access to its code of five characters. The text speaks of line 16, which is the line with REFERENCES.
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
        //@ The table of orders is defined with a reference to the customer.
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
		//@ The first try is fine. The next four each break one rule.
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
			//@ The code has five characters, and programs can test it. The message is for people.
			fmt.Printf("%-22s refused  %s  %s\n", try.name, refused.Code, refused.Message)
			continue
		}
		must(err)
		fmt.Printf("%-22s accepted\n", try.name)
	}
	var customers, orders int
	//@ What is left in the tables at the end.
	must(db.QueryRow(ctx, "SELECT (SELECT count(*) FROM customer), (SELECT count(*) FROM orders)").Scan(&customers, &orders))
	fmt.Println("customers:", customers, " orders:", orders)
}
