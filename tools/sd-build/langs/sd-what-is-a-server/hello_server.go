//@note The package net/http holds the server and the client, and many Go services run on it in production. The server starts a goroutine, a very light thread, for every connection.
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
	//@ The server prints each request it sees, so you can watch the order of events.
	client, _, _ := net.SplitHostPort(r.RemoteAddr)
	fmt.Println("server saw:", r.Method, r.RequestURI, "from", client)
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	//@ The body is only bytes. Status 200 and Content-Length are set for us.
	fmt.Fprintf(w, "Hello from the server. You asked for %s\n", r.RequestURI)
}

func main() {
	//@ The port comes from the environment, so you can choose a free one.
	port, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	if err != nil {
		log.Fatal(err)
	}
	//@ Listen on 127.0.0.1, your own machine.
	listener, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: http.HandlerFunc(kitchen)}
	//@ Serve waits for connections in the background, like a kitchen that never closes.
	go server.Serve(listener)
	defer server.Close()
	fmt.Println("server is listening on 127.0.0.1 port", port)

	//@ The client side: open a TCP connection to the same address and port, and ask for a path.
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

	//@ A port with no program behind it refuses the connection straight away.
	_, err = http.Get(fmt.Sprintf("http://127.0.0.1:%d/", port+1))
	if errors.Is(err, syscall.ECONNREFUSED) {
		fmt.Println("port", port+1, "answered: connection refused, no program listens there")
	}
}
