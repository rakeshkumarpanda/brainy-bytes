package main

import (
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"

	"github.com/labstack/echo/v5"
)

// oldStyle was right in v4, where every error of the router was an *echo.HTTPError.
func oldStyle(c *echo.Context, err error) {
	code := http.StatusInternalServerError
	if he, ok := err.(*echo.HTTPError); ok {
		code = he.Code
	}
	c.String(code, http.StatusText(code))
}

func newStyle(c *echo.Context, err error) {
	code := echo.StatusCode(err) // works for every error that carries a status
	if code == 0 {
		code = http.StatusInternalServerError
	}
	c.String(code, http.StatusText(code))
}

func main() {
	for _, h := range []struct {
		name string
		f    echo.HTTPErrorHandler
	}{{"old style", oldStyle}, {"new style", newStyle}} {
		e := echo.New()
		e.HTTPErrorHandler = h.f
		e.GET("/own", func(c *echo.Context) error { return echo.NewHTTPError(http.StatusTeapot, "tea only") })
		e.GET("/wrapped", func(c *echo.Context) error {
			return fmt.Errorf("while making tea: %w", echo.NewHTTPError(http.StatusTeapot, "tea only"))
		})
		e.GET("/bug", func(c *echo.Context) error { return errors.New("disk full") })
		for _, path := range []string{"/own", "/wrapped", "/no-such-page", "/bug"} {
			rec := httptest.NewRecorder()
			e.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
			fmt.Printf("%-10s %-14s %d\n", h.name, path, rec.Code)
		}
	}
}
