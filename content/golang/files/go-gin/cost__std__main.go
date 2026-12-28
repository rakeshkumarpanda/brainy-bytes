package main

import (
	"fmt"
	"net/http"
)

func main() {
	http.HandleFunc("GET /ping", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "pong") })
	http.ListenAndServe(":8080", nil)
}
