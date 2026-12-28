package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func main() {
	r := gin.New()
	r.Use(gin.Recovery())
	r.POST("/login", Login)

	api := r.Group("/api", Auth())
	{
		api.GET("/me", func(c *gin.Context) {
			c.JSON(http.StatusOK, gin.H{"user": c.GetString("user"), "role": c.GetString("role")})
		})
		api.GET("/users/:owner/orders", func(c *gin.Context) {
			owner := c.Param("owner")
			if owner != c.GetString("user") && c.GetString("role") != "admin" {
				c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "not your orders"})
				return
			}
			c.JSON(http.StatusOK, gin.H{"owner": owner, "orders": []int{7, 9}})
		})
		admin := api.Group("/admin", RequireRole("admin"))
		admin.DELETE("/orders/:id", func(c *gin.Context) { c.Status(http.StatusNoContent) })
	}
	serve(r)
}
