package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync"
)

type Book struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
	Year  int    `json:"year"`
}

type API struct {
	mu    sync.RWMutex
	books map[int]Book
	next  int
}

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(v)
}

func writeErr(w http.ResponseWriter, code int, msg string) {
	writeJSON(w, code, map[string]string{"error": msg})
}

func (a *API) create(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
	var b Book
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		writeErr(w, http.StatusBadRequest, "bad JSON")
		return
	}
	if strings.TrimSpace(b.Title) == "" {
		writeErr(w, http.StatusUnprocessableEntity, "title is required")
		return
	}
	a.mu.Lock()
	a.next++
	b.ID = a.next
	a.books[b.ID] = b
	a.mu.Unlock()
	w.Header().Set("Location", "/books/"+strconv.Itoa(b.ID))
	writeJSON(w, http.StatusCreated, b)
}

func (a *API) get(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil {
		writeErr(w, http.StatusBadRequest, "id must be a number")
		return
	}
	a.mu.RLock()
	b, ok := a.books[id]
	a.mu.RUnlock()
	if !ok {
		writeErr(w, http.StatusNotFound, "not found")
		return
	}
	writeJSON(w, http.StatusOK, b)
}

func (a *API) remove(w http.ResponseWriter, r *http.Request) {
	id, _ := strconv.Atoi(r.PathValue("id"))
	a.mu.Lock()
	delete(a.books, id)
	a.mu.Unlock()
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	a := &API{books: map[int]Book{}}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /books", a.create)
	mux.HandleFunc("GET /books/{id}", a.get)
	mux.HandleFunc("DELETE /books/{id}", a.remove)

	do := func(method, path, body string) {
		rec := httptest.NewRecorder()
		mux.ServeHTTP(rec, httptest.NewRequest(method, path, strings.NewReader(body)))
		out, _ := io.ReadAll(rec.Body)
		fmt.Printf("%-6s %-9s %d %s %s\n", method, path, rec.Code, rec.Header().Get("Location"), strings.TrimSpace(string(out)))
	}
	do("POST", "/books", `{"title": "Go in Action", "year": 2015}`)
	do("POST", "/books", `{"title": " "}`)
	do("POST", "/books", `not json`)
	do("GET", "/books/1", "")
	do("GET", "/books/x", "")
	do("DELETE", "/books/1", "")
	do("GET", "/books/1", "")
}
