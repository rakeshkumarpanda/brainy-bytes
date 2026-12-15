package main

import (
	"embed"
	"fmt"
	"html/template"
	"io/fs"
	"net/http"
	"net/http/httptest"
	"strings"
)

//go:embed version.txt
var version string

//go:embed templates/*.tmpl
var templateFiles embed.FS

//go:embed static
var staticFiles embed.FS

var pages = template.Must(template.ParseFS(templateFiles, "templates/*.tmpl"))

func main() {
	fmt.Println("version:", strings.TrimSpace(version))
	fs.WalkDir(staticFiles, ".", func(path string, d fs.DirEntry, err error) error {
		fmt.Println("embedded:", path)
		return nil
	})

	mux := http.NewServeMux()
	mux.Handle("GET /static/", http.FileServerFS(staticFiles))
	mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, r *http.Request) {
		pages.ExecuteTemplate(w, "home.tmpl", map[string]any{
			"Shop": "Sharma Sweets", "Items": []string{"Ladoo", "Jalebi"}, "Version": strings.TrimSpace(version),
		})
	})

	for _, path := range []string{"/", "/static/style.css", "/static/missing.css"} {
		rec := httptest.NewRecorder()
		mux.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
		fmt.Printf("\nGET %s -> %d %s\n%s", path, rec.Code, rec.Header().Get("Content-Type"), rec.Body.String())
	}
}
