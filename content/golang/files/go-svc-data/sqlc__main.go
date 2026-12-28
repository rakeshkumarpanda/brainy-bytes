package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"

	"example.com/bank/db"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE accounts (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, owner text NOT NULL UNIQUE, balance bigint NOT NULL CHECK (balance >= 0), created_at timestamptz NOT NULL DEFAULT now())")

	q := db.New(pool)
	a, err := q.CreateAccount(ctx, db.CreateAccountParams{Owner: "asha", Balance: 100})
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("created %d %s %d\n", a.ID, a.Owner, a.Balance)

	a, _ = q.AddBalance(ctx, db.AddBalanceParams{ID: a.ID, Amount: 25})
	fmt.Println("after +25:", a.Balance)

	_, err = q.GetAccount(ctx, 99)
	fmt.Println("account 99:", err, "| is ErrNoRows:", errors.Is(err, pgx.ErrNoRows))

	all, _ := q.ListAccounts(ctx)
	fmt.Println("accounts:", len(all))
}
