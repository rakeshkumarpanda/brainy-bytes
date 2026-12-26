package main

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
)

// Nobody listens on port 1, so this is a database that is down.
func TestHealthWithoutDatabase(t *testing.T) {
	pool, err := pgxpool.New(context.Background(), "postgres://bank@127.0.0.1:1/bank?connect_timeout=1")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	h := &health{pool: pool}
	ask := func(f http.HandlerFunc) int {
		rec := httptest.NewRecorder()
		f(rec, httptest.NewRequest("GET", "/", nil))
		return rec.Code
	}
	if got := ask(h.livez); got != http.StatusOK {
		t.Errorf("livez = %d, want 200: a restart would not repair the database", got)
	}
	if got := ask(h.readyz); got != http.StatusServiceUnavailable {
		t.Errorf("readyz = %d, want 503", got)
	}
	t.Log("livez", ask(h.livez), "readyz", ask(h.readyz))
}
