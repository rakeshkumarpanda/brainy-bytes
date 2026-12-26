package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

// probe is a ResponseWriter that keeps the status and the headers and drops the text.
type probe struct {
	head   http.Header
	status int
}

func (p *probe) Header() http.Header         { return p.head }
func (p *probe) Write(b []byte) (int, error) { return len(b), nil }
func (p *probe) WriteHeader(status int)      { p.status = status }

// jsonErrors answers in JSON when no pattern of the mux fits.
func jsonErrors(mux *http.ServeMux) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		h, pattern := mux.Handler(r)
		if pattern != "" {
			mux.ServeHTTP(w, r)
			return
		}
		p := &probe{head: http.Header{}}
		h.ServeHTTP(p, r) // the mux knows if it is a 404 or a 405
		if allow := p.head.Get("Allow"); allow != "" {
			w.Header().Set("Allow", allow)
		}
		writeProblem(w, p.status, strings.ToLower(http.StatusText(p.status)))
	})
}

func TestJSONErrors(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /accounts/{id}", api{newMemBank()}.getAccount)
	h := jsonErrors(mux)
	for _, c := range []struct{ method, path, want, allow string }{
		{"GET", "/accounts/1", `200 {"id":1,"owner":"asha","balance":100}`, ""},
		{"GET", "/nothing", `404 {"error":"not found"}`, ""},
		{"DELETE", "/accounts/1", `405 {"error":"method not allowed"}`, "GET, HEAD"},
	} {
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, httptest.NewRequest(c.method, c.path, nil))
		got := fmt.Sprintf("%d %s", rec.Code, strings.TrimSpace(rec.Body.String()))
		if got != c.want || rec.Header().Get("Allow") != c.allow {
			t.Errorf("%s %s: got %s, Allow %q", c.method, c.path, got, rec.Header().Get("Allow"))
		}
		t.Log(c.method, c.path, got, rec.Header().Get("Allow"))
	}
}
