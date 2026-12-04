package main

import "fmt"

type MyErr struct{}

func (e *MyErr) Error() string { return "my error" }

func check(fail bool) error {
	var p *MyErr
	if fail {
		p = &MyErr{}
	}
	return p
}

func checkFixed(fail bool) error {
	if fail {
		return &MyErr{}
	}
	return nil
}

func main() {
	fmt.Println(check(false) == nil)
	fmt.Println(checkFixed(false) == nil)
}
