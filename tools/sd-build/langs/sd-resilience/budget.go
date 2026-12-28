//@note In a real Go program the deadline travels in the context. Each function gets it as its first argument, and context.WithTimeout sets it once at the start.
// One deadline for the whole journey. Every step looks at the time that is left. The clock is a number we move ourselves.
package main

import "fmt"

type TooLate struct{ name string }

func (e *TooLate) Error() string { return e.name }

var now = 0

// takes: how long it lasts today. usual: how long it normally lasts.
func call(name string, takes, deadline, usual int) error {
	left := deadline - now
	if left < usual {
		fmt.Printf("  %5d ms  %s: %d ms left, usually needs %d. Not even started\n", now, name, left, usual)
		return &TooLate{name}
	}
	spent := min(takes, left)
	now += spent
	if takes > left {
		fmt.Printf("  %5d ms  %s: stopped after %d ms, the time is up\n", now, name, spent)
		return &TooLate{name}
	}
	fmt.Printf("  %5d ms  %s: done, %d ms left\n", now, name, deadline-now)
	return nil
}

func steps(stockMs, paymentMs, deadline int) error {
	if err := call("stock", stockMs, deadline, 100); err != nil {
		return err
	}
	if err := call("payment", paymentMs, deadline, 400); err != nil {
		return err
	}
	return call("save", 50, deadline, 50)
}

func order(stockMs, paymentMs, deadline int) string {
	now = 0
	if err := steps(stockMs, paymentMs, deadline); err != nil {
		return "sorry, please try again (" + err.Error() + ")"
	}
	return "order accepted"
}

func main() {
	for _, morning := range [][2]int{{100, 400}, {700, 400}, {100, 5000}} {
		stockMs, paymentMs := morning[0], morning[1]
		fmt.Printf("stock takes %d ms, payment %d ms\n", stockMs, paymentMs)
		fmt.Println("  ->", order(stockMs, paymentMs, 1000))
	}
}
