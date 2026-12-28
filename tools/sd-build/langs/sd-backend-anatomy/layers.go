//@note Go returns errors as values. SoldOut is a type of its own because it carries numbers, and errStorageDown is one fixed value. When the layers wrap errors in other errors, the handler asks for the type with errors.As.
// One order through three layers. Each layer has its own words for what goes wrong.
package main

import (
	"errors"
	"fmt"
	"strconv"
)

type SoldOut struct{ wanted, left int }

func (e *SoldOut) Error() string { return fmt.Sprintf("wanted %d, left %d", e.wanted, e.left) }

var errStorageDown = errors.New("no answer from the database")

type Repository struct { // knows how tickets are stored
	left   int
	broken bool
}

func (r *Repository) ticketsLeft() (int, error) {
	if r.broken {
		return 0, errStorageDown
	}
	return r.left, nil
}

func (r *Repository) saveOrder(quantity int) { r.left -= quantity }

type TicketService struct{ repo *Repository } // knows the rules of the business

func (s TicketService) order(quantity int) (int, error) {
	left, err := s.repo.ticketsLeft()
	if err != nil {
		return 0, err
	}
	if quantity > left {
		return 0, &SoldOut{quantity, left}
	}
	s.repo.saveOrder(quantity)
	return left - quantity, nil
}

func handler(service TicketService, form map[string]string) (int, string) { // knows HTTP, and nothing else
	quantity, err := strconv.Atoi(form["quantity"])
	if err != nil || quantity < 0 {
		return 400, "quantity is missing or not a number"
	}
	left, err := service.order(quantity)
	if soldOut, ok := err.(*SoldOut); ok {
		return 409, "not enough tickets: " + soldOut.Error()
	}
	if errors.Is(err, errStorageDown) {
		return 503, "please try again later"
	}
	if err != nil {
		return 500, "something else went wrong"
	}
	return 201, fmt.Sprintf("order accepted, %d left", left)
}

func main() {
	service := TicketService{&Repository{left: 3}}
	for _, form := range []map[string]string{{"quantity": "2"}, {"quantity": "2"}, {}, {"quantity": "1"}} {
		status, text := handler(service, form)
		shown := "{}"
		if quantity, given := form["quantity"]; given {
			shown = "{quantity: " + quantity + "}"
		}
		fmt.Println(shown, "->", status, text)
	}
	status, text := handler(TicketService{&Repository{left: 3, broken: true}}, map[string]string{"quantity": "1"})
	fmt.Println("database down ->", status, text)
}
