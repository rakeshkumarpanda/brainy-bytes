// 1.1 What happens when you open a link
// Program "hello_server" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run hello_server.go.

// A real web server in about 40 lines: it listens on a port, reads requests and answers them.
package main

import (
	"cmp"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"strings"
	"syscall"
)

// kitchen answers every request.
func kitchen(w http.ResponseWriter, r *http.Request) {
	client, _, _ := net.SplitHostPort(r.RemoteAddr)
	fmt.Println("server saw:", r.Method, r.RequestURI, "from", client)
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	fmt.Fprintf(w, "Hello from the server. You asked for %s\n", r.RequestURI)
}

func main() {
	port, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	if err != nil {
		log.Fatal(err)
	}
	listener, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: http.HandlerFunc(kitchen)}
	go server.Serve(listener)
	defer server.Close()
	fmt.Println("server is listening on 127.0.0.1 port", port)

	resp, err := http.Get(fmt.Sprintf("http://127.0.0.1:%d/menu?table=7", port))
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()
	body, err := io.ReadAll(resp.Body)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("client got:", resp.Status)
	fmt.Println("content type:", resp.Header.Get("Content-Type"))
	fmt.Println("body:", strings.TrimSpace(string(body)))

	_, err = http.Get(fmt.Sprintf("http://127.0.0.1:%d/", port+1))
	if errors.Is(err, syscall.ECONNREFUSED) {
		fmt.Println("port", port+1, "answered: connection refused, no program listens there")
	}
}
