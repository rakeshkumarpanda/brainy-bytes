package main

import (
	"errors"
	"net/http"
	"reflect"
	"strings"

	"github.com/gin-gonic/gin"
	"github.com/gin-gonic/gin/binding"
	"github.com/go-playground/validator/v10"
)

type SignUp struct {
	Name  string `json:"name" binding:"required,min=2,max=40"`
	Email string `json:"email" binding:"required,email"`
	Age   int    `json:"age" binding:"omitempty,gte=13,lte=130"`
	Plan  string `json:"plan" binding:"required,oneof=free pro team"`
}

type PageQuery struct {
	Page int `form:"page,default=1" binding:"gte=1"`
	Size int `form:"size,default=20" binding:"gte=1,lte=100"`
}

type UserURI struct {
	ID int `uri:"id" binding:"required,gt=0"`
}

type fieldErr struct {
	Field string `json:"field"`
	Rule  string `json:"rule"`
}

// bad answers 400 for a body that cannot be read and 422 for rules that are broken.
func bad(c *gin.Context, err error) {
	var ve validator.ValidationErrors
	if errors.As(err, &ve) {
		out := make([]fieldErr, 0, len(ve))
		for _, fe := range ve {
			out = append(out, fieldErr{Field: fe.Field(), Rule: fe.Tag()})
		}
		c.JSON(http.StatusUnprocessableEntity, gin.H{"errors": out})
		return
	}
	c.JSON(http.StatusBadRequest, gin.H{"error": "the request could not be read"})
}

func main() {
	// report the json name of a field, not the Go name
	if v, ok := binding.Validator.Engine().(*validator.Validate); ok {
		v.RegisterTagNameFunc(func(f reflect.StructField) string {
			for _, tag := range []string{"json", "form", "uri"} {
				if name := strings.Split(f.Tag.Get(tag), ",")[0]; name != "" && name != "-" {
					return name
				}
			}
			return f.Name
		})
	}

	r := gin.New()
	r.POST("/signups", func(c *gin.Context) {
		var in SignUp
		if err := c.ShouldBindJSON(&in); err != nil {
			bad(c, err)
			return
		}
		c.JSON(http.StatusCreated, gin.H{"name": in.Name, "plan": in.Plan})
	})
	r.GET("/users/:id/posts", func(c *gin.Context) {
		var u UserURI
		var q PageQuery
		if err := c.ShouldBindUri(&u); err != nil {
			bad(c, err)
			return
		}
		if err := c.ShouldBindQuery(&q); err != nil {
			bad(c, err)
			return
		}
		c.JSON(http.StatusOK, gin.H{"user": u.ID, "page": q.Page, "size": q.Size})
	})
	serve(r)
}
