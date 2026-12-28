package main

import (
	"errors"
	"net/http"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

// SQLSTATE codes from the PostgreSQL docs, appendix A
const (
	uniqueViolation     = "23505"
	foreignKeyViolation = "23503"
	checkViolation      = "23514"
)

// statusOf turns a database error into an HTTP status and a message that is safe to show.
func statusOf(err error) (int, string) {
	if errors.Is(err, pgx.ErrNoRows) {
		return http.StatusNotFound, "account not found"
	}
	var pg *pgconn.PgError
	if errors.As(err, &pg) {
		switch pg.Code {
		case uniqueViolation:
			return http.StatusConflict, "that owner already has an account"
		case foreignKeyViolation:
			return http.StatusNotFound, "account not found"
		case checkViolation:
			return http.StatusUnprocessableEntity, "insufficient funds or bad amount"
		}
	}
	return http.StatusInternalServerError, "internal error"
}
