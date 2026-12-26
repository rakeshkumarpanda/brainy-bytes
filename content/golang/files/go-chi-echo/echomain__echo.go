package main

import (
	"errors"
	"log/slog"
	"net/http"

	"github.com/labstack/echo/v5"
	"github.com/labstack/echo/v5/middleware"
)

type echoAPI struct{ bank Bank }

func (a echoAPI) getAccount(c *echo.Context) error {
	id, err := echo.PathParam[int64](c, "id")
	if err != nil {
		return echo.NewHTTPError(http.StatusBadRequest, "id must be a number")
	}
	acc, err := a.bank.Account(c.Request().Context(), id)
	if err != nil {
		return err // the error handler below knows what to do
	}
	return c.JSON(http.StatusOK, acc)
}

func (a echoAPI) postTransfer(c *echo.Context) error {
	key := c.Request().Header.Get("Idempotency-Key")
	if key == "" {
		return echo.NewHTTPError(http.StatusBadRequest, "send an Idempotency-Key header")
	}
	var in Transfer
	if err := c.Bind(&in); err != nil {
		return echo.NewHTTPError(http.StatusBadRequest, "the body is not readable JSON")
	}
	if p := in.problem(); p != "" {
		return echo.NewHTTPError(http.StatusUnprocessableEntity, p)
	}
	t, replay, err := a.bank.Transfer(c.Request().Context(), key, in)
	if err != nil {
		return err
	}
	if replay {
		c.Response().Header().Set("Idempotent-Replayed", "true")
	}
	return c.JSON(http.StatusCreated, t)
}

// onError is the only place where an error becomes a reply.
func onError(c *echo.Context, err error) {
	if r, _ := echo.UnwrapResponse(c.Response()); r != nil && r.Committed {
		return // the reply has begun, nothing can be changed any more
	}
	status, text := statusOf(err) // errors of the bank
	var he *echo.HTTPError
	if errors.As(err, &he) { // errors that a handler made
		status, text = he.Code, he.Message
	} else if code := echo.StatusCode(err); code != 0 { // errors of the router, such as 404 and 405
		status, text = code, http.StatusText(code)
	}
	if status == http.StatusInternalServerError {
		slog.Error("request failed", "err", err)
	}
	c.JSON(status, map[string]string{"error": text})
}

func newEcho(bank Bank) http.Handler {
	a := echoAPI{bank}
	e := echo.New()
	e.HTTPErrorHandler = onError
	e.Use(middleware.RequestID(), middleware.Recover(), middleware.BodyLimit(1<<20))
	e.GET("/accounts/:id", a.getAccount)
	e.POST("/transfers", a.postTransfer)
	return e
}
