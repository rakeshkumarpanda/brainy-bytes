package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"reflect"
	"strings"
	"testing"
)

var routers = []struct {
	name string
	make func(Bank) http.Handler
}{{"stdlib", newStd}, {"chi", newChi}, {"echo", newEcho}, {"gin", newGin}}

// The promises of our API. They name no router.
var contract = []struct {
	name, method, path, key, body string
	status                        int
	want                          string
}{
	{"an account", "GET", "/accounts/1", "", "", 200, `{"id":1,"owner":"asha","balance":100}`},
	{"no such account", "GET", "/accounts/9", "", "", 404, `{"error":"account not found"}`},
	{"no key", "POST", "/transfers", "", `{"from":1,"to":2,"amount":30}`, 400, `{"error":"send an Idempotency-Key header"}`},
	{"broken JSON", "POST", "/transfers", "k0", `{"from":`, 400, `{"error":"the body is not readable JSON"}`},
	{"amount zero", "POST", "/transfers", "k0", `{"from":1,"to":2,"amount":0}`, 422, `{"error":"from, to and a positive amount are required"}`},
	{"a transfer", "POST", "/transfers", "k1", `{"from":1,"to":2,"amount":30}`, 201, `{"id":1,"from":1,"to":2,"amount":30}`},
	{"the same again", "POST", "/transfers", "k1", `{"from":1,"to":2,"amount":30}`, 201, `{"id":1,"from":1,"to":2,"amount":30}`},
	{"moved only once", "GET", "/accounts/1", "", "", 200, `{"id":1,"owner":"asha","balance":70}`},
	{"too much", "POST", "/transfers", "k2", `{"from":1,"to":2,"amount":500}`, 422, `{"error":"insufficient funds"}`},
}

func TestContract(t *testing.T) {
	for _, r := range routers {
		t.Run(r.name, func(t *testing.T) {
			h := r.make(newMemBank()) // one bank for all steps, they build on each other
			for _, c := range contract {
				req := httptest.NewRequest(c.method, c.path, strings.NewReader(c.body))
				req.Header.Set("Content-Type", "application/json")
				if c.key != "" {
					req.Header.Set("Idempotency-Key", c.key)
				}
				rec := httptest.NewRecorder()
				h.ServeHTTP(rec, req)
				if rec.Code != c.status || !sameJSON(rec.Body.String(), c.want) {
					t.Errorf("%s: got %d %s, want %d %s", c.name, rec.Code, rec.Body, c.status, c.want)
				}
				if rec.Result().Header.Get("X-Request-ID") == "" {
					t.Errorf("%s: no X-Request-ID", c.name)
				}
			}
		})
	}
}

func sameJSON(a, b string) bool {
	var x, y any
	return json.Unmarshal([]byte(a), &x) == nil && json.Unmarshal([]byte(b), &y) == nil && reflect.DeepEqual(x, y)
}
