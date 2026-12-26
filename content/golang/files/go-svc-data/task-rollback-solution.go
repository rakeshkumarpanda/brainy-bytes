package main

import "fmt"

func transfer(bal map[string]int, from, to string, amount int) bool {
	if bal[from]-amount < 0 {
		return false
	}
	bal[from] -= amount
	bal[to] += amount
	return true
}

func main() {
	bal := map[string]int{"asha": 100, "ravi": 50}
	ok := transfer(bal, "asha", "ravi", 30)
	fmt.Println(ok, bal["asha"], bal["ravi"])
	ok = transfer(bal, "asha", "ravi", 500)
	fmt.Println(ok, bal["asha"], bal["ravi"])
}
