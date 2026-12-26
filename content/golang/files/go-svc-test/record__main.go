package main

import (
	"fmt"
	"log"
	"net/http"
	"net/http/httptest"

	"github.com/gin-gonic/gin"
)

func router() *gin.Engine {
	r := gin.New()
	r.GET("/books", func(c *gin.Context) {
		c.JSON(http.StatusOK, []string{"Learning Go", "Go in Action"})
		c.Header("X-Total", "2") // too late, the reply is on its way
	})
	return r
}

func main() {
	// a call without any network
	req := httptest.NewRequest("GET", "/books", nil)
	rec := httptest.NewRecorder()
	router().ServeHTTP(rec, req)
	fmt.Println("status and body:", rec.Code, rec.Body)
	fmt.Printf("rec.Header():          X-Total = %q\n", rec.Header().Get("X-Total"))
	fmt.Printf("rec.Result().Header:   X-Total = %q\n", rec.Result().Header.Get("X-Total"))

	// the same router behind a real port
	srv := httptest.NewServer(router())
	defer srv.Close()
	res, err := http.Get(srv.URL + "/books")
	if err != nil {
		log.Fatal(err)
	}
	defer res.Body.Close()
	fmt.Printf("a client on the port:  X-Total = %q\n", res.Header.Get("X-Total"))
}
