package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"

	"github.com/gin-gonic/gin"
	"github.com/go-chi/chi/v5"
)

func old() http.Handler { // the service as it is today
	r := gin.New()
	for _, p := range []string{"/accounts/:id", "/transfers/:id", "/reports/:id"} {
		r.GET(p, func(c *gin.Context) { c.String(http.StatusOK, "gin  answers "+c.Request.URL.Path) })
	}
	return r
}

func main() {
	gin.SetMode(gin.ReleaseMode)
	front := chi.NewRouter()
	// routes that have moved already
	front.Get("/accounts/{id}", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, "chi  answers "+r.URL.Path)
	})
	// everything else goes to the old router
	front.Mount("/", old())

	for _, path := range []string{"/accounts/1", "/transfers/1", "/reports/1", "/nothing"} {
		rec := httptest.NewRecorder()
		front.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
		fmt.Println(rec.Code, rec.Body)
	}
}
