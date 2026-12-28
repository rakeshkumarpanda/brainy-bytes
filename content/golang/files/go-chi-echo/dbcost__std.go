package main

import (
	"crypto/rand"
	"encoding/json"
	"log/slog"
	"net/http"
	"strconv"
)

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(v); err != nil {
		slog.Warn("reply not written", "err", err)
	}
}

func writeProblem(w http.ResponseWriter, status int, text string) {
	writeJSON(w, status, map[string]string{"error": text})
}

func readJSON(w http.ResponseWriter, r *http.Request, v any) bool {
	r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
	if err := json.NewDecoder(r.Body).Decode(v); err != nil {
		writeProblem(w, http.StatusBadRequest, "the body is not readable JSON")
		return false
	}
	return true
}

// api has the handlers in the form of the standard library.
type api struct{ bank Bank }

func (a api) getAccount(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.ParseInt(r.PathValue("id"), 10, 64)
	if err != nil {
		writeProblem(w, http.StatusBadRequest, "id must be a number")
		return
	}
	acc, err := a.bank.Account(r.Context(), id)
	if err != nil {
		status, text := statusOf(err)
		writeProblem(w, status, text)
		return
	}
	writeJSON(w, http.StatusOK, acc)
}

func (a api) postTransfer(w http.ResponseWriter, r *http.Request) {
	key := r.Header.Get("Idempotency-Key")
	if key == "" {
		writeProblem(w, http.StatusBadRequest, "send an Idempotency-Key header")
		return
	}
	var in Transfer
	if !readJSON(w, r, &in) {
		return
	}
	if p := in.problem(); p != "" {
		writeProblem(w, http.StatusUnprocessableEntity, p)
		return
	}
	t, replay, err := a.bank.Transfer(r.Context(), key, in)
	if err != nil {
		status, text := statusOf(err)
		writeProblem(w, status, text)
		return
	}
	if replay {
		w.Header().Set("Idempotent-Replayed", "true")
	}
	writeJSON(w, http.StatusCreated, t)
}

// requestID and recoverer are middleware in the standard form: a handler goes in and a handler comes out.
func requestID(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		id := r.Header.Get("X-Request-ID")
		if id == "" {
			id = rand.Text()
		}
		w.Header().Set("X-Request-ID", id)
		next.ServeHTTP(w, r)
	})
}

func recoverer(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer func() {
			if v := recover(); v != nil {
				slog.Error("panic", "value", v)
				writeProblem(w, http.StatusInternalServerError, "internal error")
			}
		}()
		next.ServeHTTP(w, r)
	})
}

func newStd(bank Bank) http.Handler {
	a := api{bank}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /accounts/{id}", a.getAccount)
	mux.HandleFunc("POST /transfers", a.postTransfer)
	return requestID(recoverer(mux))
}
