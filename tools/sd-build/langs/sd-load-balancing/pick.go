//@note The open requests of a server are a slice of finish times, and slices.DeleteFunc throws out the finished ones. A small loop finds the server with the shortest slice, and the sign < lets the first server win a tie.
// The same nine requests, spread over three servers in two ways. Two of the requests are slow.
package main

import (
	"fmt"
	"slices"
)

var work = []int{900, 50, 50, 900, 50, 50, 50, 50, 50} // ms each request needs

const gap = 60 // a new request arrives every 60 ms

type placed struct{ server, wait int }

func spread(rule string) []placed {
	busy := make([][]int, 3) // finish times of the open requests of each server
	turn := 0
	var row []placed
	for i, ms := range work {
		now := i * gap
		for k := range busy { // finished requests leave
			busy[k] = slices.DeleteFunc(busy[k], func(end int) bool { return end <= now })
		}
		s := 0
		if rule == "round robin" {
			s = turn % 3
			turn++
		} else { // least connections, the first server wins a tie
			for k := range busy {
				if len(busy[k]) < len(busy[s]) {
					s = k
				}
			}
		}
		start := now // each server works on one request at a time
		if n := len(busy[s]); n > 0 {
			start = busy[s][n-1] // so the newest open request is also the last to finish
		}
		busy[s] = append(busy[s], start+ms)
		row = append(row, placed{s + 1, start - now})
	}
	return row
}

func main() {
	for _, rule := range []string{"round robin", "least connections"} {
		servers, waits, total := "", "", 0
		for _, p := range spread(rule) {
			servers += fmt.Sprintf(" %4d", p.server)
			waits += fmt.Sprintf(" %4d", p.wait)
			total += p.wait
		}
		fmt.Println(rule)
		fmt.Println("  server :" + servers)
		fmt.Println("  wait ms:" + waits)
		fmt.Println("  total waiting:", total, "ms")
	}
}
