package main

import (
	"fmt"
	"time"
)

// sendReceipt stands for a call to a mail service. Each one takes a little longer here, so that the order is clear.
func sendReceipt(order int) {
	time.Sleep(time.Duration(order) * 300 * time.Millisecond)
	fmt.Println("receipt for order", order, "sent")
}

func main() {
	for order := 1; order <= 5; order++ {
		go sendReceipt(order) // the handler does not wait
		fmt.Println("order", order, "answered: 201 Created")
	}
	time.Sleep(time.Hour) // the server would now wait for the next requests
}
