package main

import "fmt"

func send(vals []int, out chan<- int) {
	for _, v := range vals {
		out <- v
	}
	close(out)
}

func main() {
	a, b := make(chan int), make(chan int)
	go send([]int{1, 2, 3}, a)
	go send([]int{10, 20}, b)
	sum, count := 0, 0
	for a != nil || b != nil {
		select {
		case v, ok := <-a:
			if !ok {
				a = nil
				continue
			}
			sum += v
			count++
		case v, ok := <-b:
			if !ok {
				b = nil
				continue
			}
			sum += v
			count++
		}
	}
	fmt.Println(count, "values, sum", sum)
}
