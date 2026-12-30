//@note The client is net/http, which hands over the body while it is still arriving, and a Scanner cuts it into lines. So the socket is not visible here, but the program takes the events apart by itself. In the server every event needs a Flush, or it would wait in a buffer.
// Server-sent events over one open HTTP answer. The line breaks once, and the client goes on where it stopped.
package main

import (
	"bufio"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"
)

var states = []string{"paid", "packed", "on the way", "at the door", "delivered"}

func events(w http.ResponseWriter, r *http.Request) {
	//@ The place from which this listener wants to go on.
	start, err := strconv.Atoi(r.Header.Get("Last-Event-ID"))
	if err != nil {
		start = 0 // 0 for somebody new
	}
	line := http.NewResponseController(w)
	send := func(text string) bool {
		_, err := io.WriteString(w, text)
		return err == nil && line.Flush() == nil
	}
	//@ Without a Content-Length, the answer simply goes on.
	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-store")
	send("retry: 2000\n\n") // try again after 2 seconds
	for number := start + 1; number <= len(states); number++ {
		time.Sleep(50 * time.Millisecond) // in real life: wait until something happens
		if !send(fmt.Sprintf("id: %d\ndata: order 12 is %s\n\n", number, states[number-1])) {
			return // the listener has gone
		}
	}
	//@ A comment line. It is a sign of life and not an event.
	send(": nothing new, but the line is alive\n\n")
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// listen reads events until the answer ends, or until it has seen stopAfter of them.
func listen(address, last string, stopAfter int) string {
	request, err := http.NewRequest("GET", "http://"+address+"/orders/12/events", nil)
	must(err)
	request.Header.Set("Accept", "text/event-stream")
	if last != "" {
		request.Header.Set("Last-Event-ID", last)
	}
	answer, err := http.DefaultClient.Do(request)
	must(err)
	defer answer.Body.Close()
	event, got := map[string]string{}, 0
	lines := bufio.NewScanner(answer.Body)
	for lines.Scan() {
		line := lines.Text()
		if comment, ok := strings.CutPrefix(line, ":"); ok {
			fmt.Println("   a comment:", strings.TrimSpace(comment))
		} else if line != "" {
			field, value, _ := strings.Cut(line, ": ")
			event[field] = value
		//@ Here the lines collected so far become one event.
		} else if event["data"] != "" { // an empty line ends the event
			last = event["id"]
			fmt.Printf("   event %s: %s\n", last, event["data"])
			clear(event)
			if got++; got == stopAfter {
				fmt.Println("   the tunnel begins, the line is dead")
				return last
			}
		}
	}
	must(lines.Err())
	return last
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8601"
	}
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	must(err)
	server := &http.Server{Handler: http.HandlerFunc(events)}
	go server.Serve(listener)
	defer server.Close()
	address := listener.Addr().String()

	fmt.Println("first connection")
	last := listen(address, "", 2)
	fmt.Println("second connection, with Last-Event-ID:", last)
	last = listen(address, last, -1)
	fmt.Println("last event seen:", last)
}
