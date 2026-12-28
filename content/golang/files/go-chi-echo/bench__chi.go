package main

import (
	"net/http"

	"github.com/go-chi/chi/v5"
)

// newChi uses the same handlers and the same middleware as newStd. Only the router is another one.
func newChi(bank Bank) http.Handler {
	a := api{bank}
	r := chi.NewRouter()
	r.Use(requestID, recoverer)
	r.NotFound(func(w http.ResponseWriter, _ *http.Request) {
		writeProblem(w, http.StatusNotFound, "no such page")
	})
	r.Get("/accounts/{id:[0-9]+}", a.getAccount)
	r.Route("/transfers", func(r chi.Router) {
		r.Post("/", a.postTransfer)
	})
	return r
}
