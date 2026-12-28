package main

import (
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"

	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
	"github.com/labstack/echo/v5"
)

func main() {
	r := chi.NewRouter()
	r.Use(middleware.GetHead)
	r.Get("/accounts/{id}", func(w http.ResponseWriter, r *http.Request) { io.WriteString(w, "asha") })

	e := echo.NewWithConfig(echo.Config{Router: echo.NewRouter(echo.RouterConfig{AutoHandleHEAD: true}), Logger: slog.Default()})
	e.GET("/accounts/:id", func(c *echo.Context) error { return c.String(http.StatusOK, "asha") })

	for _, s := range []struct {
		name string
		h    http.Handler
	}{{"chi", r}, {"echo", e}} {
		srv := httptest.NewServer(s.h) // a real server, because it also cuts the body of a HEAD reply
		res, err := http.Head(srv.URL + "/accounts/1")
		if err != nil {
			panic(err)
		}
		body, _ := io.ReadAll(res.Body)
		fmt.Printf("%-5s HEAD %d, Content-Length %s, body of %d bytes\n", s.name, res.StatusCode, res.Header.Get("Content-Length"), len(body))
		res.Body.Close()
		srv.Close()
	}
}
