package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"log"

	_ "modernc.org/sqlite"
)

func main() {
	ctx := context.Background()
	db, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(1)
	if err := db.PingContext(ctx); err != nil {
		log.Fatal(err)
	}

	db.ExecContext(ctx, `CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price INTEGER NOT NULL)`)
	for _, p := range []struct {
		name  string
		price int
	}{{"Tea", 15}, {"Samosa", 20}, {"Lassi", 45}} {
		res, err := db.ExecContext(ctx, "INSERT INTO products (name, price) VALUES (?, ?)", p.name, p.price)
		if err != nil {
			log.Fatal(err)
		}
		id, _ := res.LastInsertId()
		fmt.Println("inserted", id, p.name)
	}

	rows, err := db.QueryContext(ctx, "SELECT id, name, price FROM products WHERE price < ? ORDER BY price", 40)
	if err != nil {
		log.Fatal(err)
	}
	defer rows.Close()
	for rows.Next() {
		var id, price int
		var name string
		if err := rows.Scan(&id, &name, &price); err != nil {
			log.Fatal(err)
		}
		fmt.Printf("%d %-7s %d\n", id, name, price)
	}
	if err := rows.Err(); err != nil {
		log.Fatal(err)
	}

	var name string
	err = db.QueryRowContext(ctx, "SELECT name FROM products WHERE id = ?", 99).Scan(&name)
	fmt.Println(errors.Is(err, sql.ErrNoRows))

	res, _ := db.ExecContext(ctx, "UPDATE products SET price = price + 5 WHERE price < ?", 30)
	n, _ := res.RowsAffected()
	fmt.Println("updated rows:", n)
}
