//@note Everything comes from net/http. A Problem is an error value, the handlers return it, and one wrapper turns it into an answer. The patterns of the router name the method and the address in one text.
//@varies Go calls the status 422 by its older name, Unprocessable Entity. The number is the same.
// A small REST API for orders, with real status codes and errors in the format of RFC 9457.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
)

type Order struct {
	ID    int    `json:"id"`
	Cups  int    `json:"cups"`
	State string `json:"state"`
}

type Mistake struct {
	Field   string `json:"field"`
	Problem string `json:"problem"`
}

//@ Every expected error of this API is returned as one of these.
type Problem struct {
	Type     string    `json:"type"`
	Title    string    `json:"title"`
	Status   int       `json:"status"`
	Detail   string    `json:"detail,omitempty"`
	Instance string    `json:"instance,omitempty"`
	Errors   []Mistake `json:"errors,omitempty"`
	State    string    `json:"state,omitempty"`
}

func (p *Problem) Error() string { return p.Title }

func problem(status int, kind, title string) *Problem {
	return &Problem{Type: "https://shop.example/problems/" + kind, Title: title, Status: status}
}

type Shop struct {
	orders map[int]Order
	last   int
}

func answer(w http.ResponseWriter, status int, body any, kind string) error {
	w.Header().Set("Content-Type", kind)
	w.WriteHeader(status)
	return json.NewEncoder(w).Encode(body)
}

func (s *Shop) find(r *http.Request) (Order, error) {
	number, err := strconv.Atoi(r.PathValue("id"))
	order, ok := s.orders[number]
	if err != nil || !ok {
		//@ The address is well formed, but there is nothing behind it.
		p := problem(404, "no-such-order", "There is no such order")
		p.Instance = r.URL.Path
		return Order{}, p
	}
	return order, nil
}

func (s *Shop) get(w http.ResponseWriter, r *http.Request) error {
	order, err := s.find(r)
	if err != nil {
		return err
	}
	return answer(w, 200, order, "application/json")
}

func (s *Shop) create(w http.ResponseWriter, r *http.Request) error { // POST /orders makes a new order
	var data struct {
		Cups int
		Town string
	}
	var wrongType *json.UnmarshalTypeError // then the field stays 0, and 0 cups is a mistake below
	if err := json.NewDecoder(r.Body).Decode(&data); err != nil && !errors.As(err, &wrongType) {
		//@ The text cannot even be read.
		return problem(400, "not-json", "The body is not valid JSON")
	}
	//@ The text can be read, but its content makes no sense. All mistakes come in one answer.
	p := problem(422, "invalid-order", "The order has mistakes")
	if data.Cups < 1 || data.Cups > 20 {
		p.Errors = append(p.Errors, Mistake{"cups", "must be a whole number from 1 to 20"})
	}
	if data.Town == "" {
		p.Errors = append(p.Errors, Mistake{"town", "is missing"})
	}
	if len(p.Errors) > 0 {
		return p
	}
	s.last++
	s.orders[s.last] = Order{s.last, data.Cups, "new"}
	w.Header().Set("Location", fmt.Sprintf("/orders/%d", s.last))
	//@ Something new exists now, and Location says where.
	return answer(w, 201, s.orders[s.last], "application/json")
}

func (s *Shop) remove(w http.ResponseWriter, r *http.Request) error {
	order, err := s.find(r)
	if err != nil {
		return err
	}
	if order.State == "paid" {
		//@ The request is fine, but the present state forbids it.
		p := problem(409, "already-paid", "A paid order cannot be deleted")
		p.Detail, p.State = "Ask for a refund.", "paid"
		return p
	}
	delete(s.orders, order.ID)
	//@ It worked, and there is nothing to say.
	w.WriteHeader(204)
	return nil
}

// handler is one place that turns every Problem into an answer.
type handler func(http.ResponseWriter, *http.Request) error

func (h handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	err := h(w, r)
	var p *Problem
	if errors.As(err, &p) {
		//@ The media type of RFC 9457.
		err = answer(w, p.Status, p, "application/problem+json")
	}
	if err != nil {
		log.Print(err)
	}
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func call(address, method, path, body string) {
	request, err := http.NewRequest(method, "http://"+address+path, bytes.NewReader([]byte(body)))
	must(err)
	r, err := http.DefaultClient.Do(request)
	must(err)
	defer r.Body.Close()
	fmt.Printf("%s %s\n   %s", method, path, r.Status)
	if where := r.Header.Get("Location"); where != "" {
		fmt.Print(", Location ", where)
	}
	fmt.Println()
	text, err := io.ReadAll(r.Body)
	must(err)
	if len(text) > 0 {
		fmt.Println("  ", string(bytes.TrimSpace(text)))
	}
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8601"
	}
	shop := &Shop{orders: map[int]Order{1: {1, 2, "paid"}}, last: 1}
	router := http.NewServeMux()
	router.Handle("GET /orders/{id}", handler(shop.get))
	router.Handle("POST /orders", handler(shop.create))
	router.Handle("DELETE /orders/{id}", handler(shop.remove))
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	must(err)
	server := &http.Server{Handler: router}
	go server.Serve(listener)
	defer server.Close()

	address := listener.Addr().String()
	call(address, "GET", "/orders/1", "")
	call(address, "POST", "/orders", `{"cups": 3, "town": "Pune"}`)
	call(address, "GET", "/orders/2", "")
	call(address, "POST", "/orders", `{"cups": 500}`)
	call(address, "POST", "/orders", `{cups: 3`)
	call(address, "DELETE", "/orders/1", "")
	call(address, "DELETE", "/orders/2", "")
	call(address, "DELETE", "/orders/2", "")
}
