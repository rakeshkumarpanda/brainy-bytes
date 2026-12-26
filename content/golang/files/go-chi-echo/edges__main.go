package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"

	"github.com/gin-gonic/gin"
)

func main() {
	gin.SetMode(gin.ReleaseMode)
	routers := []struct {
		name string
		h    http.Handler
	}{{"stdlib", newStd(newMemBank())}, {"chi", newChi(newMemBank())}, {"echo", newEcho(newMemBank())}, {"gin", newGin(newMemBank())}}

	for _, q := range [][2]string{{"GET", "/nothing"}, {"DELETE", "/transfers"}, {"GET", "/accounts/1/"}, {"GET", "/accounts/1/notes"}, {"HEAD", "/accounts/1"}, {"GET", "/accounts/abc"}, {"GET", "//accounts/1"}} {
		fmt.Println(q[0], q[1])
		for _, r := range routers {
			rec := httptest.NewRecorder()
			r.h.ServeHTTP(rec, httptest.NewRequest(q[0], "http://bank.test"+q[1], nil))
			res := rec.Result()
			extra := ""
			for _, k := range []string{"Allow", "Location"} {
				if v := res.Header.Get(k); v != "" {
					extra += " " + k + ": " + v
				}
			}
			fmt.Printf("  %-7s %d %s%s\n", r.name, rec.Code, strings.TrimSpace(rec.Body.String()), extra)
		}
	}

	fmt.Println("POST /transfers with JSON, but without saying so")
	for _, r := range routers {
		req := httptest.NewRequest("POST", "/transfers", strings.NewReader(`{"from":1,"to":2,"amount":30}`))
		req.Header.Set("Content-Type", "application/x-www-form-urlencoded") // what curl -d sends
		req.Header.Set("Idempotency-Key", "k9")
		rec := httptest.NewRecorder()
		r.h.ServeHTTP(rec, req)
		fmt.Printf("  %-7s %d %s\n", r.name, rec.Code, strings.TrimSpace(rec.Body.String()))
	}
}
