//@note Everything is net/http from the standard library. Each request runs in a goroutine of its own, so a lock guards what the door and the new program share with main. For a door that only passes on, Go has httputil.ReverseProxy ready.
// A door in front of an old and a new program. First the new one only gets copies, then real customers.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

type rule func(user int, amount float64) float64

func oldPrice(user int, amount float64) float64 {
	//@ The secret of the old program. Every 50th customer is a student.
	if user%50 == 0 { // every 50th is a student. It is written nowhere
		return amount * 0.9
	}
	return amount
}

var repaired atomic.Bool

func newPrice(user int, amount float64) float64 {
	//@ The new program learns the rule only in phase 3.
	if repaired.Load() && user%50 == 0 {
		return amount * 0.9
	}
	return amount
}

func reply(w http.ResponseWriter, body, by string) {
	w.Header().Set("X-Answered-By", by)
	fmt.Fprint(w, body)
}

func program(name string, price rule) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		user, err1 := strconv.Atoi(r.PathValue("user"))
		amount, err2 := strconv.ParseFloat(r.PathValue("amount"), 64)
		if err := cmp.Or(err1, err2); err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		reply(w, fmt.Sprintf("%.2f", price(user, amount)), name)
	}
}

var client = &http.Client{Timeout: 5 * time.Second}

func fetch(address, path string) (body, by string, err error) {
	answer, err := client.Get("http://" + address + path)
	if err != nil {
		return "", "", err
	}
	defer answer.Body.Close()
	text, err := io.ReadAll(answer.Body)
	return string(text), answer.Header.Get("X-Answered-By"), err
}

type difference struct {
	user     int
	old, new string
}

type Door struct {
	old, new string // the addresses of the two programs
	mu       sync.Mutex
	shadow   bool
	percent  int
	differ   []difference
}

func (d *Door) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	d.mu.Lock()
	shadow, percent := d.shadow, d.percent
	d.mu.Unlock()
	user, err := strconv.Atoi(r.PathValue("user"))
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	address := d.old
	//@ Decided by the number of the customer. Chance would show him two different prices in one hour.
	if user%100 < percent { // the same customer always meets the same program
		address = d.new
	}
	body, by, err := fetch(address, r.URL.Path)
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadGateway)
		return
	}
	if shadow && address == d.old {
		//@ The new program answers as well, and nobody is told.
		copied, _, err := fetch(d.new, r.URL.Path) // compared and thrown away
		if err == nil && copied != body {
			d.mu.Lock()
			//@ This list is worth more than any document about the old system.
			d.differ = append(d.differ, difference{user, body, copied})
			d.mu.Unlock()
		}
	}
	reply(w, body, by)
}

// set changes the door between two phases.
func (d *Door) set(shadow bool, percent int) {
	d.mu.Lock()
	defer d.mu.Unlock()
	d.shadow, d.percent, d.differ = shadow, percent, nil
}

func (d *Door) customers(address, what string) []difference {
	by := map[string]int{}
	for user := 1; user <= 200; user++ {
		_, name, err := fetch(address, fmt.Sprintf("/price/%d/200", user))
		must(err)
		by[name]++
	}
	d.mu.Lock()
	defer d.mu.Unlock()
	fmt.Printf("%-32s old: %3d  new: %3d  differences: %d\n", what, by["old"], by["new"], len(d.differ))
	return d.differ
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	base, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	must(err)
	address := func(i int) string { return fmt.Sprintf("127.0.0.1:%d", base+i) }
	door := &Door{old: address(0), new: address(1)}
	for i, handler := range []http.Handler{program("old", oldPrice), program("new", newPrice), door} {
		listener, err := net.Listen("tcp", address(i))
		must(err)
		mux := http.NewServeMux()
		mux.Handle("GET /price/{user}/{amount}", handler)
		go http.Serve(listener, mux)
	}

	door.customers(address(2), "1. the door only passes on")
	door.set(true, 0)
	differ := door.customers(address(2), "2. copies for the new program")
	fmt.Println("   customer, old, new:", differ[:min(2, len(differ))])
	repaired.Store(true)
	door.set(true, 0)
	door.customers(address(2), "3. copies after the repair")
	door.set(true, 10)
	door.customers(address(2), "4. a tenth of the customers")
	door.set(true, 100)
	door.customers(address(2), "5. everybody")
}
