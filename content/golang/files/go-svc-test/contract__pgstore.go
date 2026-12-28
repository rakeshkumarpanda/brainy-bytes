package main

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

const schema = `CREATE TABLE IF NOT EXISTS books (
    id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title text NOT NULL CHECK (title <> ''),
    year  int  NOT NULL CHECK (year BETWEEN 1450 AND 2026)
)`

// PGStore keeps books in PostgreSQL.
type PGStore struct{ pool *pgxpool.Pool }

func (s *PGStore) Create(ctx context.Context, b Book) (Book, error) {
	err := s.pool.QueryRow(ctx, "INSERT INTO books (title, year) VALUES ($1, $2) RETURNING id", b.Title, b.Year).Scan(&b.ID)
	return b, err
}

func (s *PGStore) Get(ctx context.Context, id int64) (Book, error) {
	var b Book
	err := s.pool.QueryRow(ctx, "SELECT id, title, year FROM books WHERE id = $1", id).Scan(&b.ID, &b.Title, &b.Year)
	if errors.Is(err, pgx.ErrNoRows) {
		return Book{}, ErrNotFound
	}
	return b, err
}
