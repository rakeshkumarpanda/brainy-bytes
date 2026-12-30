//@note Go has no exceptions. The careless page treats every error in the same way, and the careful one looks at each error where it appears. If a handler sends less than its Content-Length says, net/http closes the connection by itself.
// A small saboteur between a shop and its stock service. It can delay, answer with an error, or cut in the middle.
package main

import (
	"cmp"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync/atomic"
	"time"
)

type saboteur struct {
	stock string       // the address of the stock service
	mood  atomic.Value // what the saboteur does right now
}

func stock(w http.ResponseWriter, r *http.Request) {
	fmt.Fprint(w, `{"left": 3}`)
}

func (s *saboteur) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	mood := s.mood.Load()
	//@ One second late. The page waits only 0.3 seconds.
	if mood == "slow" {
		time.Sleep(time.Second)
	}
	if mood == "error" {
		http.Error(w, "something is broken", http.StatusInternalServerError)
		return
	}
	_, body, err := get("http://"+s.stock+r.URL.Path, 5*time.Second)
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadGateway)
		return
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(body)))
	if mood == "cut" {
		//@ The answer promises eleven bytes, sends four, and hangs up.
		body = body[:4]
	}
	w.Write(body)
}

func get(url string, patience time.Duration) (status int, body []byte, err error) {
	client := &http.Client{Timeout: patience}
	answer, err := client.Get(url)
	if err != nil {
		return 0, nil, err
	}
	defer answer.Body.Close()
	body, err = io.ReadAll(answer.Body)
	return answer.StatusCode, body, err
}

type page struct{ url string }

func (p page) ask() (int, []byte, error) {
	return get(p.url+"/stock/7", 300*time.Millisecond)
}

func onlyLeft(body []byte) (string, error) {
	var answer struct {
		Left int `json:"left"`
	}
	err := json.Unmarshal(body, &answer)
	return fmt.Sprintf("only %d left", answer.Left), err
}

func (p page) careless() string {
	_, body, err := p.ask()
	text, err2 := onlyLeft(body)
	if err != nil || err2 != nil {
		//@ One handler for everything, with a comment that has cost many companies money.
		return "sold out" // it will hardly ever happen
	}
	return text
}

func (p page) careful() string {
	status, body, err := p.ask()
	if err != nil || status != http.StatusOK {
		//@ Only the failures of the network. A mistake in our own code would still be visible.
		return "available, ask us"
	}
	text, err := onlyLeft(body)
	if err != nil {
		log.Fatal("the page cannot read this answer: ", err)
	}
	return text
}

func serve(address string, handler http.Handler) {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	go http.Serve(listener, handler)
}

func main() {
	base, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	if err != nil {
		log.Fatal(err)
	}
	address := func(i int) string { return fmt.Sprintf("127.0.0.1:%d", base+i) }
	between := &saboteur{stock: address(0)}
	serve(address(0), http.HandlerFunc(stock))
	serve(address(1), between)

	shop := page{"http://" + address(1)}
	fmt.Println("mood     careless page       careful page")
	for _, mood := range []string{"calm", "slow", "error", "cut", "calm"} {
		between.mood.Store(mood)
		fmt.Printf("%-8s %-19s %s\n", mood, shop.careless(), shop.careful())
	}
}
