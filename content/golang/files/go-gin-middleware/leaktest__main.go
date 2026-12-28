package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func salaries(c *gin.Context) {
	if c.GetHeader("X-Role") != "boss" {
		c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "only for the boss"})
		// the return is missing here
	}
	c.JSON(http.StatusOK, gin.H{"asha": 90000, "ravi": 85000})
}

func router() *gin.Engine {
	r := gin.New()
	r.GET("/salaries", salaries)
	return r
}

func main() { router().Run() }
