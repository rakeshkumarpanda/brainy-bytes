package main

import "fmt"

type MyErr struct{}

func (*MyErr) Error() string { return "my error" }

func find(fail bool) error {
	var p *MyErr
	if fail {
		p = &MyErr{}
	}
	return p
}

func main() {
	for i := 0; i < 3; i++ {
		defer fmt.Print(i, " ")
	}

	a := []int{1, 2, 3, 4}
	b := a[:2]
	b = append(b, 99)
	fmt.Println("a:", a)

	var m map[string]int
	fmt.Println("read nil map:", m["x"])
	func() {
		defer func() { fmt.Println("recovered:", recover()) }()
		m["x"] = 1
	}()

	err := find(false)
	fmt.Println("err == nil:", err == nil)
}
