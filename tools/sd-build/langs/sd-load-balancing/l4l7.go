//@note Go has a layer 7 balancer almost ready. The type httputil.ReverseProxy passes a request on, and the program only says to which server. For layer 4 io.Copy moves the bytes, with one goroutine for each direction.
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
		//@ The app reads the client address from a header, because the connection itself comes from the balancer.
		client := cmp.Or(r.Header.Get("X-Forwarded-For"), "unknown, only the balancer")
		fmt.Fprintf(w, "%s sees client %s", name, client)
	}
}

func pump(from, to net.Conn) { // copy bytes one way until the sender stops
	defer to.Close()
	//@ The heart of layer 4: copy bytes, look at nothing. An error only means that the other side has already closed.
	_, _ = io.Copy(to, from)
}

func layer4(listener net.Listener, apps []int) { // decides once per connection, never reads the content
	for turn := 0; ; turn++ {
		client, err := listener.Accept()
		if err != nil {
			return // the listener was closed
		}
		//@ One decision for each connection: the first goes to A, the second to B.
		server, err := net.Dial("tcp", address(apps[turn%2]))
		if err != nil {
			log.Fatal(err)
		}
		go pump(client, server)
		go pump(server, client)
	}
}

//@ The layer 7 balancer is itself a web server for the client. It reads each request and decides again.
func layer7(apps []int) http.Handler {
	turn := 0 // enough for one request at a time, many at once would need an atomic.Int64
	return &httputil.ReverseProxy{Rewrite: func(r *httputil.ProxyRequest) {
		//@ The balancer changes server on every request.
		r.SetURL(&url.URL{Scheme: "http", Host: address(apps[turn%2])})
		turn++
		//@ It is also a client, and this line tells the app who the real client was. What the client itself wrote into the header is thrown away.
		r.SetXForwarded()
	}}
}

//@ The same client code talks to both balancers.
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
