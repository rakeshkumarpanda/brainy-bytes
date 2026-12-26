package main

import (
	"net/http/httptest"
	"strings"
	"testing"
)

func FuzzCreateBook(f *testing.F) {
	f.Add(`{"title":"Go","year":2015}`)
	f.Add(`{"title":`)
	f.Fuzz(func(t *testing.T, body string) {
		rec := httptest.NewRecorder()
		NewRouter(newMemStore()).ServeHTTP(rec, httptest.NewRequest("POST", "/books", strings.NewReader(body)))
		if rec.Code != 201 && rec.Code != 400 && rec.Code != 422 {
			t.Fatalf("body %q gave %d", body, rec.Code)
		}
	})
}
