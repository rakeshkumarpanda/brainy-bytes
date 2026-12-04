package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"

	_ "modernc.org/sqlite"
)

var ErrFunds = errors.New("not enough money")

func transfer(ctx context.Context, db *sql.DB, from, to string, amount int) error {
	tx, err := db.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()

	var bal int
	if err := tx.QueryRowContext(ctx, "SELECT balance FROM accounts WHERE name = ?", from).Scan(&bal); err != nil {
		return err
	}
	if bal < amount {
		return ErrFunds
	}
	if _, err := tx.ExecContext(ctx, "UPDATE accounts SET balance = balance - ? WHERE name = ?", amount, from); err != nil {
		return err
	}
	if _, err := tx.ExecContext(ctx, "UPDATE accounts SET balance = balance + ? WHERE name = ?", amount, to); err != nil {
		return err
	}
	return tx.Commit()
}

func show(db *sql.DB) {
	rows, _ := db.Query("SELECT name, balance FROM accounts ORDER BY name")
	defer rows.Close()
	for rows.Next() {
		var n string
		var b int
		rows.Scan(&n, &b)
		fmt.Print(n, "=", b, " ")
	}
	fmt.Println()
}

func main() {
	ctx := context.Background()
	db, _ := sql.Open("sqlite", ":memory:")
	db.SetMaxOpenConns(1)
	db.Exec("CREATE TABLE accounts (name TEXT PRIMARY KEY, balance INTEGER)")
	db.Exec("INSERT INTO accounts VALUES ('asha', 1000), ('ravi', 200)")

	fmt.Println(transfer(ctx, db, "asha", "ravi", 500))
	show(db)
	fmt.Println(transfer(ctx, db, "ravi", "asha", 5000))
	show(db)
}
