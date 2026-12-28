package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
)

func main() {
	mux := http.NewServeMux()
	page := func(w http.ResponseWriter, r *http.Request) {}
	for _, p := range []string{
		"GET /accounts/{id}",
		"GET /accounts/me",
		"POST /accounts",
		"GET /files/{path...}",
		"GET /{$}",
		"/",
	} {
		mux.HandleFunc(p, page)
	}
	for _, q := range [][2]string{
		{"GET", "/accounts/7"}, {"GET", "/accounts/me"}, {"DELETE", "/accounts/7"}, {"GET", "/files/2026/dec/a.pdf"}, {"GET", "/"}, {"GET", "/other"},
	} {
		_, pattern := mux.Handler(httptest.NewRequest(q[0], q[1], nil))
		fmt.Printf("%-6s %-22s goes to %s\n", q[0], q[1], pattern)
	}

	defer func() { fmt.Println("panic:", recover()) }()
	mux.HandleFunc("GET /{kind}/me", page)
}
