package main

import (
	"net/http"

	"github.com/labstack/echo/v5"
)

// This is how handlers looked for Echo v4. Only the import path was changed.
func hello(c echo.Context) error {
	c.Logger().Infof("hello %s", c.Param("name"))
	return c.JSON(http.StatusOK, map[string]string{"hello": c.Param("name")})
}

func main() {
	e := echo.New()
	e.HTTPErrorHandler = func(err error, c echo.Context) {
		c.String(http.StatusInternalServerError, err.Error())
	}
	e.GET("/hello/:name", hello)
	e.Logger.Fatal(e.Start(":8080"))
}
