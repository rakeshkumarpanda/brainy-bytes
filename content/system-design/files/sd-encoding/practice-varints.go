// 3.4 Encoding and schema evolution
// Assignment: Varints in both directions. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-varints.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "fmt"

func encode(numbers ...int) []byte {
	// your code here
	return nil
}

func decode(data []byte) ([]int, error) {
	// your code here. Return an error if the data ends inside a number
	return []int{}, nil
}

// safe drops the error, so the tests can compare one value.
func safe(data []byte) any {
	numbers, err := decode(data)
	if err != nil {
		return "broken"
	}
	return numbers
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("fmt.Sprintf(\"%x\", encode(150))", "\"9601\"", func() any {
		return fmt.Sprintf("%x", encode(150))
	})
	bbCheck("fmt.Sprintf(\"%x\", encode(0, 127, 128))", "\"007f8001\"", func() any {
		return fmt.Sprintf("%x", encode(0, 127, 128))
	})
	bbCheck("safe(encode(5, 300, 2_000_000, 0))", "[5,300,2000000,0]", func() any {
		return safe(encode(5, 300, 2_000_000, 0))
	})
	bbCheck("safe([]byte{0x96})", "\"broken\"", func() any {
		return safe([]byte{0x96})
	})
	bbCheck("safe(nil)", "[]", func() any {
		return safe(nil)
	})
}
