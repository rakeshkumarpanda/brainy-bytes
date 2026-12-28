package main

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
)

func init() { gin.SetMode(gin.TestMode) }

// do sends one request to the router and returns the recorded reply.
func do(t *testing.T, h http.Handler, method, path, body string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest(method, path, strings.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func TestCreateBook(t *testing.T) {
	tests := []struct {
		name string
		body string
		want int
	}{
		{"good book", `{"title":"Go","year":2015}`, http.StatusCreated},
		{"empty title", `{"title":"","year":2015}`, http.StatusUnprocessableEntity},
		{"spaces only title", `{"title":"   ","year":2015}`, http.StatusUnprocessableEntity},
		{"year too old", `{"title":"Old","year":1400}`, http.StatusUnprocessableEntity},
		{"year 1450 is the first allowed", `{"title":"Bible","year":1450}`, http.StatusCreated},
		{"year 2027 is in the future", `{"title":"Soon","year":2027}`, http.StatusUnprocessableEntity},
		{"missing year", `{"title":"No year"}`, http.StatusUnprocessableEntity},
		{"title of 200 characters", `{"title":"` + strings.Repeat("é", 200) + `","year":2015}`, http.StatusCreated},
		{"title of 201 characters", `{"title":"` + strings.Repeat("é", 201) + `","year":2015}`, http.StatusUnprocessableEntity},
		{"a list instead of an object", `[{"title":"Go","year":2015}]`, http.StatusBadRequest},
		{"broken JSON", `{"title":`, http.StatusBadRequest},
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()
			rec := do(t, NewRouter(newMemStore()), "POST", "/books", tc.body)
			if rec.Code != tc.want {
				t.Fatalf("got %d, want %d, body %s", rec.Code, tc.want, rec.Body)
			}
		})
	}
}

func TestCreateThenGet(t *testing.T) {
	r := NewRouter(newMemStore())
	rec := do(t, r, "POST", "/books", `{"title":"Learning Go","year":2021}`)
	if got := rec.Header().Get("Location"); got != "/books/1" {
		t.Fatalf("Location = %q, want /books/1", got)
	}
	rec = do(t, r, "GET", "/books/1", "")
	var b Book
	if err := json.Unmarshal(rec.Body.Bytes(), &b); err != nil || b.Title != "Learning Go" {
		t.Fatalf("got %d %s", rec.Code, rec.Body)
	}
	if rec := do(t, r, "GET", "/books/2", ""); rec.Code != http.StatusNotFound {
		t.Fatalf("missing book: got %d, want 404", rec.Code)
	}
}

// failStore is a fake that always fails, to test the error path.
type failStore struct{}

func (failStore) Create(context.Context, Book) (Book, error) {
	return Book{}, errors.New("dial tcp 10.0.0.5:5432: connection refused")
}
func (failStore) Get(context.Context, int64) (Book, error) { return Book{}, errors.New("timeout") }

func TestStoreErrorIsHidden(t *testing.T) {
	rec := do(t, NewRouter(failStore{}), "POST", "/books", `{"title":"Go","year":2015}`)
	if rec.Code != http.StatusInternalServerError {
		t.Fatalf("got %d, want 500", rec.Code)
	}
	if strings.Contains(rec.Body.String(), "10.0.0.5") {
		t.Fatalf("the reply leaks the database address: %s", rec.Body)
	}
}

// TestOverHTTP starts a real HTTP server on a free local port and uses a real client.
func TestOverHTTP(t *testing.T) {
	srv := httptest.NewServer(NewRouter(newMemStore()))
	defer srv.Close()
	res, err := http.Post(srv.URL+"/books", "application/json", strings.NewReader(`{"title":"Go","year":2015}`))
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusCreated || res.Header.Get("Content-Type") != "application/json; charset=utf-8" {
		t.Fatalf("got %d %q", res.StatusCode, res.Header.Get("Content-Type"))
	}
}
