package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func needKey(c *gin.Context) {
	if c.GetHeader("X-Staff-Key") != "open-sesame" {
		c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "staff only"})
	}
}

func page(name string) gin.HandlerFunc {
	return func(c *gin.Context) { c.JSON(http.StatusOK, gin.H{"page": name}) }
}

func main() {
	r := gin.New()
	admin := r.Group("/admin")

	admin.GET("/report", page("the sales report")) // written before Use
	admin.Use(needKey)
	admin.GET("/staff", page("the staff list")) // written after Use

	serve(r)
}
