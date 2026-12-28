package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"

	"github.com/gin-gonic/gin"
)

func main() {
	later := make(chan bool)
	done := make(chan bool)

	r := gin.New()
	r.GET("/orders/:id", func(c *gin.Context) {
		if c.Param("id") == "1" {
			safe := c.Copy()
			go func() { // work that goes on after the reply
				<-later
				fmt.Println("c.Param in the goroutine:   ", c.Param("id"))
				fmt.Println("copy.Param in the goroutine:", safe.Param("id"))
				done <- true
			}()
		}
		c.Status(http.StatusAccepted)
	})

	for _, path := range []string{"/orders/1", "/orders/2"} {
		rec := httptest.NewRecorder()
		r.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
		fmt.Println("answered", path, rec.Code)
	}
	later <- true
	<-done
}
