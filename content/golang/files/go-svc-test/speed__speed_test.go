package main

import (
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestSpeed(t *testing.T) {
	measure := func(name string, s BookStore) {
		r := NewRouter(s)
		start := time.Now()
		for range 2000 {
			req := httptest.NewRequest("POST", "/books", strings.NewReader(`{"title":"Go","year":2015}`))
			rec := httptest.NewRecorder()
			r.ServeHTTP(rec, req)
			if rec.Code != 201 {
				t.Fatal(rec.Code, rec.Body)
			}
		}
		fmt.Printf("%s: %d microseconds for one call\n", name, time.Since(start).Microseconds()/2000)
	}
	measure("memory fake", newMemStore())
	measure("PostgreSQL ", &PGStore{pool: newTestPool(t)})
}
