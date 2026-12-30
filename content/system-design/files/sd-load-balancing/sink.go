// 2.1 Load balancers, proxies and gateways
// Program "sink" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run sink.go.

// Four servers, one of them broken. It answers every request with an error, and it does so very quickly.
package main

import (
	"cmp"
	"fmt"
	"slices"
)

func simulate(rule string, eject bool) int {
	busy := make([][]int, 4) // finish times of the open requests on each server
	strikes, errors, turn := 0, 0, 0
	pool := []int{0, 1, 2, 3} // the servers that get requests
	for i := range 2000 {
		now := i * 5 // a request arrives every 5 ms
		for k := range busy {
			busy[k] = slices.DeleteFunc(busy[k], func(end int) bool { return end <= now })
		}
		var s int
		if rule == "round robin" {
			s = pool[turn%len(pool)]
			turn++
		} else {
			s = slices.MinFunc(pool, func(a, b int) int { return cmp.Compare(len(busy[a]), len(busy[b])) })
		}
		if s == 3 { // the broken one: an error after 2 ms
			busy[s] = append(busy[s], now+2)
			errors++
			strikes++
			if eject && strikes == 5 { // five errors in a row
				pool = []int{0, 1, 2}
			}
		} else { // a healthy one: a good answer after 100 ms
			busy[s] = append(busy[s], now+100)
		}
	}
	return errors
}

func main() {
	for _, rule := range []string{"round robin", "least connections"} {
		fmt.Printf("%-18s %3.0f%% of the users get an error\n", rule, float64(simulate(rule, false))/2000*100)
	}
	fmt.Println("least connections, server removed after 5 errors:", simulate("least connections", true), "errors in total")
}
