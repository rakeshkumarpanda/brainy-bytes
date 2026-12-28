package main

import (
	"encoding/json"
	"net/http"
	"strings"
)

type SignUp struct {
	Name  string `json:"name"`
	Email string `json:"email"`
	Plan  string `json:"plan"`
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /signups", func(w http.ResponseWriter, r *http.Request) {
		var in SignUp
		if err := json.NewDecoder(r.Body).Decode(&in); err != nil {
			http.Error(w, "the body is not valid JSON", http.StatusBadRequest)
			return
		}
		if in.Name == "" {
			http.Error(w, "name is required", http.StatusUnprocessableEntity)
			return
		}
		if !strings.Contains(in.Email, "@") {
			http.Error(w, "email is not valid", http.StatusUnprocessableEntity)
			return
		}
		if in.Plan != "free" && in.Plan != "pro" {
			http.Error(w, "plan must be free or pro", http.StatusUnprocessableEntity)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusCreated)
		json.NewEncoder(w).Encode(map[string]string{"name": in.Name, "plan": in.Plan})
	})
	serve(mux)
}
