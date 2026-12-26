package main

import (
	"os"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
)

// one table for all tests, and nobody cleans up
func open(t *testing.T) *pgxpool.Pool {
	pool, err := pgxpool.New(t.Context(), os.Getenv("DATABASE_URL"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	pool.Exec(t.Context(), "CREATE TABLE IF NOT EXISTS books (title text)")
	return pool
}

func TestShopStartsEmpty(t *testing.T) {
	var n int
	open(t).QueryRow(t.Context(), "SELECT count(*) FROM books").Scan(&n)
	if n != 0 {
		t.Fatalf("got %d books, want 0", n)
	}
}

func TestAddBook(t *testing.T) {
	if _, err := open(t).Exec(t.Context(), "INSERT INTO books VALUES ('Learning Go')"); err != nil {
		t.Fatal(err)
	}
}
