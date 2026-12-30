package main

import (
	"cmp"
	"encoding/json"
	"fmt"
	"log"
	"math"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync/atomic"
	"time"
)

type order struct {
	ID      int `json:"id"`
	Version int `json:"version"`
	Cents   int `json:"cents"`
}

type page struct {
	Orders []order `json:"orders,omitempty"`
	Next   *int    `json:"next"` // nil after the last page
	Error  string  `json:"error,omitempty"`
}

var (
	address = "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	orders  = []order{
		{1, 1, 1200}, {2, 1, 800}, {3, 1, 2500}, {4, 1, 400}, {5, 1, 1900},
		{2, 2, 950}, // order 2 was corrected and comes again
		{6, 1, 3000}, {7, 1, 700},
	}
	trouble = map[int64]int{2: http.StatusTooManyRequests, 4: http.StatusInternalServerError} // the 2nd and the 4th request go wrong
	count   atomic.Int64
	client  = http.Client{Timeout: 5 * time.Second}
)

func partner(w http.ResponseWriter, r *http.Request) {
	status := cmp.Or(trouble[count.Add(1)], http.StatusOK)
	at, err := strconv.Atoi(r.URL.Query().Get("after"))
	if err != nil {
		status = http.StatusBadRequest
	}
	body := page{Error: "try later"}
	if status == http.StatusOK {
		end := min(at+3, len(orders))
		body = page{Orders: orders[at:end]}
		if end < len(orders) {
			body.Next = &end
		}
	}
	if status == http.StatusTooManyRequests {
		//@ The partner tells us how long we should wait.
		w.Header().Set("Retry-After", "1")
	}
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(body)
}

func get(after int) (status int, header http.Header, body page, err error) {
	r, err := client.Get(fmt.Sprintf("http://%s/orders?after=%d", address, after))
	if err != nil {
		return 0, nil, page{}, err
	}
	defer r.Body.Close()
	err = json.NewDecoder(r.Body).Decode(&body)
	return r.StatusCode, r.Header, body, err
}

// hasty reads the first page, adds up, hopes.
//@ Written in five minutes. It never looks at the status.
func hasty() (total int) {
	_, _, body, _ := get(0)
	for {
		//@ If the answer is an error, there is no list of orders, and the sum simply stays as it is.
		for _, o := range body.Orders {
			total += o.Cents
		}
		if body.Next == nil {
			return total
		}
		_, _, body, _ = get(*body.Next)
	}
}

// patient asks for one page until there is a real answer.
func patient(after int) (page, error) {
	for attempt := range 5 {
		status, header, body, err := get(after)
		if err != nil {
			return page{}, err
		}
		//@ Only a real answer ends the attempts.
		if status == http.StatusOK {
			return body, nil
		}
		if status != http.StatusTooManyRequests && status < 500 {
			return page{}, fmt.Errorf("our own mistake: %d", status)
		}
		//@ What the partner says comes first. Without a word from him we wait a little longer each time.
		wait, err := strconv.ParseFloat(header.Get("Retry-After"), 64)
		if err != nil {
			wait = 0.1 * math.Pow(2, float64(attempt))
		}
		fmt.Printf("  %d, waiting %v s\n", status, wait)
		time.Sleep(time.Duration(wait * float64(time.Second)))
	}
	return page{}, fmt.Errorf("the partner is down, go on later from %d", after)
}

type store struct {
	after  *int // nil when all pages are read
	orders map[int]order
}

func careful(s *store) (total int, err error) {
	for s.after != nil {
		body, err := patient(*s.after)
		if err != nil {
			return 0, err
		}
		for _, o := range body.Orders {
			//@ The id decides whether we know the order, and the version which one is newer.
			if old, known := s.orders[o.ID]; !known || o.Version > old.Version {
				s.orders[o.ID] = o
			}
		}
		//@ The number of the page is remembered after its orders are stored, and never before.
		s.after = body.Next // only now, after the page is stored
	}
	for _, o := range s.orders {
		total += o.Cents
	}
	return total, nil
}

func main() {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	http.HandleFunc("/orders", partner)
	go http.Serve(listener, nil)

	total := hasty()
	fmt.Println("hasty:  ", total, "cents after", count.Load(), "requests")
	count.Store(0)
	s := &store{new(int), map[int]order{}} // new(int) points to a 0, the first page
	total, err = careful(s)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("careful:", total, "cents after", count.Load(), "requests,", len(s.orders), "orders")
}
