// 6.8 Monolith to microservices and back
// Program "sunset" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run sunset.go.

// An old path of an API says goodbye in its headers, and a client that listens tells its owner.
package main

import (
	"cmp"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"time"
)

var (
	oldSince = time.Date(2027, 1, 1, 0, 0, 0, 0, time.UTC)
	goneOn   = time.Date(2027, 7, 1, 0, 0, 0, 0, time.UTC)
	today    = time.Date(2027, 6, 1, 0, 0, 0, 0, time.UTC) // we pretend, so that the output is always the same
)

func api(w http.ResponseWriter, r *http.Request) {
	if strings.HasPrefix(r.URL.Path, "/v1/") {
		w.Header().Set("Deprecation", fmt.Sprintf("@%d", oldSince.Unix()))
		w.Header().Set("Sunset", goneOn.Format(http.TimeFormat))
		w.Header().Set("Link", `</docs/move-to-v2>; rel="deprecation"`)
	}
	w.WriteHeader(http.StatusOK)
}

var client = &http.Client{Timeout: 5 * time.Second}

func call(address, path string) error {
	answer, err := client.Get("http://" + address + path)
	if err != nil {
		return err
	}
	defer answer.Body.Close()
	fmt.Println(path, answer.StatusCode)
	for _, name := range []string{"Deprecation", "Sunset", "Link"} {
		if value := answer.Header.Get(name); value != "" {
			fmt.Printf("   %s: %s\n", name, value)
		}
	}
	if sunset := answer.Header.Get("Sunset"); sunset != "" {
		gone, err := http.ParseTime(sunset)
		if err != nil {
			return err
		}
		left := gone.Sub(today)
		fmt.Printf("   note to the owner: this path is gone in %d days\n", int(left.Hours()/24))
	}
	return nil
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	address := "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	listener, err := net.Listen("tcp", address)
	must(err)
	server := &http.Server{Handler: http.HandlerFunc(api)}
	go server.Serve(listener)
	defer server.Close()
	must(call(address, "/v2/orders"))
	must(call(address, "/v1/orders"))
}
