package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

func main() {
	ctx := context.Background()
	conn, err := pgx.Connect(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer conn.Close(ctx)
	conn.Exec(ctx, "CREATE TABLE accounts (id int, owner text, balance int)")
	conn.Exec(ctx, "INSERT INTO accounts VALUES (1, 'asha', 100), (2, 'ravi', 50), (3, 'O''Brien', 70)")

	count := func(label, sql string, args ...any) {
		var n int
		err := conn.QueryRow(ctx, sql, args...).Scan(&n)
		fmt.Printf("%-28s rows: %d  error: %v\n", label, n, err)
	}
	for _, name := range []string{"asha", "O'Brien", "x' OR 'a' = 'a"} {
		fmt.Println("owner =", name)
		count("  glued into the text", "SELECT count(*) FROM accounts WHERE owner = '"+name+"'")
		count("  sent as a value", "SELECT count(*) FROM accounts WHERE owner = $1", name)
	}
}
