package main

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"os"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// newTestPool gives each test its own empty schema on the real database, and drops it at the end.
func newTestPool(t *testing.T) *pgxpool.Pool {
	t.Helper()
	url := os.Getenv("DATABASE_URL")
	if url == "" || testing.Short() {
		t.Skip("needs DATABASE_URL, and not -short")
	}
	ctx := t.Context()
	admin, err := pgx.Connect(ctx, url)
	if err != nil {
		t.Fatal(err)
	}
	defer admin.Close(ctx)
	name := fmt.Sprintf("test_%d", time.Now().UnixNano())
	if _, err := admin.Exec(ctx, "CREATE SCHEMA "+name); err != nil {
		t.Fatal(err)
	}

	cfg, err := pgxpool.ParseConfig(url)
	if err != nil {
		t.Fatal(err)
	}
	cfg.ConnConfig.RuntimeParams["search_path"] = name
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		pool.Close()
		c, err := pgx.Connect(context.Background(), url)
		if err == nil {
			c.Exec(context.Background(), "DROP SCHEMA "+name+" CASCADE")
			c.Close(context.Background())
		}
	})
	if _, err := pool.Exec(ctx, schema); err != nil {
		t.Fatal(err)
	}
	return pool
}

func TestPGStore(t *testing.T) {
	t.Parallel()
	s := &PGStore{pool: newTestPool(t)}
	ctx := t.Context()
	b, err := s.Create(ctx, Book{Title: "Learning Go", Year: 2021})
	if err != nil || b.ID != 1 {
		t.Fatalf("create: %v %+v", err, b)
	}
	got, err := s.Get(ctx, b.ID)
	if err != nil || got != b {
		t.Fatalf("get: %v %+v", err, got)
	}
	if _, err := s.Get(ctx, 42); !errors.Is(err, ErrNotFound) {
		t.Fatalf("missing: got %v, want ErrNotFound", err)
	}
}

func TestPGCheckConstraint(t *testing.T) {
	t.Parallel()
	s := &PGStore{pool: newTestPool(t)}
	// the handler checks the year, but the database must refuse it too, in case another caller forgets
	if _, err := s.Create(t.Context(), Book{Title: "Old", Year: 1400}); err == nil {
		t.Fatal("the database accepted year 1400")
	}
}

func TestAPIWithPostgres(t *testing.T) {
	t.Parallel()
	r := NewRouter(&PGStore{pool: newTestPool(t)})
	if rec := do(t, r, "POST", "/books", `{"title":"Go","year":2015}`); rec.Code != http.StatusCreated {
		t.Fatalf("got %d %s", rec.Code, rec.Body)
	}
	if rec := do(t, r, "GET", "/books/1", ""); rec.Code != http.StatusOK {
		t.Fatalf("got %d %s", rec.Code, rec.Body)
	}
}
