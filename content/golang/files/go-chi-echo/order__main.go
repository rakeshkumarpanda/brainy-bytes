package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"

	"github.com/go-chi/chi/v5"
)

func guard(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("X-Key") != "staff" {
			http.Error(w, "staff only", http.StatusUnauthorized)
			return
		}
		next.ServeHTTP(w, r)
	})
}

func ok(text string) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) { fmt.Fprintf(w, "%s, id=%s", text, r.PathValue("id")) }
}

func ask(h http.Handler, path, key string) {
	req := httptest.NewRequest("GET", path, nil)
	req.Header.Set("X-Key", key)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	fmt.Printf("GET %-22s key=%-6q %d %q\n", path, key, rec.Code, rec.Body.String())
}

func main() {
	r := chi.NewRouter()
	r.Get("/accounts/{id}", ok("account"))
	r.Group(func(r chi.Router) { // a corridor without a prefix
		r.Use(guard)
		r.Get("/reports/{id}", ok("report"))
	})
	r.With(guard).Get("/accounts/{id}/notes", ok("notes")) // for one route
	ask(r, "/accounts/7", "")
	ask(r, "/reports/3", "")
	ask(r, "/reports/3", "staff")
	ask(r, "/accounts/7/notes", "")

	fmt.Println("and now Use after a route:")
	defer func() { fmt.Println("panic:", recover()) }()
	late := chi.NewRouter()
	late.Get("/report", ok("report"))
	late.Use(guard)
}
