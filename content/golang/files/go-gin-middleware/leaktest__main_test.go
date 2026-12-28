package main

import (
	"net/http/httptest"
	"testing"
)

func TestSalariesAreClosed(t *testing.T) {
	rec := httptest.NewRecorder()
	router().ServeHTTP(rec, httptest.NewRequest("GET", "/salaries", nil))
	if rec.Code != 403 {
		t.Errorf("status %d, want 403", rec.Code)
	}
	if got, want := rec.Body.String(), `{"error":"only for the boss"}`; got != want {
		t.Errorf("body %s", got)
	}
}
