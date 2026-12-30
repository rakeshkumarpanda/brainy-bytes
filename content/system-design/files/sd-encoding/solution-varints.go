// 3.4 Encoding and schema evolution
// Assignment: Varints in both directions. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-varints.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"errors"
	"fmt"
)

func encode(numbers ...int) []byte {
	var out []byte
	for _, n := range numbers {
		for n > 127 {
			out = append(out, byte(n&127|128))
			n >>= 7
		}
		out = append(out, byte(n))
	}
	return out
}

func decode(data []byte) ([]int, error) {
	numbers, n, shift := []int{}, 0, 0
	for _, b := range data {
		n |= int(b&127) << shift
		if b > 127 {
			shift += 7
		} else {
			numbers = append(numbers, n)
			n, shift = 0, 0
		}
	}
	if shift > 0 {
		return nil, errors.New("the data ends inside a number")
	}
	return numbers, nil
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
