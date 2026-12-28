// 2.1 Load balancers, proxies and gateways
// Program "l4l7" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run l4l7.go.

// The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strconv"
)

func listen(port int) net.Listener {
	listener, err := net.Listen("tcp", address(port))
	if err != nil {
		log.Fatal(err)
	}
	return listener
}

func address(port int) string { return fmt.Sprintf("127.0.0.1:%d", port) }

// app is the code of both app servers. Only the name is different.
func app(name string) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		client := cmp.Or(r.Header.Get("X-Forwarded-For"), "unknown, only the balancer")
		fmt.Fprintf(w, "%s sees client %s", name, client)
	}
}

func pump(from, to net.Conn) { // copy bytes one way until the sender stops
	defer to.Close()
	_, _ = io.Copy(to, from)
}

func layer4(listener net.Listener, apps []int) { // decides once per connection, never reads the content
	for turn := 0; ; turn++ {
		client, err := listener.Accept()
		if err != nil {
			return // the listener was closed
		}
		server, err := net.Dial("tcp", address(apps[turn%2]))
		if err != nil {
			log.Fatal(err)
		}
		go pump(client, server)
		go pump(server, client)
	}
}

func layer7(apps []int) http.Handler {
	turn := 0 // enough for one request at a time, many at once would need an atomic.Int64
	return &httputil.ReverseProxy{Rewrite: func(r *httputil.ProxyRequest) {
		r.SetURL(&url.URL{Scheme: "http", Host: address(apps[turn%2])})
		turn++
		r.SetXForwarded()
	}}
}

func client(title string, front int) {
	fmt.Println(title)
	for n := 1; n <= 2; n++ {
		transport := &http.Transport{} // a new one opens a new connection and keeps it
		c := http.Client{Transport: transport}
		for r := 1; r <= 3; r++ {
			answer, err := c.Get("http://" + address(front) + "/menu")
			if err != nil {
				log.Fatal(err)
			}
			body, err := io.ReadAll(answer.Body)
			answer.Body.Close()
			if err != nil {
				log.Fatal(err)
			}
			fmt.Printf("  connection %d, request %d: %s\n", n, r, body)
		}
		transport.CloseIdleConnections()
	}
}

func main() {
	front, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	if err != nil {
		log.Fatal(err)
	}
	apps := []int{front + 100, front + 200}
	go http.Serve(listen(apps[0]), app("A"))
	go http.Serve(listen(apps[1]), app("B"))

	listener := listen(front)
	go layer4(listener, apps)
	client("layer 4 balancer", front)
	listener.Close()

	go http.Serve(listen(front), layer7(apps))
	client("layer 7 balancer", front)
}
