//== starter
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
//== solution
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
//== tests
fmt.Sprintf("%x", encode(150))
fmt.Sprintf("%x", encode(0, 127, 128))
safe(encode(5, 300, 2_000_000, 0))
safe([]byte{0x96})
safe(nil)
